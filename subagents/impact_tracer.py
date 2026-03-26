"""

"""
import re
import ast
import asyncio
from typing import Any, List
from langchain.tools import tool

from utils.logger import get_logger

logger = get_logger()

def make_impact_tracer_tool(gh_client: Any):
    """
    Factory — injects gh_client via closure.
    Don't pass whole app_state — only inject what you actually need.

    :param gh_client: initialized GitHubClient from app.state
    """

    async def get_extract_modules(repo: str, pr_number: int) -> List[str]:
        """
        Extracts changed function/class names from PR diff using regex.
        No LLM needed — pure Python.

        :param repo: full repo name e.g. "myorg/myrepo"
        :param pr_number: PR number
        """
        try:
            diff_text = await gh_client.get_pr_diff(repo, pr_number)

            pattern = r"^[+-]\s*(?:class|def)\s+([a-zA-Z_]\w*)"
            matches = re.findall(pattern, diff_text, re.MULTILINE)
            names = list(set(matches))

            logger.info(f"Found {len(names)} changed functions/classes: {names}")
            return names

        except Exception as e:
            logger.error(f"Failed to extract modules: {e}")
            raise ValueError(f"Failed to extract modules")

    async def get_affected_files(names: List[str], repo: str) -> List[str]:
        """
        Searches GitHub for files referencing the changed functions.
        Uses asyncio.gather — all searches run in parallel, not one by one.

        :param names: changed function/class names
        :param repo: full repo name — needed for search_code
        """
        try:
            if not names:
                return []

            search_results = await asyncio.gather(*[
                gh_client.search_code(name, repo)
                for name in names
            ])

            all_files = []
            for files in search_results:
                all_files.extend(files)

            unique_files = list(set(all_files))
            logger.info(f"Found {len(unique_files)} affected files: {unique_files}")
            return unique_files

        except Exception as e:
            logger.error(f"Failed to get affected files: {e}")
            raise ValueError(f"Failed to get affected files")

    async def get_confirmed_usages(
        repo: str,
        affected_files: List[str],
        names: List[str]
    ) -> List[str]:
        """
        Fetches each file and AST parses it to confirm ACTUAL function calls.
        Filters out files that just mention the name in comments.

        :param repo: full repo name
        :param affected_files: file paths to check
        :param names: function/class names to look for
        """
        confirmed = []

        for file_path in affected_files:
            try:
                content = await gh_client.get_file_content(repo, file_path)

                tree = ast.parse(content)

                for node in ast.walk(tree):
                    if isinstance(node, ast.Call):
                        if isinstance(node.func, ast.Name):
                            if node.func.id in names:
                                confirmed.append(file_path)
                                break
                        elif isinstance(node.func, ast.Attribute):
                            if node.func.attr in names:
                                confirmed.append(file_path)
                                break

            except SyntaxError:
                logger.warning(f"Skipping {file_path} — syntax error")
                continue
            except Exception as e:
                logger.error(f"Failed to parse {file_path}: {e}")
                continue

        logger.info(f"Confirmed actual usage in: {confirmed}")
        return confirmed

    @tool
    async def impact_tracer_tool(repo: str, pr_number: int) -> dict:
        """
        Traces the blast radius of a PR by finding all files that
        use the changed functions or classes.

        :param repo: full repo name e.g. "myorg/myrepo"
        :param pr_number: PR number to analyze
        """
        try:
            changed_names = await get_extract_modules(repo, pr_number)
            if not changed_names:
                return {
                    "changed_functions": [],
                    "affected_files": [],
                    "confirmed_usages": [],
                    "risk_level": "low",
                    "summary": "No function or class changes detected in this PR."
                }

            affected_files = await get_affected_files(changed_names, repo)

            confirmed = await get_confirmed_usages(repo, affected_files, changed_names)

            if len(confirmed) == 0:
                risk_level = "low"
            elif len(confirmed) <= 3:
                risk_level = "medium"
            else:
                risk_level = "high"

            return {
                "changed_functions": changed_names,
                "affected_files": affected_files,
                "confirmed_usages": confirmed,
                "risk_level": risk_level,
                "summary": (
                    f"{len(changed_names)} function(s) changed, "
                    f"{len(confirmed)} file(s) confirmed using them. "
                    f"Risk: {risk_level.upper()}"
                )
            }

        except Exception as e:
            logger.error(f"Impact tracer failed: {e}")
            raise ValueError(f"Impact tracing failed")

    return impact_tracer_tool


impact_subagent_config = {
    "name": "Impact-Tracer",
    "description": "Analyzes the blast radius of PR changes by finding all files that use the modified functions or classes.",
    "system_prompt": (
        "You are the Impact Tracer Agent. Your goal is to find every file that could "
        "break because of the current PR changes.\n\n"
        "STEPS:\n"
        "1. Use 'impact_tracer_tool' with the repo name and PR number.\n"
        "2. Report which functions/classes were changed.\n"
        "3. List all files confirmed to use those functions.\n"
        "4. Report the risk level: low / medium / high.\n"
        "5. Warn the orchestrator if risk is HIGH — breaking changes likely.\n\n"
        "Be specific — name the files and functions. The orchestrator needs this "
        "to decide the final risk tag for the PR description."
    ),
}