import os
import inspect
import logging

from utils.config import settings

def _configure_logging() -> None:
    """

    :return:
    """
    logging.basicConfig(
        level=logging.INFO if settings.app_env == "development" else logging.WARNING,
        format=f"%(asctime)s - {settings.app_name} - %(name)s - %(levelname)s - %(message)s",
    )

def get_logger() -> logging.Logger:
    """

    :return:
    """
    frame = inspect.stack()[1]
    file_path = str(os.path.splitext(os.path.relpath(frame[1]))[0])
    name = file_path.replace(os.sep,'.')
    logger = logging.getLogger(name)

    return logger

_configure_logging()