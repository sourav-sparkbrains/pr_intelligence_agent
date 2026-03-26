"""

"""
from uuid import uuid4
from qdrant_client.conversions import common_types as types
from qdrant_client import AsyncQdrantClient, models

from utils.logger import get_logger
from utils.config import settings

logger = get_logger()


class QDrantStore:
    def __init__(self, embedder):
        """
        Embedder injected at init — no need to pass it to every method.
        Consistent with how MongoStore handles its dependencies.

        :param embedder: initialized Embedding instance from app.state
        """
        logger.info("Initializing QdrantDB Connection Pool...")
        self.client = AsyncQdrantClient(
            host=settings.QDRANT_HOST,
            port=settings.QDRANT_PORT
        )
        self.embedder = embedder

    async def create_collection_if_not_exists(self, collection_name: str, vector_size: int) -> None:
        try:
            exists = await self.client.collection_exists(collection_name)
            if not exists:
                await self.client.create_collection(
                    collection_name=collection_name,
                    vectors_config=models.VectorParams(
                        size=vector_size,
                        distance=models.Distance.COSINE
                    )
                )
                logger.info(f"Created Qdrant collection: {collection_name}")
        except Exception as e:
            logger.error(f"Failed to create Qdrant collection: {e}")
            raise RuntimeError("Vector storage unavailable.")

    async def save_pr_review(self, pr_data: dict) -> None:
        """
        Embeds and saves PR data to Qdrant.
        Embedder is now internal — callers don't need to pass it.

        :param pr_data: PR review dict with 'text' field to embed
        """
        try:
            text_to_embed = ",".join(pr_data["text"])
            if not text_to_embed:
                raise ValueError("No text to embed.")

            vector_id = str(uuid4())
            vector = await self.embedder.get_embedding(text_to_embed)

            await self.client.upsert(
                collection_name=settings.QDRANT_COLLECTION_NAME,
                points=[
                    models.PointStruct(
                        id=vector_id,
                        vector=vector,
                        payload=pr_data
                    )
                ]
            )
            logger.info(f"Successfully saved PR vector: {vector_id}")
        except Exception as e:
            logger.error(f"Qdrant save_pr_review failed: {e}")
            raise RuntimeError("Failed to store PR vector data.")

    async def find_similar_patterns(self, diff_text: str, limit: int = 5) -> types.QueryResponse:
        """
        Finds semantically similar PRs using vector search.
        Embedder is now internal — callers don't need to pass it.

        :param diff_text: raw git diff text to search against
        :param limit: max number of similar PRs to return
        """
        try:
            query_vector = await self.embedder.get_embedding(diff_text.strip())

            result = await self.client.query_points(
                collection_name=settings.QDRANT_COLLECTION_NAME,
                query=query_vector,
                limit=limit,
                with_payload=True,
                with_vectors=False,
            )

            return result
        except Exception as e:
            logger.error(f"Qdrant find_similar_patterns failed: {e}")
            raise ValueError(f"Qdrant find_similar_patterns failed")

    async def close(self):
        """Closes the Qdrant client connection."""
        await self.client.close()
        logger.info("Qdrant connection closed.")