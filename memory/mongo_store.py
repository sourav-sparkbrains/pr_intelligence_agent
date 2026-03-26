"""

"""
import certifi
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.server_api import ServerApi
from typing import Optional, Dict, Any

from utils.logger import get_logger
from utils.config import settings

logger = get_logger()

class MongoStore:
    def __init__(self):
        """

        """
        logger.info("Initializing MongoDB Connection Pool...")
        self.client = AsyncIOMotorClient(
            settings.MONGO_URI,
            server_api=ServerApi('1'),
            maxPoolSize=10,
            minPoolSize=1,
            maxIdleTimeMS=60000,
            tls=True,
            tlsCAFile=certifi.where()
        )
        self.db = self.client[settings.MONGO_DB_NAME]
        self.collection = self.db[settings.MONGO_COLLECTION_PR]

    async def ensure_indexes(self) -> None:
        """Verify indexes once at startup."""
        try:
            await self.collection.create_index([("pr_number", 1), ("repo", 1)], unique=True)
            logger.info("MongoDB indexes verified.")
        except Exception as e:
            logger.error(f"Failed to create MongoDB indexes: {e}")

    async def save_pr_review(self, review_data: Dict[str, Any]) -> str:
        """
        Stores a PR review document.
        Schema: pr_number, repo, author, module, files_changed,
        jira_ticket, mistakes_found, risk_level, timestamp
        """
        try:
            if "timestamp" not in review_data:
                review_data["timestamp"] = datetime.now(timezone.utc)

            result = await self.collection.insert_one(review_data)
            return str(result.inserted_id)
        except Exception as e:
            logger.error(f"MongoDB Insert Error: {e}")
            raise RuntimeError("Database storage failure")

    async def get_module_history(self, module: str) -> Optional[Dict]:
        """Fetch a specific module history."""
        try:
            return await self.collection.find_one({"module": module})
        except Exception as e:
            logger.error(f"Error fetching module history: {e}")
            raise ValueError("Database storage failure")

    async def increment_pattern(self, pattern: str, module: str, pr_number: int) -> None:
        """

        :param pattern:
        :param module:
        :param pr_number:
        :return:
        """
        try:
            await self.db["mistake_patterns"].update_one(
                {"pattern": pattern, "module": module},
                {
                    "$inc": {"occurrences": 1},
                    "$addToSet": {"pr_numbers": pr_number},
                    "$set": {"last_seen": datetime.now(timezone.utc)}
                },
                upsert=True
            )
            logger.info(f"Pattern incremented for {module}: {pattern}")
        except Exception as e:
            logger.error(f"Failed to increment mistake pattern: {e}")
            raise RuntimeError("Database storage failure")

    def close(self):
        """Close the connection pool."""
        self.client.close()
        logger.info("MongoDB connection closed.")
