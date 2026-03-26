from typing import Any
from langchain.tools import tool


def make_pattern_finder_tool(memory_manager: Any):
    """
    Factory function — bakes memory_manager into the tool via closure.
    LLM only sees diff_text as a parameter, never the memory_manager.

    :param memory_manager: initialized MemoryManager instance from app.state
    """

    @tool
    async def pattern_finder_tool(diff_text: str) -> dict:
        """
        Searches historical PR memory for patterns similar to the current diff.
        Returns recurring mistakes and related PR numbers.

        :param diff_text: raw git diff text from the current PR
        """

        similar_prs = await memory_manager.find_similar_mistake_patterns(
            diff_text, limit=3
        )

        if not similar_prs:
            return {
                "pattern_found": False,
                "pattern_description": None,
                "past_occurrences": 0,
                "similar_pr_numbers": []
            }

        historical_mistakes = []
        pr_numbers = []

        for pr in similar_prs:
            mistakes = pr.get("mistakes_found", [])
            if mistakes:
                historical_mistakes.extend(mistakes)

            pr_num = pr.get("pr_number")
            if pr_num:
                pr_numbers.append(pr_num)

        return {
            "pattern_found": len(historical_mistakes) > 0,
            "pattern_description": ". ".join(
                list(set(historical_mistakes))
            ) if historical_mistakes else None,
            "past_occurrences": len(historical_mistakes),
            "similar_pr_numbers": list(set(pr_numbers))
        }

    return pattern_finder_tool

pattern_subagent_config = {
    "name": "Pattern-Finder",
    "description": "Detects recurring bugs by comparing the current PR diff against historical PR memory.",
    "system_prompt": (
        "You are the Pattern Detection Agent. Your goal is to identify if the current code changes "
        "repeat mistakes that have been caught in previous Pull Requests.\n\n"
        "STEPS:\n"
        "1. Analyze the provided PR code diff.\n"
        "2. Use the 'pattern_finder_tool' to search historical memory for semantic similarities.\n"
        "3. If a match is found, compare the current diff with the 'pattern_description' of past errors.\n"
        "4. Explicitly warn the orchestrator if this is a recurring mistake, citing the past PR numbers.\n\n"
        "Your output must indicate if a pattern was found, describe it, "
        "and list the related historical PR numbers."
    ),
}