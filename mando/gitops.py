"""Archivos de la carpeta (para mencionarlos con @) y commit/push/PR desde el resumen de cambios.

Todo corre con git (y gh, si está instalado) en la carpeta de la pestaña, sin pedir nada por
terminal: si una operación necesita credenciales que no están, falla con el mensaje de git.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

MAX_FILES = 20_000          # archivos que se miran para el autocompletado
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".next", "target",
             ".mypy_cache", ".pytest_cache", ".ruff_cache", ".tox", ".idea", ".gradle", "Pods"}
CACHE_TTL = 20               # segundos
GIT_ENV = {"GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0", "LC_ALL": "C", "GH_PROMPT_DISABLED": "1"}
_cache: dict[str, tuple[float, list[str]]] = {}


def _run(cwd: str, *args: str, timeout: int = 30) -> subprocess.CompletedProcess[str]:
    return subprocess.run(list(args), cwd=cwd, capture_output=True, text=True, timeout=timeout, check=False,
                          env={**os.environ, **GIT_ENV})


def _git(cwd: str, *args: str, timeout: int = 30) -> subprocess.CompletedProcess[str]:
    return _run(cwd, "git", *args, timeout=timeout)


# ---------- @archivos ----------

def _all_files(cwd: str) -> list[str]:
    now = time.monotonic()
    hit = _cache.get(cwd)
    if hit and now - hit[0] < CACHE_TTL:
        return hit[1]
    files: list[str] = []
    try:   # en un repo: los versionados y los nuevos que no están ignorados
        r = _git(cwd, "ls-files", "-z", "--cached", "--others", "--exclude-standard", timeout=10)
        if r.returncode == 0:
            files = [f for f in r.stdout.split("\0") if f][:MAX_FILES]
    except (OSError, subprocess.SubprocessError):
        files = []
    if not files:
        base = Path(cwd)
        for root, dirs, names in os.walk(cwd):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
            rel = Path(root).relative_to(base)
            files.extend(str(rel / n) if str(rel) != "." else n for n in sorted(names))
            if len(files) >= MAX_FILES:
                break
        files = files[:MAX_FILES]
    _cache[cwd] = (now, files)
    return files


def _score(path: str, q: str) -> int | None:
    low, name = path.lower(), os.path.basename(path).lower()
    if not q:
        return 5
    if name == q:
        return 0
    if name.startswith(q):
        return 1
    if q in name:
        return 2
    if q in low:
        return 3
    it = iter(low)   # las letras en orden, aunque no estén seguidas («srcap» → src/app.py)
    return 4 if all(c in it for c in q) else None


def find_files(cwd: str, query: str, limit: int = 30) -> list[str]:
    q = query.strip().lower()
    scored = [(s, len(p), p) for p in _all_files(cwd) if (s := _score(p, q)) is not None]
    return [p for _, _, p in sorted(scored)[:limit]]


# ---------- commit, push y PR ----------

BRANCH_RE = re.compile(r"[A-Za-z0-9._/-]{1,100}")


def info(cwd: str) -> dict[str, Any]:
    """Rama actual, si hay remoto y si gh está disponible (para ofrecer push y PR)."""
    r = _git(cwd, "rev-parse", "--show-toplevel", timeout=10)
    if r.returncode != 0:
        return {"repo": False}
    branch = _git(cwd, "rev-parse", "--abbrev-ref", "HEAD", timeout=10).stdout.strip()
    remotes = _git(cwd, "remote", timeout=10).stdout.split()
    default = ""
    head = _git(cwd, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD", timeout=10)
    if head.returncode == 0:
        default = head.stdout.strip().split("/", 1)[-1]
    elif branch in ("main", "master"):
        default = branch
    return {"repo": True, "branch": branch, "default": default, "remote": "origin" in remotes,
            "gh": bool(shutil.which("gh")), "root": r.stdout.strip()}


def _safe_paths(root: Path, paths: list[str]) -> list[str] | None:
    """Rutas relativas a la raíz del repo; None si alguna sale del repo o apunta dentro de .git."""
    root = root.resolve()
    out = []
    for p in paths:
        full = (root / p).resolve(strict=False)
        if root not in full.parents or ".git" in Path(p).parts:
            return None
        out.append(str(full.relative_to(root)))
    return out


def commit(cwd: str, paths: list[str], message: str, *, push: bool = False, pr: bool = False,
           branch: str = "") -> dict[str, Any]:
    """git add + commit SOLO de esos archivos (lo demás que tengas sin commit queda igual).
    Opcional: crear una rama nueva antes, subirla y abrir un PR con gh."""
    inf = info(cwd)
    if not inf.get("repo"):
        return {"ok": False, "error": "La carpeta no es un repositorio git"}
    root = Path(inf["root"])
    files = _safe_paths(root, [p for p in paths if isinstance(p, str) and p])
    if not files:
        return {"ok": False, "error": "No hay archivos válidos para el commit"}
    lines = message.strip().splitlines()
    subject = (lines[0] if lines else "").strip()[:200]
    if not subject:
        return {"ok": False, "error": "Escribe un mensaje para el commit"}
    body = "\n".join(lines[1:]).strip()
    steps: list[str] = []
    if branch:
        if not BRANCH_RE.fullmatch(branch) or _git(cwd, "check-ref-format", "--branch", branch).returncode != 0:
            return {"ok": False, "error": f"Nombre de rama inválido: {branch}"}
        r = _git(cwd, "switch", "-c", branch)
        if r.returncode != 0:
            return {"ok": False, "error": (r.stderr or r.stdout).strip()[:500]}
        steps.append(f"rama nueva {branch}")
    r = _git(cwd, "add", "-A", "--", *files)
    if r.returncode != 0:
        return {"ok": False, "error": (r.stderr or r.stdout).strip()[:500]}
    if _git(cwd, "diff", "--cached", "--quiet", "--", *files).returncode == 0:
        return {"ok": False, "error": "Esos archivos no tienen cambios para el commit (¿ya los commiteaste?)"}
    args = ["commit", "-m", subject] + (["-m", body] if body else []) + ["--", *files]
    r = _git(cwd, *args, timeout=60)
    if r.returncode != 0:
        return {"ok": False, "error": (r.stderr or r.stdout).strip()[:500]}
    sha = _git(cwd, "rev-parse", "--short", "HEAD").stdout.strip()
    current = _git(cwd, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    out: dict[str, Any] = {"ok": True, "sha": sha, "branch": current, "files": len(files), "steps": steps}
    if push or pr:
        r = _git(cwd, "push", "-u", "origin", "HEAD", timeout=120)
        if r.returncode != 0:
            out.update(push_error=(r.stderr or r.stdout).strip()[-500:])
            return out
        out["pushed"] = True
    if pr:
        if not shutil.which("gh"):
            out["pr_error"] = "gh no está instalado en el PC"
            return out
        r = _run(cwd, "gh", "pr", "create", "--title", subject, "--body", body or subject, "--head", current, timeout=90)
        if r.returncode != 0:
            out["pr_error"] = (r.stderr or r.stdout).strip()[-500:]
        else:
            urls = re.findall(r"https://\S+", r.stdout)
            out["pr_url"] = urls[-1] if urls else r.stdout.strip()[:300]
    return out
