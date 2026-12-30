from unittest.mock import Mock

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult

PHOTO = "새벽 라디오 하는 사진 보내 줘"
GREETING = "안녕! 오늘도 만나서 반가워."
CAPTION = "새벽 라디오 하는 모습이야!"


class MockModel(BaseChatModel):
    calls: Mock
    interrupt: bool = False

    @property
    def _llm_type(self):
        return "offline"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        self.calls("agent")
        if isinstance(messages[-1], ToolMessage):
            answer = AIMessage(content=CAPTION)
        elif PHOTO in messages[-1].text:
            answer = AIMessage(
                content="", tool_calls=[{"id": "photo1", "name": "send_photo", "args": {"scene": "새벽 라디오"}}]
            )
        else:
            answer = AIMessage(content=GREETING)
        return ChatResult(generations=[ChatGeneration(message=answer)])

    async def astream(self, input, config=None, **kwargs):
        self.calls("final")
        text = CAPTION if PHOTO in input[-1].text else GREETING
        yield AIMessageChunk(content=text[:3])
        if self.interrupt:
            raise RuntimeError("테스트용 응답 중단")
        yield AIMessageChunk(content=text[3:])
