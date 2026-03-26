"""

"""

import re
import httpx
from base64 import b64encode
from typing import Optional, Dict

from utils.config import settings
from utils.logger import get_logger

logger = get_logger()

class JiraAPI:
    """

    """
    def __init__(self):
        """

        """
        self.base_url = settings.JIRA_BASE_URL.rstrip('/')
        auth_str = f"{settings.JIRA_EMAIL}:{settings.JIRA_API_TOKEN}"
        self.auth_header = b64encode(auth_str.encode()).decode()

        self.headers = {
            "Authorization": f"Basic {self.auth_header}",
            "Accept": "application/json"
        }
        self.client = httpx.AsyncClient(base_url=self.base_url, headers=self.headers)

    def extract_ticket_id(self, text: str) -> str:
        """

        :param text:
        :return:
        """
        match = re.search(r'[A-Z]+-\d+', text)
        return match.group(0) if match else None

    async def get_ticket_details(self, ticket_id: str) -> dict:
        """

        :param ticket_id:
        :return:
        """
        url = f"/rest/api/3/issue/{ticket_id}"

        try:
            response = await self.client.get(url)
            response.raise_for_status()
            data = response.json()

            fields = data.get("fields", {})
            return {
                "key": ticket_id,
                "summary": fields.get("summary"),
                "description": fields.get("description"),
                # "acceptance_criteria": fields.get(settings.JIRA_AC_FIELD_ID)
            }
        except httpx.HTTPStatusError as e:
            logger.error(f"Jira API error: {e.response.status_code} for ticket {ticket_id}")
            raise ValueError(f"Jira API is not working")
        except Exception as e:
            logger.error(f"Unexpected error fetching Jira ticket: {e}")
            raise RuntimeError(f"Unexpected error fetching Jira ticket")

    async def close(self):
        """

        :return:
        """
        await self.client.aclose()

