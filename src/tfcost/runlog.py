"""One log per run: runs/<run_id>/log.jsonl (machine-readable) and log.md (for a person).

Every event is appended to the JSONL file as it happens, so a crash still leaves the trail
up to the failing step. Text is redacted before it is written.
"""

import json
import time
from pathlib import Path

from .privacy import redact


class RunLog:
    def __init__(self, runs_dir: Path, run_id: str):
        self.run_id = run_id
        self.dir = runs_dir / run_id
        self.dir.mkdir(parents=True, exist_ok=True)
        self.events: list[dict] = []
        self.t0 = time.monotonic()
        self.step = 0
        self._f = open(self.dir / "log.jsonl", "w")

    def event(self, kind: str, **data) -> dict:
        self.step += 1
        e = {"run_id": self.run_id, "step": self.step, "kind": kind,
             "t": round(time.monotonic() - self.t0, 3), **data}
        e = json.loads(redact(json.dumps(e, default=str)))
        self.events.append(e)
        self._f.write(json.dumps(e) + "\n")
        self._f.flush()
        return e

    def close(self) -> None:
        self._f.close()
        (self.dir / "log.md").write_text(render_md(self.events))


def _block(obj, limit=6000) -> str:
    text = obj if isinstance(obj, str) else json.dumps(obj, indent=2)
    if len(text) > limit:
        text = text[:limit] + f"\n... [{len(text) - limit} more characters in log.jsonl]"
    return f"```\n{text}\n```"


def render_md(events: list[dict]) -> str:
    out = []
    for e in events:
        k = e["kind"]
        head = f"### {e['step']}. {k}  (+{e['t']}s)"
        if k == "input":
            out += [f"# Run {e['run_id']}", "", "## Input", _block({x: e[x] for x in ("repo", "ref", "path", "model")})]
        elif k == "model_call":
            u = e["usage"]
            out += [head, f"tokens in {u['input']}, out {u['output']}, thinking {u['thinking']} · {e['ms']} ms"
                    + (f" · retries {e['retries']}" if e.get("retries") else "")]
            if e.get("text"):
                out.append(_block(e["text"]))
        elif k == "tool_call":
            out += [head, f"`{e['name']}` · {e['ms']} ms", "**input**", _block(e["args"]), "**output**",
                    _block(e["output"])]
        elif k == "final":
            out += ["## Final output", _block(e["output"], limit=20000)]
        elif k == "summary":
            out += ["## Cost of this run", _block({x: e[x] for x in e if x not in ("run_id", "step", "kind")})]
        else:
            out += [head, _block({x: e[x] for x in e if x not in ("run_id", "step", "kind", "t")})]
        out.append("")
    return "\n".join(out)
