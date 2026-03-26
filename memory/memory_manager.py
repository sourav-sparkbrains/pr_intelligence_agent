"""

"""
from typing import List, Dict, Any, Optional

from utils.logger import get_logger

logger = get_logger()


class MemoryManager:
    def __init__(self, mongo: Any, qdrant: Any):
        """
        MemoryManager no longer needs embedder directly.
        QDrantStore handles embedding internally now.

        :param mongo: initialized MongoStore instance
        :param qdrant: initialized QDrantStore instance (already has embedder)
        """
        self.mongo = mongo
        self.qdrant = qdrant

    async def save_pr_reviews(self, pr_review_data: Dict[str, Any]) -> str:
        """
        Saves PR review to both MongoDB and Qdrant.
        No embedder param needed — qdrant handles it internally.

        :param pr_review_data: full PR review dict
        :return: MongoDB document ID
        """
        try:
            mongo_id = await self.mongo.save_pr_review(pr_review_data)

            pr_review_data["mongo_id"] = mongo_id

            if "_id" in pr_review_data:
                pr_review_data["_id"] = str(pr_review_data["_id"])

            await self.qdrant.save_pr_review(pr_review_data)

            logger.info(f"PR Review {pr_review_data.get('pr_number')} saved to both stores.")
            return mongo_id
        except Exception as e:
            logger.error(f"MemoryManager save failed: {e}")
            raise

    async def find_similar_mistake_patterns(self, diff_text: str, limit: int = 3) -> List[Dict]:
        """
        Finds semantically similar past PR mistakes.
        Qdrant handles embedding internally.

        :param diff_text: raw git diff text from current PR
        :param limit: max results to return
        """
        results = await self.qdrant.find_similar_patterns(diff_text, limit)
        return [point.payload for point in results.points]

    async def get_module_context(self, module: str) -> Optional[Dict]:
        """
        Fetches past PR history for a specific module from MongoDB.

        :param module: module name e.g. 'auth', 'payments'
        """
        return await self.mongo.get_module_history(module)

    async def track_mistake(self, pattern: str, module: str, pr_number: int):
        """
        Increments mistake pattern count in MongoDB.

        :param pattern: the mistake description
        :param module: which module it occurred in
        :param pr_number: PR where it was found
        """
        await self.mongo.increment_pattern(pattern, module, pr_number)