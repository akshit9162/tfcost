"""Model access behind one small interface, so the agent loop does not depend on a vendor SDK.

A chat holds the conversation. `step()` sends it and returns the model's text, the tool calls it
asked for and the token usage; `add_results()` appends tool outputs; `nudge()` appends a user note.
Rate limits, server errors and dropped connections are retried with backoff, each retry logged.

Two routes to the same models:
- Gemini API directly (model ids like "gemini-3.5-flash-lite"), through the google-genai SDK.
- OpenRouter (model ids like "google/gemini-3.5-flash-lite"), an OpenAI-compatible HTTP API.
"""

import json
import os
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from .runlog import RunLog

CALL_TIMEOUT_S = 90
MAX_OUTPUT_TOKENS = 8192


@dataclass
class Step:
    text: str
    calls: list[tuple[str, str, dict]]  # (call id, tool name, arguments)
    usage: dict
    finish_reason: str
    retries: int = 0


class RateLimiter:
    """Spaces model calls across threads to stay under the provider's requests-per-minute limit."""

    def __init__(self, rpm: float):
        self.interval = 60.0 / rpm
        self.lock = threading.Lock()
        self.next_at = 0.0

    def wait(self) -> None:
        with self.lock:
            now = time.monotonic()
            delay = max(0.0, self.next_at - now)
            self.next_at = max(now, self.next_at) + self.interval
        if delay:
            time.sleep(delay)


def _with_retries(send, retryable, log: RunLog, limiter: RateLimiter):
    for attempt in range(6):
        limiter.wait()
        try:
            return send(), attempt
        except Exception as e:
            label = retryable(e)
            if label is None or attempt == 5:
                raise
            backoff = min(60, 5 * 2 ** attempt)
            log.event("retry", error=label, attempt=attempt + 1, sleep_s=backoff)
            time.sleep(backoff)
    raise RuntimeError("unreachable")


def _transport_error(e: Exception) -> str | None:
    names = {cls.__name__ for cls in type(e).__mro__}
    if names & {"TransportError", "TimeoutException", "ConnectionError", "URLError", "TimeoutError"}:
        return type(e).__name__
    return None


class GeminiChat:
    def __init__(self, model: str, system: str, declarations: list[dict], first: str, limiter: RateLimiter):
        from google import genai
        from google.genai import errors, types

        self.types, self.errors, self.model, self.limiter = types, errors, model, limiter
        self.client = genai.Client()
        self.config = types.GenerateContentConfig(
            system_instruction=system,
            tools=[types.Tool(function_declarations=[
                types.FunctionDeclaration(name=d["name"], description=d["description"],
                                          parameters_json_schema=d["parameters"]) for d in declarations])],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            http_options=types.HttpOptions(timeout=CALL_TIMEOUT_S * 1000),
        )
        self.contents = [types.Content(role="user", parts=[types.Part.from_text(text=first)])]

    def _retryable(self, e):
        if isinstance(e, self.errors.APIError):
            return str(e.code) if e.code in (429, 500, 503, 504) else None
        return _transport_error(e)

    def step(self, log: RunLog) -> Step:
        resp, retries = _with_retries(
            lambda: self.client.models.generate_content(model=self.model, contents=self.contents, config=self.config),
            self._retryable, log, self.limiter)
        um = resp.usage_metadata
        content = resp.candidates[0].content
        self.contents.append(content)
        text = "".join(p.text for p in (content.parts or []) if p.text and not p.thought)
        calls = [(c.id or c.name, c.name, dict(c.args or {})) for c in (resp.function_calls or [])]
        return Step(text, calls, {"input": um.prompt_token_count or 0, "output": um.candidates_token_count or 0,
                                  "thinking": um.thoughts_token_count or 0},
                    str(resp.candidates[0].finish_reason), retries)

    def add_results(self, results: list[tuple[str, str, dict]]) -> None:
        parts = [self.types.Part.from_function_response(name=name, response={"result": out})
                 for _id, name, out in results]
        self.contents.append(self.types.Content(role="user", parts=parts))

    def nudge(self, text: str) -> None:
        self.contents.append(self.types.Content(role="user", parts=[self.types.Part.from_text(text=text)]))


class HTTPStatus(Exception):
    def __init__(self, code: int, body: str):
        super().__init__(f"HTTP {code}: {body[:300]}")
        self.code = code


class OpenRouterChat:
    """OpenAI-compatible chat completions with tool calling, via OpenRouter."""

    URL = "https://openrouter.ai/api/v1/chat/completions"

    def __init__(self, model: str, system: str, declarations: list[dict], first: str, limiter: RateLimiter):
        self.model, self.limiter = model, limiter
        self.key = os.environ["OPENROUTER_API_KEY"]
        self.tools = [{"type": "function", "function": d} for d in declarations]
        self.messages = [{"role": "system", "content": system}, {"role": "user", "content": first}]

    @staticmethod
    def _retryable(e):
        if isinstance(e, HTTPStatus):
            return str(e.code) if e.code in (429, 500, 502, 503, 504) else None
        return _transport_error(e)

    def _send(self) -> dict:
        body = json.dumps({"model": self.model, "messages": self.messages, "tools": self.tools,
                           "tool_choice": "auto", "max_tokens": MAX_OUTPUT_TOKENS, "usage": {"include": True}}).encode()
        req = urllib.request.Request(self.URL, data=body, method="POST", headers={
            "Authorization": f"Bearer {self.key}", "Content-Type": "application/json", "X-Title": "tfcost"})
        try:
            with urllib.request.urlopen(req, timeout=CALL_TIMEOUT_S) as r:
                data = json.load(r)
        except urllib.error.HTTPError as e:
            raise HTTPStatus(e.code, e.read().decode(errors="replace")) from None
        if "error" in data:  # OpenRouter can return an error object with HTTP 200
            raise HTTPStatus(int(data["error"].get("code") or 500), json.dumps(data["error"]))
        return data

    def step(self, log: RunLog) -> Step:
        resp, retries = _with_retries(self._send, self._retryable, log, self.limiter)
        choice = resp["choices"][0]
        msg = choice["message"]
        # keep reasoning_details: Gemini needs its thought signatures back on the next turn
        self.messages.append({k: v for k, v in msg.items()
                              if k in ("role", "content", "tool_calls", "reasoning_details")})
        calls = []
        for tc in msg.get("tool_calls") or []:
            try:
                args = json.loads(tc["function"]["arguments"] or "{}")
            except json.JSONDecodeError:
                args = {"_unparsed": tc["function"]["arguments"]}
            calls.append((tc["id"], tc["function"]["name"], args))
        u = resp.get("usage", {})
        thinking = (u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0) or 0
        return Step(msg.get("content") or "", calls,
                    {"input": u.get("prompt_tokens", 0), "output": u.get("completion_tokens", 0) - thinking,
                     "thinking": thinking, "usd": u.get("cost")},
                    choice.get("finish_reason", ""), retries)

    def add_results(self, results: list[tuple[str, str, dict]]) -> None:
        for call_id, _name, out in results:
            self.messages.append({"role": "tool", "tool_call_id": call_id, "content": json.dumps(out, default=str)})

    def nudge(self, text: str) -> None:
        self.messages.append({"role": "user", "content": text})


def make_chat(model: str, system: str, declarations: list[dict], first: str, limiter: RateLimiter):
    cls = OpenRouterChat if "/" in model else GeminiChat
    return cls(model, system, declarations, first, limiter)
