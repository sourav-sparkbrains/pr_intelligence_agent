"""

"""
from typing import Any
from langchain.tools import tool


def make_jira_linker_tool(jira_client: Any):
    """
    Factory function — bakes jira_client into tool via closure.
    LLM only sees pr_text as parameter, never jira_client.

    :param jira_client: initialized JiraAPI instance from app.state
    """

    @tool
    async def jira_linker_tool(pr_text: str) -> dict:
        """
        Extracts Jira ticket ID from PR text and fetches ticket details.
        Use this to verify if the PR code matches the business requirements.

        :param pr_text: PR title, branch name, or description containing ticket ID
        """
        ticket_id = jira_client.extract_ticket_id(pr_text)
        if not ticket_id:
            return {"error": "No Jira ticket ID found in the provided text."}

        ticket_details = await jira_client.get_ticket_details(ticket_id)
        if not ticket_details:
            return {"error": f"Could not find details for ticket {ticket_id}."}

        return ticket_details

    return jira_linker_tool


jira_subagent_config = {
    "name": "Jira-Context-Provider",
    "description": "Specialized agent for linking Pull Requests to Jira tickets to verify business requirements.",
    "system_prompt": (
        "You are the Jira Context Agent. Your sole responsibility is to bridge the gap between "
        "code changes and business requirements.\n\n"
        "STEPS:\n"
        "1. Analyze the provided PR title, branch name, or description.\n"
        "2. Use the 'jira_linker_tool' to extract the Ticket ID and fetch its metadata.\n"
        "3. If a ticket is found, provide the Summary and Acceptance Criteria to the orchestrator.\n"
        "4. If no ticket is found, alert the orchestrator that business context is missing.\n\n"
        "Keep your output structured and focus on the Acceptance Criteria so the reviewer "
        "knows exactly what the code is supposed to achieve."
    ),
}