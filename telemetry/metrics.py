"""Metrics: MeterProvider + periodic OTLP (or console) exporter.

The Django/ASGI instrumentation records request metrics (duration, active
requests) automatically; app code can record custom metrics via ``get_meter``.
"""

from typing import Any

from telemetry.config import TelemetryConfig


def setup_metrics(config: TelemetryConfig, resource: Any) -> None:
    from opentelemetry import metrics
    from opentelemetry.sdk.metrics import MeterProvider
    from opentelemetry.sdk.metrics.export import (
        ConsoleMetricExporter,
        MetricExporter,
        PeriodicExportingMetricReader,
    )

    exporter: MetricExporter
    if config.exporter == "console":
        exporter = ConsoleMetricExporter()
    else:
        from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter

        exporter = OTLPMetricExporter(endpoint=f"{config.endpoint}/v1/metrics")

    reader = PeriodicExportingMetricReader(exporter, export_interval_millis=15_000)
    metrics.set_meter_provider(MeterProvider(resource=resource, metric_readers=[reader]))


def get_meter(name: str) -> Any:
    """Meter for custom app metrics (counters, histograms, gauges)."""
    from opentelemetry import metrics

    return metrics.get_meter(name)
