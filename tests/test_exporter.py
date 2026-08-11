"""Tests for exporters."""

import io
import json
import tempfile
from pathlib import Path
from agent_trace import (
    ConsoleExporter,
    FileExporter,
    OTLPJSONExporter,
    Tracer,
)


class TestConsoleExporter:
    def test_prints_tree(self):
        buf = io.StringIO()
        exp = ConsoleExporter(stream=buf)
        t = Tracer(name="test", exporter=exp)
        with t.span("root", kind="agent") as root:
            root.set_status("ok")
            with t.llm("chat", model="gpt-4o"):
                pass
        t.flush()
        output = buf.getvalue()
        assert "root" in output
        assert "chat" in output
        assert "ms" in output

    def test_shows_error_status(self):
        buf = io.StringIO()
        exp = ConsoleExporter(stream=buf)
        t = Tracer(name="test", exporter=exp)
        try:
            with t.span("fail", kind="agent"):
                raise ValueError("oops")
        except ValueError:
            pass
        t.flush()
        output = buf.getvalue()
        assert "fail" in output

    def test_shows_attributes(self):
        buf = io.StringIO()
        exp = ConsoleExporter(stream=buf)
        t = Tracer(name="test", exporter=exp)
        with t.llm("chat", model="gpt-4o", input_tokens=3500):
            pass
        t.flush()
        output = buf.getvalue()
        assert "gpt-4o" in output
        assert "3,500" in output


class TestFileExporter:
    def test_writes_jsonl(self):
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".jsonl") as tf:
            path = tf.name

        try:
            exp = FileExporter(path)
            t = Tracer(name="test", exporter=exp)
            with t.span("root", kind="agent") as root:
                root.set_status("ok")
            t.flush()
            exp.close()

            lines = Path(path).read_text().strip().split("\n")
            assert len(lines) == 1
            data = json.loads(lines[0])
            assert data["name"] == "root"
            assert data["kind"] == "agent"
            assert data["status"] == "ok"
        finally:
            Path(path).unlink(missing_ok=True)

    def test_writes_children_as_separate_lines(self):
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".jsonl") as tf:
            path = tf.name

        try:
            exp = FileExporter(path)
            t = Tracer(name="test", exporter=exp)
            with t.span("root", kind="agent"):
                with t.llm("chat"):
                    pass
            t.flush()
            exp.close()

            lines = Path(path).read_text().strip().split("\n")
            assert len(lines) == 2  # root + child flattened
        finally:
            Path(path).unlink(missing_ok=True)


class TestOTLPJSONExporter:
    def test_outputs_otlp_json(self):
        buf = io.StringIO()
        exp = OTLPJSONExporter(stream=buf)
        t = Tracer(name="test", exporter=exp)
        with t.span("root", kind="agent") as root:
            root.set_status("ok")
        t.flush()
        exp.close()

        output = buf.getvalue()
        data = json.loads(output)
        assert "resource_spans" in data
        rs = data["resource_spans"]
        assert len(rs) == 1
        spans = rs[0]["scope_spans"][0]["spans"]
        assert len(spans) == 1
        assert spans[0]["name"] == "root"

    def test_multiple_spans(self):
        buf = io.StringIO()
        exp = OTLPJSONExporter(stream=buf)
        t = Tracer(name="test", exporter=exp)
        with t.span("a", kind="agent"):
            pass
        with t.span("b", kind="agent"):
            pass
        t.flush()
        exp.close()

        data = json.loads(buf.getvalue())
        spans = data["resource_spans"][0]["scope_spans"][0]["spans"]
        assert len(spans) == 2
