"""

"""
from fastapi import Request, Header, HTTPException, BackgroundTasks, APIRouter

from utils.config import settings
from utils.logger import get_logger
from core.orchestrator import run_pr_intelligence

logger = get_logger()
github_router = APIRouter()


@github_router.post("/webhook/github", tags=["Webhook"])
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_hub_signature_256: str = Header(None)
):
    """
    Receives GitHub webhook events.
    Returns instantly — PR intelligence runs as background task.

    :param request: FastAPI request
    :param background_tasks: FastAPI background tasks
    :param x_hub_signature_256: GitHub signature header
    """
    gh_client = request.app.state.gh_client
    payload_body = await request.body()

    if not gh_client.verify_signature(
        payload=payload_body,
        signature=x_hub_signature_256,
        secret=settings.GITHUB_WEBHOOK_SECRET
    ):
        raise HTTPException(status_code=401, detail="Invalid GitHub Signature")

    event_type = request.headers.get("X-GitHub-Event", "ping")
    data = await request.json()

    if event_type == "pull_request":
        action = data.get("action")

        if action in ("opened", "synchronize"):
            logger.info(f"PR #{data.get('number')} {action} — triggering intelligence")
            background_tasks.add_task(
                run_pr_intelligence,
                data,
                request.app.state
            )

    return {"status": "accepted", "event": event_type}