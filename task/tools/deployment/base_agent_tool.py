import json
from abc import ABC, abstractmethod
from copy import deepcopy
from typing import Any

from aidial_client import AsyncDial
from aidial_sdk.chat_completion import Message, Role, CustomContent, Stage, Attachment
from pydantic import StrictStr

from task.tools.base_tool import BaseTool
from task.tools.models import ToolCallParams
from task.utils.stage import StageProcessor


class BaseAgentTool(BaseTool, ABC):

    def __init__(self, endpoint: str):
        self.endpoint = endpoint

    @property
    @abstractmethod
    def deployment_name(self) -> str:
        pass

    async def _execute(self, tool_call_params: ToolCallParams) -> str | Message:

        adial_client = AsyncDial(base_url=self.endpoint,
                                 api_key=tool_call_params.api_key,
                                 api_version='2025-01-01-preview')

        chunks = await adial_client.chat.completions.create(
            stream=True,
            messages=self._prepare_messages(tool_call_params=tool_call_params),
            deployment_name=self.deployment_name,
            extra_headers={'x-conversation-id': tool_call_params.conversation_id}
        )

        content = ''
        custom_content_result: CustomContent = CustomContent(attachments=[])
        stages_map: dict[int, Stage] = {}
        async for chunk in chunks:
            if chunk.choices and len(chunk.choices) > 0:
                delta = chunk.choices[0].delta
                if delta and delta.content:
                    tool_call_params.stage.append_content(delta.content)
                    content += delta.content
                if custom_content := delta.custom_content:
                    if custom_content.attachments:
                        custom_content_result.attachments.extend(custom_content.attachments)

                    if custom_content.state:
                        custom_content_result.state = custom_content.state

                    # propagating stages
                    custom_content_dict = custom_content.dict(exclude_none=True)
                    if stages := custom_content_dict.get("stages"):
                        for stage in stages:
                            idx = stage["index"]
                            if opened_stage := stages_map.get(idx):
                                if stg_content := stage.get("content"):
                                    opened_stage.append_content(stg_content)
                                elif stg_attachments := stage.get("attachments"):
                                    for stg_attachment in stg_attachments:
                                        opened_stage.add_attachment(Attachment(**stg_attachment))
                                elif stage.get("status") and stage.get("status") == 'completed':
                                    StageProcessor.close_stage_safely(stages_map[idx])
                            else:
                                stages_map[idx] = StageProcessor.open_stage(tool_call_params.choice, stage.get("name"))

        # closing stage
        for stage in stages_map.values():
            StageProcessor.close_stage_safely(stage)

        for attachment in custom_content_result.attachments:
            tool_call_params.choice.add_attachment(
                Attachment(**attachment.dict(exclude_none=True))
            )

        return Message(
            role=Role.TOOL,
            tool_call_id=tool_call_params.tool_call.id,
            content=content,
            custom_content=custom_content_result
        )

        #+TODO:
        # 1. All the agents that will used as tools will have two parameters in request:
        #   - `prompt` (the request to agent)
        #   - `propagate_history`, boolean whether we need to propagate the history of communication with called agent
        # 2. Use AsyncDial (api_version='2025-01-01-preview'), call the agent with steaming option.
        #    Here, actually, you can find one of the most powerful features of DIAL - Unified protocol. All the
        #    applications that provide `/chat/completions` endpoint and following Unified protocol - can `communicate`
        #    between each other though Unified protocol (that is OpenAI compatible), in other words, applications can
        #    `communicate` between each other like they communication with OpenAI models (Unified protocol is OpenAI compatible).
        #    The second powerful feature is that the application that makes the call provides with whole context and
        #    responsible to manage this context. So, like we calling the model and provide it with the whole history in
        #    the same way we are working with applications, the application that makes a call provide the conversation history.
        #    ⚠️ To provide proper message history you need to implement the `_prepare_messages` method!
        #    ⚠️ Don't forget to include as extra_headers `x-conversation-id`!
        # 3. Prepare:
        #   - `content` variable, here we will collect the streamed content
        #   - `custom_content: CustomContent` variable, here we will collect variable CustomContent from agent response
        #   - `stages_map: dict[int, Stage]` variable, here will be persisted propagated stages
        # 4. Iterate through chunks and:
        #   - Stream content to the Stage (from tool_call_params) for this tool call
        #   - For custom_content:
        #       - set `state` from response CustomContent to the `custom_content`
        #       - in attachments are found propagate them to choice
        #       - Optional:
        #           Stages propagation: convert response CustomContent to dict and if stages are present:
        #           - each Stage has it is `index`, it will be returned in each chunk. If stage by such index is present
        #             in `stages_map` then you need to propagate content, otherwise you need to create stage
        #           - propagate stage name from response to propagated stage name, the same story for `content` and `attachments`
        #           - if response stage has `status = completed` - we need to close such stage
        # 5. Ensure that stages are closed (just iterate through them and close safely with StageProcessor)
        # 6. Return Tool message
        #    ⚠️ Remember, tool message must have tool call id, also don't forget to add `custom_content` since we need
        #       to save properly tool history to choice state later

    def _collect_relevant_history(self, history: list[Message]):
        relevant_messages = []
        for idx, message in enumerate(history):
            if message.role == Role.ASSISTANT and message.custom_content and message.custom_content.state:
                agent_state_map = message.custom_content.state
                current_agent_state = agent_state_map.get(self.name)

                if current_agent_state:
                    # 1. add user request (user message is always before assistant message)
                    relevant_messages.append(history[idx - 1].dict(exclude_none=True))

                    # 2. Copy assistant message with relevant state
                    message_copy = deepcopy(message)
                    message_copy.custom_content.state = current_agent_state
                    relevant_messages.append(message_copy.dict(exclude_none=True))

    def _prepare_messages(self, tool_call_params: ToolCallParams) -> list[dict[str, Any]]:
        tool_arguments = json.loads(tool_call_params.tool_call.function.arguments)
        prompt = tool_arguments["prompt"]
        propagate_history = bool(tool_arguments.get("propagate_history", False))

        messages = self._collect_relevant_history(tool_call_params.messages) if propagate_history else []

        custom_content = tool_call_params.messages[-1].custom_content
        messages.append(
            {
                "role": "user",
                "content": prompt,
                "custom_content": custom_content.dict(exclude_none=True) if custom_content else None,
            }
        )

        return messages
        #+TODO:
        # In here we will manage the context for the agent that we are going to call.
        # We support two modes:
        #   - One-shot: only one user message to the Agent with prompt
        #   - Propagate whole Per-To-Per history between this Agent and the Agent that we are calling
        # ---
        # 1. Get: `prompt` and `propagate_history` params from tool call
        # 2. Prepare empty `messages` array, here we will collect history with Per-To-Per communication between this
        #    agent and the agent that we are colling
        # 3. Collect the proper history, iterate through messages and:
        #   - In Assistant messages presented the state with tool_call_history, we need to properly unpack it. If message
        #   from assistant and in custom content present state and in this state present history for this `self.name`
        #   (self.name is the key in state to get tool_call_history from the agent that we are going to call), then
        #   firstly add to `messages` user message that is going before the assistant message and then add assistant
        #   message. For assistant message you need to make a deepcopy and refactor the state for copied message, instead
        #   of the whole state you need to get from the state value by `self.name`
        # 4. Lastly, add the user message with `prompt` and don't forget about the custom_content