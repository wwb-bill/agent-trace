"""Decorators for automatic span instrumentation."""

from __future__ import annotations

import functools
import time
from typing import Any, Callable

from .tracer import Tracer
from .span import Span


def trace(
    name: str | None = None,
    kind: str = "agent",
    tracer: Tracer | None = None,
    capture_args: bool = False,
    capture_result: bool = False,
) -> Callable:
    """Decorator: wrap a function call in a span.

    Args:
        name: Span name (defaults to function name).
        kind: Span kind.
        tracer: Tracer to use (uses a module-level default if None).
        capture_args: Include function arguments in span attributes.
        capture_result: Include return value summary in span attributes.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            t = tracer or _default_tracer()
            span_name = name or func.__name__

            attrs: dict[str, Any] = {"code.function": func.__name__}
            if capture_args:
                if args:
                    attrs["code.args"] = str(args)[:200]
                if kwargs:
                    attrs["code.kwargs"] = str(kwargs)[:200]

            with t.span(span_name, kind=kind, attributes=attrs) as span:
                result = func(*args, **kwargs)
                if capture_result and result is not None:
                    span.set_attribute("code.result_summary", str(result)[:200])
                span.set_status("ok")
                return result

        return wrapper
    return decorator


_default: Tracer | None = None


def _default_tracer() -> Tracer:
    global _default
    if _default is None:
        from .tracer import Tracer as T
        _default = T(name="default")
    return _default


def set_default_tracer(tracer: Tracer) -> None:
    """Set the module-level default tracer for @trace decorators."""
    global _default
    _default = tracer
