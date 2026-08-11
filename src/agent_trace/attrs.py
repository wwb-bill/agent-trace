"""Standard attribute names for AI agent spans (OTLP semantic conventions)."""

# ── Span kinds ──
SPAN_KIND_LLM = "llm"
SPAN_KIND_TOOL = "tool"
SPAN_KIND_CHAIN = "chain"
SPAN_KIND_AGENT = "agent"

# ── LLM attributes ──
LLM_SYSTEM = "llm.system"            # e.g. "openai", "anthropic"
LLM_MODEL = "llm.model"              # e.g. "gpt-4o", "claude-sonnet-4-6"
LLM_TOKENS_INPUT = "llm.tokens.input"
LLM_TOKENS_OUTPUT = "llm.tokens.output"
LLM_TEMPERATURE = "llm.temperature"
LLM_REQUEST_ID = "llm.request_id"

# ── Tool attributes ──
TOOL_NAME = "tool.name"
TOOL_ARGS = "tool.args"              # JSON-encoded args
TOOL_RESULT_SUMMARY = "tool.result_summary"
TOOL_ERROR = "tool.error"

# ── Agent/chain attributes ──
AGENT_NAME = "agent.name"
CHAIN_NAME = "chain.name"
AGENT_STEP = "agent.step"
AGENT_INPUT = "agent.input"
AGENT_OUTPUT = "agent.output"

# ── General attributes ──
TRACE_SESSION = "trace.session_id"
