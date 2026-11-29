import logging
import sys
from typing import Final

import structlog
from structlog.contextvars import merge_contextvars
from structlog.processors import JSONRenderer, TimeStamper
from structlog.stdlib import ProcessorFormatter

_HANDLER_MARKER: Final[str] = "_todo_api_handler"


def configure_logging(*, log_level: str, app_env: str) -> None:
    """Configure one Structlog pipeline for application and standard logs."""
    shared_processors: list[structlog.types.Processor] = [
        merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]
    renderer: structlog.types.Processor = (
        JSONRenderer() if app_env == "production" else structlog.dev.ConsoleRenderer()
    )
    formatter = ProcessorFormatter(
        processor=renderer,
        foreign_pre_chain=shared_processors,
    )

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    application_handler = next(
        (handler for handler in root_logger.handlers if getattr(handler, _HANDLER_MARKER, False)),
        None,
    )
    if application_handler is None:
        application_handler = logging.StreamHandler(sys.stderr)
        setattr(application_handler, _HANDLER_MARKER, True)
        root_logger.addHandler(application_handler)
    application_handler.setLevel(log_level)
    application_handler.setFormatter(formatter)
    logging.getLogger("uvicorn.access").disabled = True

    structlog.configure(
        processors=[*shared_processors, ProcessorFormatter.wrap_for_formatter],
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=False,
    )
