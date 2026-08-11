"""agent-trace — Lightweight OTLP-compatible tracer for AI agents.

Usage:
    from agent_trace import Tracer, ConsoleExporter

    tracer = Tracer(name="my-agent", exporter=ConsoleExporter())

    with tracer.span("main", kind="agent") as root:
        with tracer.llm("chat", model="gpt-4o", input_tokens=500) as llm_span:
            # ... LLM call ...
            llm_span.set_attribute("llm.tokens.output", 200)

        with tracer.tool("search", tool_name="web_search") as tool_span:
            # ... tool call ...
            tool_span.set_status("ok")

    tracer.flush()  # prints the trace tree
"""

from .span import Span, SpanEvent
from .tracer import Tracer
from .exporter import Exporter, ConsoleExporter, FileExporter, OTLPJSONExporter
from . import attrs
from .decorators import trace, set_default_tracer

__all__ = [
    "Span",
    "SpanEvent",
    "Tracer",
    "Exporter",
    "ConsoleExporter",
    "FileExporter",
    "OTLPJSONExporter",
    "attrs",
    "trace",
    "set_default_tracer",
]
