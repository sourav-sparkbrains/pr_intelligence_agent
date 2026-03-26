"""

"""
import asyncio
from sentence_transformers import SentenceTransformer

from utils.logger import get_logger

logger = get_logger()

class Embedding:
    """

    """
    def __init__(self, model_name: str = "all-mpnet-base-v2"):
        """

        :param model_name:
        """
        logger.info(f"Loading 768-dim Embedding Model: {model_name}...")
        self.model = SentenceTransformer(model_name)
        self.vector_size = self.model.get_sentence_embedding_dimension()
        logger.info(f"Loaded Embedding Model: {model_name}...")

    async def get_embedding(self, text: str) -> list[float]:
        """

        :param text:
        :return:
        """
        try:
            loop = asyncio.get_running_loop()

            embedding = await loop.run_in_executor(
                None,
                self.model.encode,
                text
            )

            return embedding.tolist()
        except Exception as e:
            logger.error(f"Failed to get embedding: {e}")
            raise RuntimeError(f"Failed to get embedding")