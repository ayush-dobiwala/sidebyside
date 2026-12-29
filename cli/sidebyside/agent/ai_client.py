from typing import Any, Protocol

import anthropic
from pydantic import BaseModel

from sidebyside.agent.tools import ToolSpec

DEFAULT_MODEL = "claude-haiku-5-5"
MAX_OUTPUT_TOKENS = 16_000

PRICES_PER_MILLION_TOKENS = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-opus-5-5": (4.00, 20.00),
}
UNKNOWN_MODEL_PRICES = (10.00, 50.00)


class ToolCall(BaseModel):
    id: str
    name: str
    input: dict[str, Any]


class ToolResult(BaseModel):
    tool_call_id: str
    text: str
    is_error: bool = False


class AIReply(BaseModel):
    text: str = ""
    tool_calls: list[ToolCall] = []
    cost_usd: float = 0.0
    problem: str | None = None


class AIError(Exception):
    pass


class AIClient(Protocol):
    def start(self, system: str, message: str, tools: list[ToolSpec]) -> AIReply: ...

    def send_tool_results(self, results: list[ToolResult]) -> AIReply: ...


class ClaudeClient:
    def __init__(self, model: str = DEFAULT_MODEL) -> None:
        self.model = model
        self.client = anthropic.Anthropic()
        self.system = ""
        self.tools: list[dict[str, Any]] = []
        self.messages: list[dict[str, Any]] = []

    def start(self, system: str, message: str, tools: list[ToolSpec]) -> AIReply:
        self.system = system
        self.tools = [to_claude_tool(tool) for tool in tools]
        self.messages = [{"role": "user", "content": message}]
        return self.ask()

    def send_tool_results(self, results: list[ToolResult]) -> AIReply:
        self.messages.append({"role": "user", "content": [to_claude_tool_result(result) for result in results]})
        return self.ask()

    def ask(self) -> AIReply:
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=MAX_OUTPUT_TOKENS,
                system=self.system,
                tools=self.tools,
                messages=self.messages,
            )
        except anthropic.AuthenticationError as error:
            raise AIError("Claude rejected the credentials. Set ANTHROPIC_API_KEY or run `ant auth login`.") from error
        except anthropic.RateLimitError as error:
            raise AIError("Claude is rate limiting requests. Wait a bit and try again.") from error
        except anthropic.APIConnectionError as error:
            raise AIError("Could not reach Claude. Check your internet connection.") from error
        except anthropic.APIStatusError as error:
            raise AIError(f"Claude returned an error ({error.status_code}): {error.message}") from error

        self.messages.append({"role": "assistant", "content": response.content})
        return to_reply(response, self.model)


def to_claude_tool(tool: ToolSpec) -> dict[str, Any]:
    return {"name": tool.name, "description": tool.description, "input_schema": tool.input_schema}


def to_claude_tool_result(result: ToolResult) -> dict[str, Any]:
    return {
        "type": "tool_result",
        "tool_use_id": result.tool_call_id,
        "content": result.text,
        "is_error": result.is_error,
    }


def to_reply(response: anthropic.types.Message, model: str) -> AIReply:
    text = "".join(block.text for block in response.content if block.type == "text")
    tool_calls = [
        ToolCall(id=block.id, name=block.name, input=block.input)
        for block in response.content
        if block.type == "tool_use"
    ]
    cost = estimate_cost(model, response.usage.input_tokens, response.usage.output_tokens)

    problem = None
    if response.stop_reason == "max_tokens":
        problem = "Claude's answer was cut off because it was too long."
    elif response.stop_reason == "refusal":
        problem = "Claude declined to continue."
    if problem is not None:
        tool_calls = []

    return AIReply(text=text, tool_calls=tool_calls, cost_usd=cost, problem=problem)


def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    input_price, output_price = PRICES_PER_MILLION_TOKENS.get(model, UNKNOWN_MODEL_PRICES)
    return (input_tokens * input_price + output_tokens * output_price) / 1_000_000
