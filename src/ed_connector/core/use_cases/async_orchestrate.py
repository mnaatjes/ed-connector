"""Asynchronous use-case interactors for third-party API orchestration."""

from __future__ import annotations

from typing import Any

from ..domain.envelope import EnvelopeBuilder
from ..domain.exceptions import ConnectorTimeoutError
from ..domain.provider import ProviderId, resolve_provider_policy
from ..ports.driven.connector_ports import (
    AsyncRemoteTransportPort,
    CredentialStorePort,
    SchemaValidatorPort,
    TranslatorPort,
)


class SubmitAsyncProviderEventUseCase:
    """Asynchronously translates, wraps, validates, and dispatches an outbound event."""

    def __init__(
        self,
        *,
        translator: TranslatorPort,
        transport: AsyncRemoteTransportPort,
        credentials: CredentialStorePort,
        validator: SchemaValidatorPort,
        envelope_builder: EnvelopeBuilder | None = None,
    ) -> None:
        self._translator = translator
        self._transport = transport
        self._credentials = credentials
        self._validator = validator
        self._envelopes = envelope_builder or EnvelopeBuilder()

    async def dispatch_async(
        self,
        source: Any,
        provider: str,
        endpoint: str,
        *,
        buffered: bool = False,
        validate: bool = False,
    ) -> dict[str, Any]:
        """Translate `source`, assemble envelope, validate if requested, and dispatch async."""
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

        return await self._transport.post_async(
            policy.base_url,
            provider=policy.provider.value,
            json=envelope,
            headers=headers or None,
            timeout=policy.default_timeout,
            buffered=buffered,
        )


class GetAsyncProviderQueryUseCase:
    """Asynchronously executes inbound provider queries with bounded Spansh polling."""

    def __init__(
        self,
        *,
        translator: TranslatorPort,
        transport: AsyncRemoteTransportPort,
        credentials: CredentialStorePort,
        max_poll_attempts: int = 10,
    ) -> None:
        self._translator = translator
        self._transport = transport
        self._credentials = credentials
        self._max_poll_attempts = max_poll_attempts

    async def query_async(
        self,
        provider: str,
        endpoint: str,
        *,
        path: str = "",
        params: dict[str, Any] | None = None,
        json: Any = None,
        poll: bool = True,
    ) -> dict[str, Any]:
        """Query a third-party endpoint asynchronously, poll Spansh jobs, and translate."""
        policy = resolve_provider_policy(provider)
        creds = self._credentials.get_credentials(policy.provider.value)
        headers: dict[str, str] = {}
        if "bearer_token" in creds:
            headers["Authorization"] = f"Bearer {creds['bearer_token']}"

        url = f"{policy.base_url.rstrip('/')}/{path.lstrip('/')}" if path else policy.base_url
        if json is not None:
            raw = await self._transport.post_async(
                url,
                provider=policy.provider.value,
                json=json,
                headers=headers or None,
                params=params,
                timeout=policy.default_timeout,
            )
        else:
            raw = await self._transport.get_async(
                url,
                provider=policy.provider.value,
                headers=headers or None,
                params=params,
                timeout=policy.default_timeout,
            )

        if poll and policy.provider is ProviderId.SPANSH and isinstance(raw.get("job"), str):
            job_id = raw["job"]
            poll_url = f"{policy.base_url.rstrip('/')}/results/{job_id}"
            completed = False
            for _ in range(self._max_poll_attempts):
                raw = await self._transport.get_async(
                    poll_url,
                    provider=policy.provider.value,
                    timeout=policy.default_timeout,
                )
                if raw.get("status") != "queued":
                    completed = True
                    break
            if not completed:
                raise ConnectorTimeoutError(
                    f"Spansh job {job_id!r} exceeded {self._max_poll_attempts} poll attempts"
                )

        return self._translator.from_vendor(raw, policy.provider.value, endpoint)


class ProcessAsyncSpoolDrainUseCase:
    """Asynchronously flushes offline spooled requests."""

    def __init__(self, *, transport: AsyncRemoteTransportPort) -> None:
        self._transport = transport

    async def drain_spool_async(
        self,
        batch_size: int = 50,
        *,
        provider: str | None = None,
    ) -> int:
        """Drain up to `batch_size` spooled requests asynchronously."""
        return await self._transport.drain_spool_async(
            batch_size=batch_size,
            provider=provider,
        )
