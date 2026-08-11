"""CLI for viewing trace files."""

import json
import sys
from pathlib import Path


def main() -> None:
    args = sys.argv[1:]

    if not args or args[0] in ("--help", "-h"):
        print("agent-trace — Lightweight OTLP-compatible tracer for AI agents")
        print("\nUsage:")
        print("  agent-trace view <trace.jsonl>    View a trace file (pretty-print tree)")
        print("  agent-trace stats <trace.jsonl>   Show trace statistics")
        sys.exit(0)

    cmd = args[0]

    if cmd == "view" and len(args) >= 2:
        _view(args[1])
    elif cmd == "stats" and len(args) >= 2:
        _stats(args[1])
    else:
        print(f"Unknown command: {cmd}", file=sys.stderr)
        sys.exit(1)


def _view(path: str) -> None:
    """Pretty-print spans from a JSONL trace file."""
    spans = _load_spans(path)
    if not spans:
        print("No spans found.")
        return

    for s in spans:
        _print_span(s)


def _print_span(d: dict, indent: int = 0) -> None:
    kind = d.get("kind", "?")
    name = d.get("name", "?")
    dur = d.get("duration_ms", 0)
    status = d.get("status", "unset")
    status_icon = "✓" if status == "ok" else ("✗" if status == "error" else "○")
    attrs = d.get("attributes", {})
    attr_str = ""
    if attrs:
        parts = [f"{k}={v}" for k, v in list(attrs.items())[:3]]
        attr_str = f"  ({', '.join(parts)})"

    print(f"{'  ' * indent}{status_icon} {kind} {name}  ({dur:.1f}ms){attr_str}")
    for child in d.get("children", []):
        _print_span(child, indent + 1)


def _stats(path: str) -> None:
    """Print summary statistics for a trace file."""
    spans = _load_spans(path)
    if not spans:
        print("No spans found.")
        return

    total = len(spans)
    kinds: dict[str, int] = {}
    errors = 0
    total_dur = 0.0
    total_llm_tokens = 0

    def walk(d: dict) -> None:
        nonlocal errors, total_dur, total_llm_tokens
        k = d.get("kind", "?")
        kinds[k] = kinds.get(k, 0) + 1
        if d.get("status") == "error":
            errors += 1
        total_dur += d.get("duration_ms", 0)
        attrs = d.get("attributes", {})
        total_llm_tokens += attrs.get("llm.tokens.input", 0)
        total_llm_tokens += attrs.get("llm.tokens.output", 0)
        for child in d.get("children", []):
            walk(child)

    for s in spans:
        walk(s)

    print(f"Spans:        {total}")
    print(f"Errors:       {errors}")
    print(f"Total time:   {total_dur:.1f}ms")
    if total_llm_tokens:
        print(f"LLM tokens:   {total_llm_tokens:,}")
    print(f"\nBy kind:")
    for k, v in sorted(kinds.items()):
        print(f"  {k}: {v}")


def _load_spans(path: str) -> list[dict]:
    spans: list[dict] = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                spans.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return spans
