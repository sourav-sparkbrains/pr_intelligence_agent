from typing import Protocol

class LLMProvider(Protocol):
    """

    """
    async def generate(self, query,  **kwargs) -> str:
        """

        :param query:
        :param kwargs:
        :return:
        """
        pass