"""Tests for Span data model."""

import time
from agent_trace import Span, SpanEvent


class TestSpan:
    def test_create_span(self):
        s = Span(name="test", kind="llm")
        assert s.name == "test"
        assert s.kind == "llm"
        assert len(s.trace_id) == 32  # uuid hex
        assert len(s.span_id) == 16
        assert s.status == "unset"
        assert s.end_time is None
        assert s.children == []

    def test_set_attribute(self):
        s = Span(name="test", kind="llm")
        s.set_attribute("llm.model", "gpt-4o")
        assert s.attributes["llm.model"] == "gpt-4o"

    def test_set_attributes(self):
        s = Span(name="test", kind="llm")
        s.set_attributes({"a": 1, "b": 2})
        assert s.attributes["a"] == 1
        assert s.attributes["b"] == 2

    def test_add_event(self):
        s = Span(name="test", kind="llm")
        ev = s.add_event("first_token", {"latency_ms": 150})
        assert ev.name == "first_token"
        assert ev.attributes["latency_ms"] == 150
        assert len(s.events) == 1

    def test_set_status(self):
        s = Span(name="test", kind="llm")
        s.set_status("error", "timeout")
        assert s.status == "error"
        assert s.status_message == "timeout"

    def test_finish(self):
        s = Span(name="test", kind="llm")
        assert s.end_time is None
        s.finish()
        assert s.end_time is not None

    def test_duration_ms(self):
        s = Span(name="test", kind="llm", start_time=time.time() - 0.5)
        s.end_time = s.start_time + 0.5
        assert 400 < s.duration_ms < 600  # ~500ms

    def test_duration_before_finish(self):
        s = Span(name="test", kind="llm", start_time=time.time() - 0.1)
        assert s.duration_ms > 0  # uses current time

    def test_to_dict(self):
        s = Span(name="test", kind="llm", trace_id="abc123", span_id="def456")
        s.set_attribute("model", "gpt-4o")
        s.finish()
        d = s.to_dict()
        assert d["name"] == "test"
        assert d["kind"] == "llm"
        assert d["trace_id"] == "abc123"
        assert d["span_id"] == "def456"
        assert "duration_ms" in d
        assert d["attributes"]["model"] == "gpt-4o"
        assert d["status"] == "unset"

    def test_to_dict_includes_children(self):
        parent = Span(name="parent", kind="agent")
        child = Span(name="child", kind="llm",
                     trace_id=parent.trace_id, parent_span_id=parent.span_id)
        parent.children.append(child)
        parent.finish()
        child.finish()
        d = parent.to_dict()
        assert len(d["children"]) == 1
        assert d["children"][0]["name"] == "child"

    def test_parent_span_id(self):
        s = Span(name="child", kind="llm", parent_span_id="parent123")
        d = s.to_dict()
        assert d["parent_span_id"] == "parent123"


class TestSpanEvent:
    def test_create_event(self):
        ev = SpanEvent(name="test_event", attributes={"key": "val"})
        assert ev.name == "test_event"
        assert ev.attributes["key"] == "val"
        assert ev.timestamp > 0

    def test_to_dict(self):
        ev = SpanEvent(name="e", attributes={"x": 1})
        d = ev.to_dict()
        assert d["name"] == "e"
        assert d["attributes"]["x"] == 1
        assert "timestamp" in d
