from typing import Any

from task.tools.deployment.base_agent_tool import BaseAgentTool


class WebSearchAgentTool(BaseAgentTool):

    @property
    def deployment_name(self) -> str:
        return "web-search-agent"

    @property
    def name(self) -> str:
        return "web-search-agent"

    @property
    def description(self) -> str:
        return ("Web Search Agent. It can help you with performing research in WEB based on the user request. "
                "It can do WEB search (DuckDuckGo via MCP) and is able to fetch WEB pages content"
                "TOOL USAGE RECOMMENDATION: use this agent to retrieve factual data/extra context from the WEB to answer user queries")

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": "A prompt or instruction string to the agent describing the task and the expected result."
                },
                "propagate_history": {
                    "type": "boolean",
                    "default": False,
                    "description": ("A flag to control the messages context passed to the agent. When set to `False`, only user query is passed."
                                   "When set to `True` full message history between YOU and Web Search Agent is passed alongside the user query."
                                   "Set `True` for complex queries which require more context, set `False` for simple queries.")
                },
            },
            "required": [
                "prompt"
            ]
        }

    #+TODO:
    # Provide implementations of deployment_name (in core config), name, description and parameters.
    # Don't forget to mark them as @property
    # Parameters:
    #   - prompt: string. Required.
    #   - propagate_history: boolean
