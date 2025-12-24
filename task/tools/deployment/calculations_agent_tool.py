from typing import Any

from task.tools.deployment.base_agent_tool import BaseAgentTool


class CalculationsAgentTool(BaseAgentTool):

    @property
    def deployment_name(self) -> str:
        return "calculations-agent"

    @property
    def name(self) -> str:
        return "calculations-agent"

    @property
    def description(self) -> str:
        return """Calculation Agent. It can help you perform calculations to get accurate results for the user query. 
        It can write and execute code so it is capable to make complex calculation as well as make plotly graphics and chart bars. For simpler arithmetical it has a calculator. 
        TOOL USAGE RECOMMENDATION: use this agent to calculate accurate results, verify result, build graphs, prepare some intermediate results to answer user queries. 
        """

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
                                   "When set to `True` full message history between YOU and Calculation Agent is passed alongside the user query."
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
