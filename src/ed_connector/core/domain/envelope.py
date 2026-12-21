"""Pure wire-envelope assembly for third-party Elite Dangerous APIs."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from .exceptions import DomainValidationError
from .provider import ProviderId

EDDN_JOURNAL_SCHEMA_REF = "https://eddn.edcd.io/schemas/journal/1"


@dataclass(frozen=True)
class EnvelopeBuilder:
    """Builds provider-specific wire envelopes from translated payloads."""

    software_name: str = "ed-connector"
    software_version: str = "0.1.0"

    def __post_init__(self) -> None:
        if not self.software_name:
            raise DomainValidationError("software_name must be non-empty")
        if not self.software_version:
            raise DomainValidationError("software_version must be non-empty")

    def build_outbound(
        self,
        provider: ProviderId,
        endpoint: str,
        payload: Mapping[str, Any],
        *,
        credentials: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        """Wrap a translated payload in the provider's wire envelope."""
        creds = credentials or {}
        if provider is ProviderId.EDDN and endpoint == "journal":
            return {
                "$schemaRef": EDDN_JOURNAL_SCHEMA_REF,
                "header": {
                    "uploaderID": creds.get("uploader_id", "anonymous"),
                    "softwareName": self.software_name,
                    "softwareVersion": self.software_version,
                },
                "message": dict(payload),
            }
        if provider is ProviderId.INARA and endpoint == "inapi_v1":
            header: dict[str, Any] = {
                "appName": self.software_name,
                "appVersion": self.software_version,
                "isBeingDeveloped": False,
                "APIkey": creds.get("api_key", ""),
            }
            if "commander_name" in creds:
                header["commanderName"] = creds["commander_name"]
            return {
                "header": header,
                "events": [dict(payload)],
            }
        return dict(payload)
