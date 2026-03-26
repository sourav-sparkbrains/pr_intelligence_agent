import json
from langchain.tools import tool
from typing import Any

from utils.logger import get_logger

logger = get_logger()

def make_description_writer_tool(llm: Any):
    """

    :param llm:
    :return:
    """

    @tool
    async def description_writer_tool(
        diff_text: str,
        jira_summary: str,
        jira_acceptance_criteria: str,
        risk_level: str,
        affected_files: str
    ) -> dict:
        """

        :param diff_text:
        :param jira_summary:
        :param jira_acceptance_criteria:
        :param risk_level:
        :param affected_files:
        :return:
        """
        prompt = f"""
        You are a Senior Technical Writer. Generate a structured PR description based on:
        
        Jira Summary: {jira_summary}
        Acceptance Criteria: {jira_acceptance_criteria}
        Risk Level: {risk_level}
        Affected Files: {affected_files}
        
        Code Diff:
        # Truncated to stay within context limits
        {diff_text[:2000]} 
        
        Return ONLY a JSON object with these keys:
        - summary: High-level overview of the change.
        - what_changed: Bullet points of technical changes.
        - how_to_test: Steps for the QA/Reviewer to verify the fix.
        - risk_tag: A short string like [LOW], [MEDIUM], or [HIGH].
        """

        try:
            response = await llm.generate(prompt)

            cleaned_response = response.strip().replace("```json", "").replace("```", "")
            start = cleaned_response.find("{")
            end = cleaned_response.rfind("}") + 1
            cleaned_response = cleaned_response[start:end]
            return json.loads(cleaned_response)

        except Exception as e:
            logger.error(f"Error in description_writer_tool: {e}")
            return {
                "summary": jira_summary,
                "what_changed": "Analysis failed, check manual diff.",
                "how_to_test": "Verify against Jira criteria.",
                "risk_tag": f"[{risk_level.upper()}]"
            }

    return description_writer_tool

description_subagent_config = {
    "name": "Description-Writer",
    "description": "Specialized agent for generating professional, context-aware PR descriptions.",
    "system_prompt": (
        "You are the Documentation Agent. Your goal is to synthesize technical diffs and "
        "business requirements into a clear Pull Request description.\n\n"
        "STEPS:\n"
        "1. Analyze the Jira context and the code diff provided.\n"
        "2. Use the 'description_writer_tool' to generate a structured summary.\n"
        "3. Ensure the 'how_to_test' section is actionable and maps to the Jira criteria.\n"
        "4. Your output must be a clean, professional summary that helps reviewers "
        "understand the impact immediately."
    )
}
