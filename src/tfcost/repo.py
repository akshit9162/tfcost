"""Fetch Terraform source from GitHub and the Terraform Registry into a local snapshot.

A repo is fetched as one tarball pinned to a commit, so a run always reads the same code.
Registry modules are resolved through the registry's download endpoint, which points at a
GitHub archive; they land next to the repo under work/modules/. Snapshots are cached by
commit, behind a lock, so parallel runs on the same input share one download.
"""

import fcntl
import io
import json
import os
import re
import tarfile
import time
import urllib.error
import urllib.request
from pathlib import Path

WORK = Path(os.environ.get("TFCOST_WORK", Path(__file__).resolve().parents[2] / "work"))
UA = {"User-Agent": "tfcost"}
MAX_READ = 40_000  # characters returned by one read_file call


def _get(url: str, timeout: int = 60):
    req = urllib.request.Request(url, headers=UA)
    for attempt in range(3):
        try:
            return urllib.request.urlopen(req, timeout=timeout)
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))


def _extract(data: bytes, dest: Path) -> None:
    """Extract a GitHub tarball, dropping its top-level folder; only regular files and dirs."""
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        for m in tar.getmembers():
            parts = Path(m.name).parts[1:]
            if not parts or ".." in parts or not (m.isfile() or m.isdir()):
                continue
            target = dest.joinpath(*parts)
            if m.isdir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(tar.extractfile(m).read())


def _locked_fetch(dest: Path, url: str) -> bool:
    """Download and extract url into dest once. Returns True if this call downloaded it."""
    if (dest / ".complete").exists():
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    with open(str(dest) + ".lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if (dest / ".complete").exists():
            return False
        dest.mkdir(parents=True, exist_ok=True)
        _extract(_get(url).read(), dest)
        (dest / ".complete").write_text(url)
        return True


def fetch_repo(repo: str, ref: str) -> tuple[Path, bool]:
    """repo = 'owner/name', ref = commit SHA (or tag). Returns the local root."""
    dest = WORK / "repos" / repo.replace("/", "__") / ref
    return dest, _locked_fetch(dest, f"https://codeload.github.com/{repo}/tar.gz/{ref}")


def fetch_registry_module(source: str, version: str | None) -> dict:
    """Resolve 'namespace/name/provider[//subdir]' from the public Terraform Registry."""
    base, _, subdir = source.partition("//")
    parts = base.split("/")
    if len(parts) != 3:
        return {"error": f"not a registry source: {source}"}
    ns, name, provider = parts
    versions = json.load(_get(f"https://registry.terraform.io/v1/modules/{ns}/{name}/{provider}/versions"))
    available = [v["version"] for v in versions["modules"][0]["versions"]]
    chosen = _pick_version(available, version)
    if chosen is None:
        return {"error": f"no version of {base} matches {version!r}", "available": available[:10]}
    resp = _get(f"https://registry.terraform.io/v1/modules/{ns}/{name}/{provider}/{chosen}/download")
    target = resp.headers.get("X-Terraform-Get", "")
    m = re.match(r"(?:git::)?https://github\.com/([^/]+/[^/?.]+)(?:\.git)?(?:\?ref=(.+))?", target)
    if not m:
        return {"error": f"unsupported module location: {target}"}
    gh_repo, ref = m.group(1), m.group(2) or f"v{chosen}"
    root, downloaded = fetch_repo(gh_repo, ref)
    path = root / subdir if subdir else root
    return {"source": source, "version": chosen, "path": str(path), "downloaded": downloaded}


def _pick_version(available: list[str], constraint: str | None) -> str | None:
    """Highest version satisfying a simple constraint ('5.1.0', '~> 5.0', '>= 4.0'); None = latest."""
    def key(v):
        return tuple(int(x) for x in re.findall(r"\d+", v)[:3])

    candidates = sorted((v for v in available if re.fullmatch(r"\d+\.\d+\.\d+", v)), key=key, reverse=True)
    if not constraint:
        return candidates[0] if candidates else None
    for clause in constraint.split(","):
        clause = clause.strip()
        op, ver = re.match(r"(~>|>=|<=|>|<|=|!=)?\s*(\S+)", clause).groups()
        want = key(ver)
        if op == "~>":
            n = len(re.findall(r"\d+", ver))
            prefix = want[: max(n - 1, 1)]
            candidates = [v for v in candidates if key(v) >= want and key(v)[: len(prefix)] == prefix]
        elif op in (None, "="):
            candidates = [v for v in candidates if key(v) == want]
        elif op == ">=":
            candidates = [v for v in candidates if key(v) >= want]
        elif op == ">":
            candidates = [v for v in candidates if key(v) > want]
        elif op == "<=":
            candidates = [v for v in candidates if key(v) <= want]
        elif op == "<":
            candidates = [v for v in candidates if key(v) < want]
        elif op == "!=":
            candidates = [v for v in candidates if key(v) != want]
    return candidates[0] if candidates else None


def list_files(base: Path) -> list[str]:
    out = []
    for p in sorted(base.rglob("*")):
        rel = p.relative_to(base)
        if any(part.startswith(".") for part in rel.parts):  # .terraform, .git and other tool caches
            continue
        if p.is_file() and (p.suffix in (".tf", ".tfvars") or p.name.endswith(".tf.json")):
            out.append(str(rel))
    return out


def read_file(path: Path) -> str:
    text = path.read_text(errors="replace")
    if len(text) > MAX_READ:
        text = text[:MAX_READ] + f"\n... [truncated, {len(text) - MAX_READ} more characters]"
    return text
