#!/usr/bin/env python3
"""Corre la batería de pruebas en paralelo, sin dependencias extra.

Reparte las pruebas en N procesos de pytest (por defecto, uno por núcleo), cada uno con
su propio navegador y servidores en puertos libres, y muestra el resumen al final.

    python3 scripts/pruebas.py              # todas, en paralelo
    python3 scripts/pruebas.py -j 2         # en 2 procesos
    python3 scripts/pruebas.py -m browser   # solo las del navegador
    python3 scripts/pruebas.py -k codex     # filtro de pytest

Las pruebas del navegador pesan más; se reparten primero para que los procesos terminen
más o menos a la vez.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEAVY = ("tests/test_browser.py", "tests/test_codex.py", "tests/test_cambios.py")


def collect(extra: list[str]) -> list[str]:
    r = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", *extra],
                       cwd=ROOT, capture_output=True, text=True, check=False)
    ids = [line.strip() for line in r.stdout.splitlines() if "::" in line and not line.startswith(" ")]
    if r.returncode not in (0, 5) or (not ids and r.returncode != 5):
        sys.stderr.write(r.stdout + r.stderr)
        sys.exit(r.returncode or 1)
    return ids


def weight(node: str) -> int:
    return 4 if node.startswith(HEAVY[0]) else 2 if node.startswith(HEAVY[1:]) else 1


def split(ids: list[str], n: int) -> list[list[str]]:
    """Reparto codicioso: la prueba más pesada va al grupo con menos carga."""
    groups: list[list[str]] = [[] for _ in range(n)]
    load = [0] * n
    for node in sorted(ids, key=weight, reverse=True):
        i = load.index(min(load))
        groups[i].append(node)
        load[i] += weight(node)
    return [g for g in groups if g]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-j", "--jobs", type=int, default=os.cpu_count() or 2, help="procesos en paralelo")
    ap.add_argument("-m", dest="marker", help="marcador de pytest (p. ej. browser, «not browser»)")
    ap.add_argument("-k", dest="keyword", help="filtro de pytest por nombre")
    args = ap.parse_args()
    extra = (["-m", args.marker] if args.marker else []) + (["-k", args.keyword] if args.keyword else [])
    ids = collect(extra)
    if not ids:
        print("No hay pruebas que coincidan.")
        return 0
    groups = split(ids, max(1, args.jobs))
    print(f"🧪 {len(ids)} pruebas en {len(groups)} procesos")
    start = time.monotonic()
    procs = []
    with tempfile.TemporaryDirectory(prefix="mando-pruebas-") as tmp:
        for i, g in enumerate(groups):
            out = open(Path(tmp) / f"salida{i}.txt", "w+")   # noqa: SIM115 — se cierra al final
            # cada proceso con su carpeta temporal de pytest: no se pisan entre ellos
            cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "console_output_style=classic",
                   "--basetemp", str(Path(tmp) / f"base{i}"), *g]
            procs.append((subprocess.Popen(cmd, cwd=ROOT, stdout=out, stderr=subprocess.STDOUT), out, len(g)))
        failed = 0
        for i, (p, out, n) in enumerate(procs):
            code = p.wait()
            out.seek(0)
            text = out.read()
            out.close()
            last = next((ln for ln in reversed(text.splitlines()) if ln.strip()), "")
            print(f"  {'✅' if code == 0 else '❌'} proceso {i + 1} ({n} pruebas): {last}")
            if code != 0:
                failed += 1
                sys.stdout.write("\n" + text + "\n")
    print(f"⏱️ {time.monotonic() - start:.0f} s · {'todo bien' if not failed else f'{failed} proceso(s) con fallas'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
