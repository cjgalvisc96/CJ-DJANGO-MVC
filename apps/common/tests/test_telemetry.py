"""Tests for the OpenTelemetry wiring (env-gated, console exporter in tests)."""

import pytest

import telemetry
from telemetry.config import TelemetryConfig


def test_config_defaults(monkeypatch) -> None:
    for var in ("OTEL_ENABLE", "OTEL_SERVICE_NAME", "OTEL_EXPORTER_OTLP_ENDPOINT"):
        monkeypatch.delenv(var, raising=False)
    config = TelemetryConfig.from_env()
    assert config.enabled is False
    assert config.service_name == "cj-django-api"
    assert config.exporter == "otlp"


def test_config_from_env(monkeypatch) -> None:
    monkeypatch.setenv("OTEL_ENABLE", "true")
    monkeypatch.setenv("OTEL_SERVICE_NAME", "svc")
    monkeypatch.setenv("OTEL_ENVIRONMENT", "dev")
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://collector:4318")
    monkeypatch.setenv("OTEL_EXPORTER", "console")
    config = TelemetryConfig.from_env()
    assert config.enabled is True
    assert config.service_name == "svc"
    assert config.environment == "dev"
    assert config.endpoint == "http://collector:4318"
    assert config.exporter == "console"


def test_setup_is_noop_when_disabled(monkeypatch) -> None:
    monkeypatch.delenv("OTEL_ENABLE", raising=False)
    assert telemetry.setup_telemetry() is False


def test_setup_enabled_installs_providers(monkeypatch) -> None:
    from opentelemetry import metrics, trace
    from opentelemetry.sdk.metrics import MeterProvider
    from opentelemetry.sdk.trace import TracerProvider

    calls = {"instrumented": 0}
    monkeypatch.setattr(
        telemetry, "_instrument_libraries", lambda: calls.__setitem__("instrumented", 1)
    )
    monkeypatch.setenv("OTEL_ENABLE", "1")
    monkeypatch.setenv("OTEL_EXPORTER", "console")  # no collector needed

    assert telemetry.setup_telemetry() is True
    assert calls["instrumented"] == 1
    assert isinstance(trace.get_tracer_provider(), TracerProvider)
    assert isinstance(metrics.get_meter_provider(), MeterProvider)

    # A span can actually be recorded through the installed provider.
    tracer = trace.get_tracer("test")
    with tracer.start_as_current_span("probe") as span:
        assert span.get_span_context().trace_id != 0

    # Idempotent: a second call is a cheap True (uvicorn --reload safety).
    assert telemetry.setup_telemetry() is True


@pytest.mark.django_db(transaction=True)
async def test_app_unaffected_when_disabled(monkeypatch) -> None:
    from django.test import AsyncClient

    monkeypatch.delenv("OTEL_ENABLE", raising=False)
    response = await AsyncClient().get("/health/")
    assert response.status_code == 200
