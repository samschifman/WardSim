# SPDX-License-Identifier: Apache-2.0
"""API service configuration from environment variables (12-factor)."""

from __future__ import annotations

import os


class Settings:
    """Simple settings container — reads from environment on construction."""

    def __init__(self) -> None:
        self.nats_url: str = os.environ.get("NATS_URL", "nats://localhost:4222")
        self.fhir_base_url: str = os.environ.get(
            "FHIR_BASE_URL", "http://localhost:8080/fhir"
        )
        self.api_host: str = os.environ.get("API_HOST", "0.0.0.0")
        self.api_port: int = int(os.environ.get("API_PORT", "8000"))
        self.log_level: str = os.environ.get("LOG_LEVEL", "INFO").upper()
        self.log_format: str = os.environ.get("LOG_FORMAT", "text").lower()
        self.cors_origin: str = os.environ.get(
            "CORS_ORIGIN", "http://localhost:5173"
        )
        self.api_token: str = os.environ.get("WARDSIM_API_TOKEN", "")


settings = Settings()
