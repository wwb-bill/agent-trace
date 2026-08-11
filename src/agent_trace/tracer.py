"""Tracer — creates and manages spans for an agent run."""

from __future__ import annotations

import time
import uuid
from contextlib import contextmanager
from typing import Any, Generator

from .span import Span
from .exporter import Exporter, ConsoleExporter


class Tracer:
    """Lightweight OTLP-compatible tracer for AI agent operations.

    Usage:
        tracer = Tracer(name="my-agent")
        with tracer.span("llm-call", kind="llm") as span:
            span.set_attribute("llm.model", "gpt-4o")
            # ... do LLM call ...
            span.set_attribute("llm.tokens.input", 3500)
    """

    def __init__(
        self,
        name: str = "agent",
        exporter: Exporter | None = None,
        session_id: str | None = None,
    ):
        self.name = name
        self.exporter = exporter or ConsoleExporter()
        self.session_id = session_id or uuid.uuid4().hex[:12]
        self._root_spans: list[Span] = []
        self._stack: list[Span] = []

    @property
    def current_span(self) -> Span | None:
        return self._stack[-1] if self._stack else None

    @contextmanager
    def span(
        self,
        name: str,
        kind: str = "agent",
        attributes: dict[str, Any] | None = None,
    ) -> Generator[Span, None, None]:
        """Create a new span as a context manager. Automatically sets parent from stack."""
        parent = self.current_span
        s = Span(
            name=name,
            kind=kind,
            trace_id=parent.trace_id if parent else uuid.uuid4().hex,
            parent_span_id=parent.span_id if parent else None,
        )
        if attributes:
            s.set_attributes(attributes)

        self._stack.append(s)
        try:
            yield s
        except Exception as exc:
            s.set_status("error", str(exc))
            s.add_event("exception", {"exception.type": type(exc).__name__, "exception.message": str(exc)})
            raise
        finally:
            s.finish()
            self._stack.pop()
            if parent:
                parent.children.append(s)
            else:
                self._root_spans.append(s)

    def llm(
        self,
        name: str = "llm",
        model: str | None = None,
        system: str | None = None,
        input_tokens: int = 0,
        output_tokens: int = 0,
    ) -> Generator[Span, None, None]:
        """Shorthand for LLM call spans."""
        return self.span(name, kind="llm", attributes={
            k: v for k, v in [
                ("llm.model", model),
                ("llm.system", system),
                ("llm.tokens.input", input_tokens),
                ("llm.tokens.output", output_tokens),
            ] if v
        })

    def tool(
        self,
        name: str,
        tool_name: str | None = None,
        tool_args: str | None = None,
    ) -> Generator[Span, None, None]:
        """Shorthand for tool invocation spans."""
        return self.span(name or f"tool:{tool_name}", kind="tool", attributes={
            k: v for k, v in [
                ("tool.name", tool_name),
                ("tool.args", tool_args),
            ] if v
        })

    def chain(self, name: str) -> Generator[Span, None, None]:
        """Shorthand for chain/pipeline spans."""
        return self.span(name, kind="chain")

    def flush(self) -> list[Span]:
        """Export all completed root spans and return them."""
        for span in self._root_spans:
            self.exporter.export(span)
        return list(self._root_spans)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the full trace tree to a dict."""
        return {
            "tracer": self.name,
            "session_id": self.session_id,
            "spans": [s.to_dict() for s in self._root_spans],
        }
