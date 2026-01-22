"""Custom plugins for monitoring and logging agent activity."""

from typing import Any, Dict

from google.adk.agents.base_agent import BaseAgent
from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_request import LlmRequest
from google.adk.plugins.base_plugin import BasePlugin
from google.adk.tools.base_tool import BaseTool
from google.adk.tools.tool_context import ToolContext


class InvocationCounterPlugin(BasePlugin):
    """A Plugin that counts agent and tool invocations."""

    def __init__(self) -> None:
        """Initialize the plugin with counters."""
        super().__init__(name="count_invocation")
        self.agent_count: int = 0
        self.tool_count: int = 0
        self.llm_request_count: int = 0

    async def before_agent_callback(
        self, *, agent: BaseAgent, callback_context: CallbackContext
    ) -> None:
        """Count agent runs."""
        self.agent_count += 1
        print(f"[Plugin] Agent called: {agent.name}")
        print(f"[Plugin] Agent run count: {self.agent_count}")

    async def before_model_callback(
        self, *, callback_context: CallbackContext, llm_request: LlmRequest
    ) -> None:
        """Count LLM requests."""
        self.llm_request_count += 1
        print(f"[Plugin] LLM request made. LLM request count: {self.llm_request_count}")

    async def before_tool_callback(
        self, *, tool: BaseTool, tool_args: Dict[str, Any], tool_context: ToolContext
    ) -> None:
        """Count tool calls."""
        self.tool_count += 1
        print(f"[Plugin] Tool called: {tool.name}")
        print(f"[Plugin] Tool run count: {self.tool_count}")

    def get_stats(self) -> Dict[str, int]:
        """Get current invocation statistics."""
        return {
            "agent_count": self.agent_count,
            "tool_count": self.tool_count,
            "llm_request_count": self.llm_request_count
        }

    def reset_stats(self) -> None:
        """Reset all counters to zero."""
        self.agent_count = 0
        self.tool_count = 0
        self.llm_request_count = 0
