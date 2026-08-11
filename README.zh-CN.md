# 🔍 agent-trace

[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**兼容 OTLP 的 AI 代理轻量级跟踪器。** 使用 LLM 调用、工具调用和链步骤的 Span 来检测你的代理。3 种导出器（控制台/文件/OTLP JSON），@trace 装饰器，零依赖。

代理可观测性工具链：agentlog → agentest → agent-trace → agent-drift → agent2ci。

```bash
pip install agent-trace
```

```python
from agent_trace import Tracer
tracer = Tracer(name="my-agent")
with tracer.llm("chat", model="gpt-4o"):
    pass
tracer.flush()
```

MIT © [wwb-bill](https://github.com/wwb-bill)
