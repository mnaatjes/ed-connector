"""Draft-07 JSON Schema contract validator adapter (optional `validation` extra)."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ...core.domain.exceptions import ConnectorValidationError


class JsonSchemaValidatorAdapter:
    """Validates assembled wire envelopes against Draft-07 JSON Schemas."""

    def __init__(
        self,
        *,
        schemas: Mapping[tuple[str, str], dict[str, Any]] | None = None,
        schema_dir: Path | None = None,
    ) -> None:
        self._schemas: dict[tuple[str, str], dict[str, Any]] = dict(schemas) if schemas else {}
        self._schema_dir = schema_dir

    def _resolve_schema(self, provider: str, endpoint: str) -> dict[str, Any] | None:
        key = (provider, endpoint)
        if key in self._schemas:
            return self._schemas[key]
        if self._schema_dir is not None:
            candidate = self._schema_dir / provider / f"{endpoint}.json"
            if candidate.exists():
                doc = json.loads(candidate.read_text(encoding="utf-8"))
                if isinstance(doc, dict):
                    self._schemas[key] = doc
                    return doc
        return None

    def validate_payload(
        self,
        provider: str,
        endpoint: str,
        payload: dict[str, Any],
    ) -> None:
        """Validate `payload` against its registered Draft-07 JSON Schema."""
        schema = self._resolve_schema(provider, endpoint)
        if schema is None:
            return
        try:
            from jsonschema import Draft7Validator, ValidationError  # type: ignore[import-untyped]
        except ImportError as exc:
            raise ConnectorValidationError(
                "jsonschema is not installed; install `ed-connector[validation]`"
            ) from exc

        validator = Draft7Validator(schema)
        try:
            validator.validate(payload)
        except ValidationError as exc:
            path = ".".join(str(p) for p in exc.absolute_path) or "<root>"
            raise ConnectorValidationError(
                f"[{provider}.{endpoint}] Schema validation failed at {path}: {exc.message}"
            ) from exc
