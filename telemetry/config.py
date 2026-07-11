"""Env-driven telemetry configuration (independent of Django settings)."""

import os
from dataclasses import dataclass
from typing import Any

_TRUTHY = {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class TelemetryConfig:
    enabled: bool
    service_name: str
    environment: str
    endpoint: str
    exporter: str  # "otlp" | "console"

    @classmethod
    def from_env(cls) -> "TelemetryConfig":
        return cls(
            enabled=os.environ.get("OTEL_ENABLE", "").strip().lower() in _TRUTHY,
            service_name=os.environ.get("OTEL_SERVICE_NAME", "cj-django-api"),
            environment=os.environ.get("OTEL_ENVIRONMENT", "local"),
            # grafana/otel-lgtm's OTLP-HTTP receiver (host-published port).
            endpoint=os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4319"),
            exporter=os.environ.get("OTEL_EXPORTER", "otlp").strip().lower(),
        )

    def resource(self) -> Any:
        from opentelemetry.sdk.resources import Resource

        return Resource.create(
            {
                "service.name": self.service_name,
                "deployment.environment": self.environment,
            }
        )
