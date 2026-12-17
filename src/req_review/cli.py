"""Command line for the requirements review."""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from .graph import build_graph

MAX_BYTES = 200_000


def _read(arg: str) -> str:
    raw = sys.stdin.buffer.read(MAX_BYTES + 1) if arg == "-" else Path(arg).read_bytes()
    if len(raw) > MAX_BYTES:
        raise ValueError(f"input is larger than {MAX_BYTES} bytes; split it into parts")
    text = raw.decode("utf-8", errors="replace").strip()
    if not text:
        raise ValueError("input is empty")
    return text


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="req-review", description="Review requirements notes and list open questions.")
    ap.add_argument("file", help="notes file, or - for standard input")
    ap.add_argument("--format", choices=["md", "json"], default="md", help="output format (default md)")
    ap.add_argument("--fail-on-open", action="store_true", help="exit with 1 if any question is still open")
    ap.add_argument("-v", "--verbose", action="store_true", help="log what the program is doing")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING, format="%(levelname)s %(message)s")
    try:
        out = build_graph().invoke({"raw": _read(args.file)})
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps({
            "requirements": [r.model_dump() for r in out["requirements"]],
            "stories": [s.model_dump() for s in out["stories"]],
            "questions": out["questions"],
        }, indent=2))
    else:
        print(out["report"])
    return 1 if args.fail_on_open and out["questions"] else 0
