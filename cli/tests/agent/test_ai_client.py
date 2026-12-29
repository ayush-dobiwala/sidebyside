import anthropic
import pytest

from sidebyside.agent.tools import TOOL_SPECS
from sidebyside.agent.ai_client import ToolResult, estimate_cost, to_claude_tool, to_claude_tool_result, to_reply


def claude_message(content: list[dict], stop_reason: str = "tool_use") -> anthropic.types.Message:
    return anthropic.types.Message.model_validate(
        {
            "id": "msg_test",
            "type": "message",
            "role": "assistant",
            "model": "claude-haiku-5-5",
            "content": content,
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {"input_tokens": 1_000_000, "output_tokens": 100_000},
        }
    )


def test_tool_spec_becomes_a_claude_tool() -> None:
    tool = to_claude_tool(TOOL_SPECS[0])
    assert tool == {"name": "read_diff", "description": TOOL_SPECS[0].description, "input_schema": TOOL_SPECS[0].input_schema}


def test_tool_result_keeps_the_call_id_and_error_flag() -> None:
    result = to_claude_tool_result(ToolResult(tool_call_id="toolu_1", text="bad path", is_error=True))
    assert result == {"type": "tool_result", "tool_use_id": "toolu_1", "content": "bad path", "is_error": True}


def test_reply_reads_text_and_tool_calls() -> None:
    message = claude_message(
        [
            {"type": "text", "text": "Let me look at the change."},
            {"type": "tool_use", "id": "toolu_1", "name": "read_diff", "input": {}},
        ]
    )
    reply = to_reply(message, "claude-haiku-5-5")
    assert reply.text == "Let me look at the change."
    assert [call.name for call in reply.tool_calls] == ["read_diff"]
    assert reply.problem is None


def test_cut_off_reply_runs_no_tools() -> None:
    message = claude_message([{"type": "tool_use", "id": "toolu_1", "name": "send_request", "input": {}}], "max_tokens")
    reply = to_reply(message, "claude-haiku-5-5")
    assert reply.tool_calls == []
    assert reply.problem is not None


def test_cost_uses_haiku_prices() -> None:
    assert estimate_cost("claude-haiku-5-5", 1_000_000, 100_000) == pytest.approx(0.15)


def test_unknown_model_uses_the_highest_prices() -> None:
    assert estimate_cost("some-new-model", 1_000_000, 0) == 10.00