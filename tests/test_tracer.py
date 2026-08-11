"""Tests for Tracer."""

import io
import pytest
from agent_trace import Tracer, ConsoleExporter, Span


class TestTracer:
    def test_create_tracer(self):
        t = Tracer(name="test-agent")
        assert t.name == "test-agent"
        assert t.session_id is not None
        assert len(t.session_id) == 12

    def test_span_context_manager(self):
        t = Tracer(name="test")
        with t.span("step1", kind="agent") as s:
            s.set_attribute("x", 1)
            assert t.current_span is s
        assert t.current_span is None
        assert s.end_time is not None
        assert s.attributes["x"] == 1

    def test_nested_spans(self):
        t = Tracer(name="test")
        with t.span("root", kind="agent") as root:
            with t.span("child", kind="llm") as child:
                child.set_attribute("model", "gpt-4o")

        assert child.parent_span_id == root.span_id
        assert child.trace_id == root.trace_id
        assert child in root.children

    def test_llm_shorthand(self):
        t = Tracer(name="test")
        with t.llm("chat", model="gpt-4o", input_tokens=500, output_tokens=200) as s:
            pass
        assert s.kind == "llm"
        assert s.attributes["llm.model"] == "gpt-4o"
        assert s.attributes["llm.tokens.input"] == 500
        assert s.attributes["llm.tokens.output"] == 200

    def test_tool_shorthand(self):
        t = Tracer(name="test")
        with t.tool("search", tool_name="web_search", tool_args='{"q":"hello"}') as s:
            pass
        assert s.kind == "tool"
        assert s.attributes["tool.name"] == "web_search"
        assert s.attributes["tool.args"] == '{"q":"hello"}'

    def test_chain_shorthand(self):
        t = Tracer(name="test")
        with t.chain("pipeline") as s:
            pass
        assert s.kind == "chain"

    def test_error_propagation(self):
        t = Tracer(name="test")
        with pytest.raises(ValueError, match="boom"):
            with t.span("failing", kind="agent") as s:
                raise ValueError("boom")
        assert s.status == "error"
        assert "boom" in s.status_message
        assert any(e.name == "exception" for e in s.events)

    def test_error_doesnt_break_stack(self):
        t = Tracer(name="test")
        try:
            with t.span("outer", kind="agent") as outer:
                with t.span("inner", kind="llm") as inner:
                    raise RuntimeError("fail")
        except RuntimeError:
            pass
        assert inner.status == "error"
        # outer also gets error — exception propagates through both __exit__ calls
        assert outer.status == "error"
        assert t.current_span is None  # stack is cleaned up

    def test_flush(self):
        buf = io.StringIO()
        t = Tracer(name="test", exporter=ConsoleExporter(stream=buf))
        with t.span("root", kind="agent") as root:
            with t.llm("chat", model="gpt-4o") as llm:
                llm.set_status("ok")
        spans = t.flush()
        assert len(spans) == 1
        assert spans[0] is root
        output = buf.getvalue()
        assert "root" in output
        assert "chat" in output

    def test_flush_console_output(self):
        buf = io.StringIO()
        t = Tracer(name="test", exporter=ConsoleExporter(stream=buf))
        with t.span("main", kind="agent") as root:
            root.set_status("ok")
            with t.llm("call", model="gpt-4o"):
                pass
        t.flush()
        output = buf.getvalue()
        assert "agent" in output
        assert "llm" in output
        assert "main" in output
        assert "call" in output

    def test_to_dict(self):
        t = Tracer(name="test")
        with t.span("root", kind="agent") as root:
            root.set_status("ok")
        d = t.to_dict()
        assert d["tracer"] == "test"
        assert d["session_id"] == t.session_id
        assert len(d["spans"]) == 1
        assert d["spans"][0]["name"] == "root"

    def test_multiple_root_spans(self):
        t = Tracer(name="test")
        with t.span("a", kind="agent"):
            pass
        with t.span("b", kind="agent"):
            pass
        spans = t.flush()
        assert len(spans) == 2
        assert spans[0].name == "a"
        assert spans[1].name == "b"

    def test_trace_id_inheritance(self):
        t = Tracer(name="test")
        with t.span("root", kind="agent") as root:
            with t.span("child", kind="llm") as child:
                with t.span("grandchild", kind="tool") as gc:
                    pass
        assert child.trace_id == root.trace_id
        assert gc.trace_id == root.trace_id
        assert gc.parent_span_id == child.span_id

    def test_current_span(self):
        t = Tracer(name="test")
        assert t.current_span is None
        with t.span("a", kind="agent") as a:
            assert t.current_span is a
            with t.span("b", kind="llm") as b:
                assert t.current_span is b
            assert t.current_span is a
        assert t.current_span is None
