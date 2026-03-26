"""

"""
import hmac
import hashlib
import base64
import httpx
from typing import List

from utils.config import settings
from utils.logger import get_logger

logger = get_logger()


class GitHubClient:
    """
    Handles GitHub webhook signature verification and REST API calls.
    Follows same pattern as JiraAPI — httpx.AsyncClient initialized once at startup.
    """

    def __init__(self):
        """
        Initialize httpx async client with GitHub base URL and auth headers.
        Token auth — different from Jira's Basic auth.
        """
        self.headers = {
            "Authorization": f"Bearer {settings.GITHUB_TOKEN}",
            "Accept": "application/vnd.github.v3+json",
            "X-GitHub-Api-Version": "2022-11-28"
        }
        self.client = httpx.AsyncClient(
            base_url="https://api.github.com",
            headers=self.headers
        )

    def verify_signature(self, payload: bytes, signature: str, secret: str) -> bool:
        """
        Verifies GitHub webhook signature using HMAC SHA256.

        :param payload: raw request body bytes
        :param signature: X-Hub-Signature-256 header value
        :param secret: webhook secret from settings
        """
        if not signature or not secret:
            return False

        hash_object = hmac.new(
            secret.encode(),
            msg=payload,
            digestmod=hashlib.sha256
        )
        expected_signature = f"sha256={hash_object.hexdigest()}"
        return hmac.compare_digest(expected_signature, signature)

    async def get_pr_diff(self, repo: str, pr_number: int) -> str:
        """
        Fetches the raw diff for a PR.
        Uses different Accept header to get diff format instead of JSON.

        :param repo: full repo name e.g. "myorg/myrepo"
        :param pr_number: PR number
        """
        try:
            response = await self.client.get(
                f"/repos/{repo}/pulls/{pr_number}",
                headers={"Accept": "application/vnd.github.v3.diff"}
            )
            response.raise_for_status()
            return response.text
        except httpx.HTTPStatusError as e:
            logger.error(f"GitHub API error fetching diff: {e.response.status_code}")
            raise ValueError(f"Failed to fetch PR diff for #{pr_number}")
        except Exception as e:
            logger.error(f"Unexpected error fetching PR diff: {e}")
            raise RuntimeError(f"Failed to fetch PR diff")

    async def search_code(self, query: str, repo: str) -> List[str]:
        """
        Searches for files in repo that reference a function/class name.
        Much smarter than fetching all files — only returns relevant ones.

        :param query: function or class name to search for
        :param repo: full repo name e.g. "myorg/myrepo"
        :return: list of file paths that reference the query
        """
        try:
            response = await self.client.get(
                "/search/code",
                params={"q": f"{query} repo:{repo} language:Python"}
            )
            response.raise_for_status()
            data = response.json()

            return [item["path"] for item in data.get("items", [])]
        except httpx.HTTPStatusError as e:
            logger.error(f"GitHub code search error: {e.response.status_code}")
            raise ValueError(f"Failed to search code for: {query}")
        except Exception as e:
            logger.error(f"Unexpected error searching code: {e}")
            raise RuntimeError(f"Failed to search code")

    async def get_file_content(self, repo: str, file_path: str) -> str:
        """
        Fetches content of a specific file from GitHub.
        GitHub returns base64 encoded content — we decode it here.

        :param repo: full repo name e.g. "myorg/myrepo"
        :param file_path: path to file e.g. "auth/login.py"
        :return: decoded file content as string
        """
        try:
            response = await self.client.get(
                f"/repos/{repo}/contents/{file_path}"
            )
            response.raise_for_status()
            data = response.json()

            encoded_content = data.get("content", "")
            decoded = base64.b64decode(encoded_content).decode("utf-8")
            return decoded
        except httpx.HTTPStatusError as e:
            logger.error(f"GitHub API error fetching file: {e.response.status_code}")
            raise ValueError(f"Failed to fetch file: {file_path}")
        except Exception as e:
            logger.error(f"Unexpected error fetching file: {e}")
            raise RuntimeError(f"Failed to fetch file content")

    async def post_pr_comment(self, repo: str, pr_number: int, body: str) -> None:
        """
        Posts the final intelligence report as a comment on the GitHub PR.
        :param repo: full repo name e.g. "myorg/myrepo"
        :param pr_number: PR number
        :param body: Content
        :return: None
        """
        try:
            url = f"/repos/{repo}/issues/{pr_number}/comments"
            response = await self.client.post(url, json={"body": body})
            response.raise_for_status()
            logger.info(f"Successfully posted intelligence report to PR #{pr_number}")
        except Exception as e:
            logger.error(f"Failed to post GitHub comment: {e}")

    async def close(self):
        """Close the httpx client — called during FastAPI lifespan shutdown."""
        await self.client.aclose()
        logger.info("GitHub client closed.")