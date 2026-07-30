import logging
import os
import sys

from pythonjsonlogger import jsonlogger

_SERVICE = os.environ.get("LOGGING_SERVICE", "email-template-engine")
_ENV = os.environ.get("ENV", "development")


class LogstashFormatter(jsonlogger.JsonFormatter):
    def add_fields(self, log_record, record, message_dict):
        super().add_fields(log_record, record, message_dict)
        log_record["@version"] = "1"
        log_record["type"] = _SERVICE
        log_record["@timestamp"] = log_record.pop("asctime", "")
        log_record["logger_name"] = log_record.pop("name", record.name)
        log_record["level"] = log_record.pop("levelname", record.levelname)
        log_record["service"] = _SERVICE
        log_record["environment"] = _ENV


def setup_logging(stream=None) -> None:
    if stream is None:
        stream = sys.stdout
    root = logging.getLogger()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(
        LogstashFormatter(
            fmt="%(asctime)s %(name)s %(levelname)s %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S%z",
            rename_fields={"asctime": "@timestamp", "name": "logger_name", "levelname": "level"},
        )
    )
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(logging.INFO)

    logging.getLogger("uvicorn").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.error").setLevel(logging.ERROR)
    logging.getLogger("prometheus_client").setLevel(logging.WARNING)

    root.info("Logging configured", extra={"format": "json"})
