"""Logs: LoggerProvider + OTLP (or console) exporter, bridged into stdlib logging.

A ``LoggingHandler`` is attached to the root logger, so every record the app
emits (including the structured request log) also ships via OTLP — correlated
with traces through the otelTraceID/otelSpanID attributes injected by the
logging instrumentation.
"""

import logging
from typing import Any

from telemetry.config import TelemetryConfig


def setup_logs(config: TelemetryConfig, resource: Any) -> None:
    from opentelemetry._logs import set_logger_provider
    from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
    from opentelemetry.sdk._logs.export import (
        BatchLogRecordProcessor,
        ConsoleLogExporter,
    )

    # The SDK's log-exporter classes don't share a public typed base.
    exporter: Any
    if config.exporter == "console":
        exporter = ConsoleLogExporter()
    else:
        from opentelemetry.exporter.otlp.proto.http._log_exporter import OTLPLogExporter

        exporter = OTLPLogExporter(endpoint=f"{config.endpoint}/v1/logs")

    provider = LoggerProvider(resource=resource)
    provider.add_log_record_processor(BatchLogRecordProcessor(exporter))
    set_logger_provider(provider)

    handler = LoggingHandler(level=logging.INFO, logger_provider=provider)
    logging.getLogger().addHandler(handler)
