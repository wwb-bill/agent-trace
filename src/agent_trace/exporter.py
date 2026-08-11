"""Span exporters — console, file (JSONL), and OTLP/HTTP-compatible output."""

from __future__ import annotations

import json
import sys
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from .span import Span


class Exporter(ABC):
    """Abstract exporter for trace spans."""

    @abstractmethod
    def export(self, span: Span) -> None:
        ...

    def close(self) -> None:
        pass


class ConsoleExporter(Exporter):
    """Pretty-print spans to the console with color-coded tree view."""

    KIND_COLORS = {
        "llm": "\033[36m",     # cyan
        "tool": "\033[33m",    # yellow
        "chain": "\033[35m",   # magenta
        "agent": "\033[32m",   # green
    }
    RESET = "\033[0m"
    DIM = "\033[2m"
    RED = "\033[31m"

    def __init__(self, stream: Any = None) -> None:
        self._stream = stream or sys.stdout

    def export(self, span: Span) -> None:
        self._print_tree(span)

    def _print_tree(self, span: Span, indent: int = 0, prefix: str = "") -> None:
        color = self.KIND_COLORS.get(span.kind, "")
        status_icon = "✓" if span.status == "ok" else ("✗" if span.status == "error" else "○")
        status_color = self.RED if span.status == "error" else ""

        # Build attribs string
        attrs_str = ""
        if span.attributes:
            key_parts = []
            for k, v in span.attributes.items():
                if isinstance(v, float):
                    key_parts.append(f"{k}={v:.1f}")
                elif isinstance(v, int) and v > 1000:
                    key_parts.append(f"{k}={v:,}")
                else:
                    key_parts.append(f"{k}={v}")
            if key_parts:
                attrs_str = f"  {self.DIM}{', '.join(key_parts[:4])}{self.RESET}"

        line = (
            f"{'  ' * indent}{prefix}"
            f"{status_color}{status_icon}{self.RESET} "
            f"{color}{span.kind}{self.RESET} "
            f"{span.name} "
            f"{self.DIM}({span.duration_ms:.1f}ms){self.RESET}"
            f"{attrs_str}"
        )
        self._stream.write(line + "\n")

        for i, child in enumerate(span.children):
            is_last = i == len(span.children) - 1
            p = "  └─ " if is_last else "  ├─ "
            self._print_tree(child, indent + 1, p)


class FileExporter(Exporter):
    """Export spans as JSONL to a file."""

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._file = open(self._path, "w", encoding="utf-8")

    def export(self, span: Span) -> None:
        _write_flat(span, self._file)

    def close(self) -> None:
        self._file.close()


class OTLPJSONExporter(Exporter):
    """Export spans as OTLP-compatible JSON (one object per flush, all spans in array).
    Writes to stdout by default — pipe to a collector or save to file."""

    def __init__(self, stream: Any = None) -> None:
        self._stream = stream or sys.stdout
        self._spans: list[dict[str, Any]] = []

    def export(self, span: Span) -> None:
        self._spans.append(span.to_dict())

    def close(self) -> None:
        if self._spans:
            payload = {
                "resource_spans": [{
                    "resource": {
                        "attributes": [
                            {"key": "service.name", "value": {"string_value": "agent-trace"}},
                        ],
                    },
                    "scope_spans": [{
                        "scope": {"name": "agent-trace", "version": "0.1.0"},
                        "spans": self._spans,
                    }],
                }],
            }
            self._stream.write(json.dumps(payload, indent=2) + "\n")
        self._spans.clear()


def _write_flat(span: Span, file: Any, parent_trace: str | None = None) -> None:
    """Write a span as one JSON line (flattened children)."""
    d = span.to_dict()
    d["_trace_root"] = parent_trace is None
    file.write(json.dumps(d, ensure_ascii=False) + "\n")
    for child in span.children:
        _write_flat(child, file, parent_trace=span.trace_id)
