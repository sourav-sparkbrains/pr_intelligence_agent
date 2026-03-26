"""

"""
from datetime import datetime, timezone
from deepagents import create_deep_agent
from langchain_core.messages import AIMessage

from utils.logger import get_logger

logger = get_logger()

def create_pr_intelligence_agent(app_state):
    """
    Creates a fresh DeepAgents agent per PR request.
    Fresh per request = isolated state, safe for concurrent users.
    Agent creation is lightweight — model already loaded in app.state.llm

    :param app_state: FastAPI app.state with all initialized clients
    """
    subagents = list(app_state.subagents.values())

    agent = create_deep_agent(
        model=app_state.llm,
        subagents=subagents,
        system_prompt="""
        You are a PR Intelligence Agent. You must complete the review in strict chronological order using ONLY your provided tools. 
        
        DO NOT hallucinate or call tools that are not explicitly listed in your toolset.

        PHASE 1: Execution (Run these ONE BY ONE to avoid rate limits):
        1. Call 'Jira-Context-Provider' to get ticket details.
        2. Call 'Impact-Tracer' to identify affected files and blast radius.
        3. Call 'Pattern-Finder' to check historical memory for recurring mistakes.

        PHASE 2: Synthesis:
        4. Once you have the results from Jira and Impact Tracer, call 'Description-Writer' to generate the professional PR summary.

        PHASE 3: Final Report:
        Combine all findings into a structured Markdown report including:
        - Jira Verification: (Does the PR match the ticket?)
        - Impact Analysis: (Which files are high-risk?)
        - Pattern Warnings: (Are there repeated historical mistakes?)
        - AI-Generated Description: (The output from the Writer tool)
        - Final Risk Level: (LOW, MEDIUM, or HIGH)

        Be concise and professional. If a tool fails, report the error and move to the next step.
        """
    )
    return agent


async def run_pr_intelligence(data: dict, app_state) -> None:
    """
    Main orchestrator function — triggered by GitHub webhook.
    Runs as a FastAPI background task so webhook returns instantly.

    :param data: raw GitHub webhook payload
    :param app_state: FastAPI app.state with all initialized clients
    """
    try:
        pr_number = data.get("number")
        repo      = data["repository"]["full_name"]
        pr_title  = data["pull_request"]["title"]
        pr_body   = data["pull_request"].get("body", "")

        logger.info(f"Starting PR intelligence for PR #{pr_number} in {repo}")

        agent = create_pr_intelligence_agent(app_state)

        task = f"""
        Review this Pull Request completely:

        Repository: {repo}
        PR Number: {pr_number}
        PR Title: {pr_title}
        PR Description: {pr_body or "No description provided"}

        Run all subagents in the correct order and produce a complete PR review report.
        """

        result = await agent.ainvoke({
            "messages": [{"role": "user", "content": task}]
        })

        messages = result.get("messages", [])
        ai_messages = [m for m in messages if isinstance(m, AIMessage)]
        final_report = ai_messages[-1].content if ai_messages else "Review completed."

        await app_state.gh_client.post_pr_comment(
            repo=repo,
            pr_number=pr_number,
            body=final_report
        )

        await app_state.memory_manager.save_pr_reviews({
            "pr_number": pr_number,
            "repo": repo,
            "text": [final_report],
            "mistakes_found": [],
            "risk_level": "medium",
            "timestamp": datetime.now(timezone.utc)
        })

        logger.info(f"PR intelligence completed for PR #{pr_number}")

    except KeyError as e:
        logger.error(f"Missing field in PR webhook payload: {e}")

    except Exception as e:
        logger.error(f"PR intelligence failed for PR #{data.get('number')}: {e}")