"""
Single place for ALL subagent wiring.
main.py calls setup_subagents() once — stays clean.
Rule: only inject what each subagent ACTUALLY needs, not whole app_state.
"""
from subagents.pattern_finder import make_pattern_finder_tool, pattern_subagent_config
from subagents.jira_linker import make_jira_linker_tool, jira_subagent_config
from subagents.impact_tracer import make_impact_tracer_tool, impact_subagent_config
from subagents.description_writer import make_description_writer_tool, description_subagent_config

from utils.logger import get_logger

logger = get_logger()

def setup_subagents(app_state) -> dict:
    """
    Wires all subagents with their dependencies from app.state.
    Returns dict of fully assembled subagents ready for orchestrator.

    :param app_state: FastAPI app.state with all initialized clients
    """
    pattern_tool = make_pattern_finder_tool(app_state.memory_manager)

    jira_tool = make_jira_linker_tool(app_state.jira_client)

    impact_tool = make_impact_tracer_tool(app_state.gh_client)

    desc_tool = make_description_writer_tool(app_state.llm)

    logger.info("All subagents wired successfully")

    return {
        "pattern":     {**pattern_subagent_config,     "tools": [pattern_tool]},
        "jira":        {**jira_subagent_config,         "tools": [jira_tool]},
        "impact":      {**impact_subagent_config,       "tools": [impact_tool]},
        "description": {**description_subagent_config,  "tools": [desc_tool]},
    }