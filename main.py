"""

"""
from contextlib import asynccontextmanager
from langchain_groq import ChatGroq
from fastapi import FastAPI

from utils.config import settings
from utils.logger import get_logger
from routers.webhook_router import github_router
from integrations.github_client import GitHubClient
from integrations.jira_client import JiraAPI
from memory.mongo_store import MongoStore
from memory.qdrant_store import QDrantStore
from memory.memory_manager import MemoryManager
from utils.embedding import Embedding
from providers.qwen_provider import QwenProvider
from providers.qwen_chat_model import QwenChatModel
from subagents.subagents_setup import setup_subagents

logger = get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    All initialization in correct dependency order.
    Subagent wiring delegated to setup/subagents.py — main stays clean.

    Dependency order:
    1. GitHub, Jira          — no deps
    2. MongoDB               — no deps
    3. Embedder              — no deps, must come before Qdrant
    4. Qdrant(embedder)      — depends on embedder
    5. MemoryManager         — depends on mongo + qdrant
    6. Qwen LLM              — no deps, async init via classmethod
    7. Subagents             — depends on all above

    :param app: FastAPI instance
    """
    logger.info(f"{settings.app_name} starting...")

    #GitHub client
    app.state.gh_client = GitHubClient()

    #Jira client
    app.state.jira_client = JiraAPI()

    #MongoDB
    mongo = MongoStore()
    await mongo.ensure_indexes()
    app.state.mongo_store = mongo

    #Embedder
    embedder = Embedding()
    app.state.embedder = embedder

    #Qdrant
    qdrant = QDrantStore(embedder)
    await qdrant.create_collection_if_not_exists(
        settings.QDRANT_COLLECTION_NAME,
        vector_size=embedder.vector_size
    )
    app.state.qdrant_store = qdrant

    #MemoryManager
    memory_manager = MemoryManager(mongo, qdrant)
    app.state.memory_manager = memory_manager

    #Qwen LLM
    # llm_raw = await QwenProvider.create()
    # app.state.llm = QwenChatModel(llm_raw)
    app.state.llm = ChatGroq(
        model="openai/gpt-oss-120b",
        api_key=settings.GROQ_API_KEY,
    )

    #Subagents
    app.state.subagents = setup_subagents(app.state)

    logger.info(f"{settings.app_name} started successfully")

    yield

    #Shutdown
    logger.info(f"{settings.app_name} shutting down...")
    await app.state.gh_client.close()
    await app.state.jira_client.close()
    app.state.mongo_store.close()
    await app.state.qdrant_store.close()


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.include_router(github_router)