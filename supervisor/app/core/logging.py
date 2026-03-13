import logging
import sys

from pythonjsonlogger import jsonlogger

SENSITIVE_KEYS = {"token", "secret", "password", "api_key", "authorization"}


class UtcJsonFormatter(jsonlogger.JsonFormatter):
    def process_log_record(self, log_record):  # type: ignore[override]
        for key in list(log_record.keys()):
            lowered = key.lower()
            if any(s in lowered for s in SENSITIVE_KEYS):
                log_record[key] = "[REDACTED]"
        return log_record


def configure_logging(log_level: str) -> None:
    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.setLevel(log_level.upper())

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setLevel(log_level.upper())
    stream_handler.setFormatter(UtcJsonFormatter("%(asctime)s %(levelname)s %(name)s %(message)s"))

    root_logger.addHandler(stream_handler)
