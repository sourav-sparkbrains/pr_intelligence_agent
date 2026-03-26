"""

"""
from typing import Any, List, Optional
from langchain_core.messages import BaseMessage, AIMessage, HumanMessage
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.outputs import ChatGeneration, ChatResult

from providers.qwen_provider import QwenProvider
from utils.logger import get_logger

logger = get_logger()


class QwenChatModel(BaseChatModel):
    """
    LangChain compatible wrapper for QwenProvider.
    Converts LangChain message format to plain string for QwenProvider.
    Makes Qwen a drop-in replacement for ChatOpenAI, ChatAnthropic etc.
    """

    llm: Any

    class Config:
        arbitrary_types_allowed = True

    def __init__(self, llm: QwenProvider, **kwargs):
        """
        :param llm: initialized QwenProvider instance from app.state
        """
        super().__init__(llm=llm, **kwargs)

    @property
    def _llm_type(self) -> str:
        return "qwen-custom"

    def _format_messages(self, messages: List[BaseMessage]) -> str:
        """
        Extracts the latest human message from conversation history.
        Loops in reverse because the most recent message is what we want.
        Only grabs HumanMessage — ignores SystemMessage, AIMessage etc.

        :param messages: list of LangChain messages
        :return: plain string query for QwenProvider
        """
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage):
                return msg.content
        return messages[-1].content if messages else ""

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Any = None,
        **kwargs: Any
    ) -> ChatResult:
        """
        Sync generate — required by BaseChatModel.
        Not used in our async setup but must be implemented.
        """
        raise NotImplementedError(
            "QwenChatModel only supports async — use ainvoke() not invoke()"
        )

    async def _agenerate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Any = None,
        **kwargs: Any
    ) -> ChatResult:
        """
        Async generate — called by LangChain/DeepAgents internally.
        Converts messages → string → calls QwenProvider → wraps in ChatResult.

        :param messages: LangChain message list
        :param stop: optional stop sequences
        """
        try:
            query = self._format_messages(messages)

            response = await self.llm.generate(query)

            generation = ChatGeneration(message=AIMessage(content=response))
            return ChatResult(generations=[generation])

        except Exception as e:
            logger.error(f"QwenChatModel generation failed: {e}")
            raise RuntimeError(f"QwenChatModel generation failed: {e}")