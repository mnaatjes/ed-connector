"""Use-case interactors for third-party API dispatch, query, and spool drain."""

from __future__ import annotations

from typing import Any

from ..._generated.providers import PROVIDER_SPECS
from ..domain.envelope import EnvelopeBuilder
from ..domain.exceptions import ConnectorTimeoutError
from ..domain.provider import resolve_provider_policy
from ..ports.driven.connector_ports import (
    CredentialStorePort,
    RemoteTransportPort,
    SchemaValidatorPort,
    TranslatorPort,
)


class SubmitProviderEventUseCase:
    """Translates, wraps, optionally validates, and dispatches an outbound event."""

    def __init__(
        self,
        *,
        translator: TranslatorPort,
        transport: RemoteTransportPort,
        credentials: CredentialStorePort,
        validator: SchemaValidatorPort,
        envelope_builder: EnvelopeBuilder | None = None,
    ) -> None:
        self._translator = translator
        self._transport = transport
        self._credentials = credentials
        self._validator = validator
        self._envelopes = envelope_builder or EnvelopeBuilder()

    def dispatch(
        self,
        source: Any,
        provider: str,
        endpoint: str,
        *,
        buffered: bool = False,
        validate: bool = False,
    ) -> dict[str, Any]:
        """Translate `source`, assemble envelope, validate if requested, and dispatch."""
        policy = resolve_provider_policy(provider)
        creds = self._credentials.get_credentials(policy.provider.value)
        translated = self._translator.to_vendor(source, policy.provider.value, endpoint)
        envelope = self._envelopes.build_outbound(
            policy.provider,
            endpoint,
            translated,
            credentials=creds,
        )
        if validate:
            self._validator.validate_payload(policy.provider.value, endpoint, envelope)

        headers: dict[str, str] = {}
        if "bearer_token" in creds:
            headers["Authorization"] = f"Bearer {creds['bearer_token']}"

        return self._transport.post(
            policy.base_url,
            provider=policy.provider.value,
            json=envelope,
            headers=headers or None,
            timeout=policy.default_timeout,
            buffered=buffered,
        )


class GetProviderQueryUseCase:
    """Executes inbound provider queries with bounded async job polling and translation."""

    def __init__(
        self,
        *,
        translator: TranslatorPort,
        transport: RemoteTransportPort,
        credentials: CredentialStorePort,
        max_poll_attempts: int = 10,
    ) -> None:
        self._translator = translator
        self._transport = transport
        self._credentials = credentials
        self._max_poll_attempts = max_poll_attempts

    def query(
        self,
        provider: str,
        endpoint: str,
        *,
        path: str = "",
        params: dict[str, Any] | None = None,
        json: Any = None,
        poll: bool = True,
    ) -> dict[str, Any]:
        """Query a third-party endpoint, poll Spansh async jobs if present, and translate."""
        policy = resolve_provider_policy(provider)
        creds = self._credentials.get_credentials(policy.provider.value)
        headers: dict[str, str] = {}
        if "bearer_token" in creds:
            headers["Authorization"] = f"Bearer {creds['bearer_token']}"

        url = f"{policy.base_url.rstrip('/')}/{path.lstrip('/')}" if path else policy.base_url
        if json is not None:
            raw = self._transport.post(
                url,
                provider=policy.provider.value,
                json=json,
                headers=headers or None,
                params=params,
                timeout=policy.default_timeout,
            )
        else:
            raw = self._transport.get(
                url,
                provider=policy.provider.value,
                headers=headers or None,
                params=params,
                timeout=policy.default_timeout,
            )

        spec = PROVIDER_SPECS.get(policy.provider.value)
        if poll and spec is not None and spec.async_poll_path and isinstance(raw.get("job"), str):
            job_id = raw["job"]
            poll_path = spec.async_poll_path.format(job_id=job_id)
            poll_url = f"{policy.base_url.rstrip('/')}/{poll_path.lstrip('/')}"
            completed = False
            for _ in range(self._max_poll_attempts):
                raw = self._transport.get(
                    poll_url,
                    provider=policy.provider.value,
                    timeout=policy.default_timeout,
                )
                if raw.get("status") != "queued":
                    completed = True
                    break
            if not completed:
                raise ConnectorTimeoutError(
                    f"{policy.provider.value} job {job_id!r} "
                    f"exceeded {self._max_poll_attempts} poll attempts"
                )

        return self._translator.from_vendor(raw, policy.provider.value, endpoint)


class ProcessSpoolDrainUseCase:
    """Flushes offline spooled requests through the configured transport port."""

    def __init__(self, *, transport: RemoteTransportPort) -> None:
        self._transport = transport

    def drain_spool(self, batch_size: int = 50, *, provider: str | None = None) -> int:
        """Drain up to `batch_size` spooled requests."""
        return self._transport.drain_spool(batch_size=batch_size, provider=provider)
