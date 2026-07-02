import logging
import os
import sys

from pythonjsonlogger import jsonlogger

_LOG_FORMAT = "%(asctime)s %(name)s %(levelname)s %(message)s"
_SERVICE = os.environ.get("LOGGING_SERVICE", "email-template-engine")
_ENV = os.environ.get("ENV", "development")


class LogstashFormatter(jsonlogger.JsonFormatter):
    def add_fields(self, log_record, record, message_dict):
        super().add_fields(log_record, record, message_dict)
        log_record["service"] = _SERVICE
        log_record["environment"] = _ENV
        log_record["logger"] = record.name


def setup_logging() -> None:
    root = logging.getLogger()
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        LogstashFormatter(fmt=_LOG_FORMAT, datefmt="%Y-%m-%dT%H:%M:%S%z")
    )
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(logging.INFO)

    logging.getLogger("uvicorn").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.error").setLevel(logging.ERROR)
    logging.getLogger("prometheus_client").setLevel(logging.WARNING)

    root.info("Logging configured", extra={"format": "json"})
