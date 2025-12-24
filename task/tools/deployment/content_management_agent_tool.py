from typing import Any

from task.tools.deployment.base_agent_tool import BaseAgentTool


class ContentManagementAgentTool(BaseAgentTool):

    @property
    def deployment_name(self) -> str:
        return "content-management-agent"

    @property
    def name(self) -> str:
        return "content-management-agent"
    @property
    def description(self) -> str:
        return ("Content Management Agent. It can help you to work with attachment files: content extractor and RAG search (supports PDF, TXT, CSV files)."
                "TOOL USAGE RECOMMENDATION: use this agent for searching information in large files/documents or processing small files/documents or their content.")

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": "A prompt or instruction string to the Content Management Agent describing the task and the expected result."
                },
                "propagate_history": {
                    "type": "boolean",
                    "default": False,
                    "description": ("A flag to control the messages context passed to the agent. When set to `False`, only user query is passed."
                                   "When set to `True` full message history between YOU and Content Management Agent is passed alongside the user query."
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
