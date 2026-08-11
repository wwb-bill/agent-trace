"""Tests for @trace decorator."""

import io
from agent_trace import Tracer, ConsoleExporter, trace, set_default_tracer


class TestTraceDecorator:
    def test_wraps_function(self):
        @trace(kind="agent")
        def my_func(x: int) -> int:
            return x * 2

        result = my_func(5)
        assert result == 10

    def test_captures_args(self):
        buf = io.StringIO()
        t = Tracer(name="test", exporter=ConsoleExporter(stream=buf))
        set_default_tracer(t)

        @trace(kind="llm", capture_args=True, tracer=t)
        def analyze(text: str, model: str = "gpt-4o") -> str:
            return f"analyzed: {text}"

        result = analyze("hello")
        assert result == "analyzed: hello"
        t.flush()

        output = buf.getvalue()
        assert "analyze" in output  # function name as span name

    def test_captures_result(self):
        buf = io.StringIO()
        t = Tracer(name="test", exporter=ConsoleExporter(stream=buf))

        @trace(kind="agent", capture_result=True, tracer=t)
        def compute(x: int) -> int:
            return x + 1

        result = compute(41)
        assert result == 42
        t.flush()

    def test_custom_name(self):
        buf = io.StringIO()
        t = Tracer(name="test", exporter=ConsoleExporter(stream=buf))

        @trace(name="custom-span", kind="tool", tracer=t)
        def do_thing() -> str:
            return "done"

        do_thing()
        t.flush()
        output = buf.getvalue()
        assert "custom-span" in output

    def test_error_status(self):
        t = Tracer(name="test")

        @trace(kind="agent", tracer=t)
        def fail() -> None:
            raise RuntimeError("something broke")

        try:
            fail()
        except RuntimeError:
            pass

        t.flush()
        # The span should have been created and set to error
        # We can verify via the root spans
        spans = t._root_spans
        assert len(spans) == 1
        assert spans[0].status == "error"

    def test_preserves_function_metadata(self):
        @trace(kind="agent")
        def documented_func(x: int) -> str:
            """My docstring."""
            return str(x)

        assert documented_func.__name__ == "documented_func"
        assert documented_func.__doc__ == "My docstring."
