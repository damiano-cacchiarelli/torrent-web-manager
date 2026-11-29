import logging
import os
import time


class _AccessLogFilter(logging.Filter):
    def filter(self, record):
        # Uvicorn includes the raw query string in the request target.
        if isinstance(record.args, tuple) and len(record.args) == 5:
            address, method, target, version, status = record.args
            record.args = (address, method, target.partition("?")[0], version, status)
        return True


_access_filter = _AccessLogFilter()
_formatter = logging.Formatter(
    "%(asctime)s %(levelname)s %(name)s %(message)s", datefmt="%Y-%m-%dT%H:%M:%SZ",
)
_formatter.converter = time.gmtime
_console = logging.StreamHandler()
_console.setFormatter(_formatter)
_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}


def configure_console_logging():
    logger = logging.getLogger("src")
    level = os.getenv("TWM_LOG_LEVEL", "INFO").strip().upper()
    logger.setLevel(level if level in _levels else "INFO")
    logger.addHandler(_console)
    logger.propagate = False
    logging.getLogger("uvicorn.access").addFilter(_access_filter)
    if level not in _levels:
        logger.warning("Invalid TWM_LOG_LEVEL. Using INFO.")
