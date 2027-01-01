"""Archetype preset definitions for third-party Elite Dangerous APIs (RFC 0003)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ArchetypePreset:
    """Default transport, auth, envelope, and rate-limit settings for an API archetype."""

    archetype: str
    auth_mode: str
    envelope_kind: str
    supports_spool: bool
    async_poll_path: str | None
    requests_per_second: float
    burst_capacity: int
    max_retries: int
    default_timeout: float


ARCHETYPE_PRESETS: dict[str, ArchetypePreset] = {
    "telemetry_sink": ArchetypePreset(
        archetype="telemetry_sink",
        auth_mode="none",
        envelope_kind="eddn_v1",
        supports_spool=True,
        async_poll_path=None,
        requests_per_second=2.0,
        burst_capacity=5,
        max_retries=3,
        default_timeout=30.0,
    ),
    "rpc_gateway": ArchetypePreset(
        archetype="rpc_gateway",
        auth_mode="body_api_key",
        envelope_kind="inara_v1",
        supports_spool=False,
        async_poll_path=None,
        requests_per_second=0.5,
        burst_capacity=2,
        max_retries=3,
        default_timeout=30.0,
    ),
    "async_job_rest": ArchetypePreset(
        archetype="async_job_rest",
        auth_mode="none",
        envelope_kind="raw",
        supports_spool=False,
        async_poll_path="/results/{job_id}",
        requests_per_second=1.0,
        burst_capacity=3,
        max_retries=3,
        default_timeout=30.0,
    ),
    "query_rest": ArchetypePreset(
        archetype="query_rest",
        auth_mode="query_api_key",
        envelope_kind="raw",
        supports_spool=False,
        async_poll_path=None,
        requests_per_second=1.0,
        burst_capacity=3,
        max_retries=3,
        default_timeout=30.0,
    ),
    "oauth2_rest": ArchetypePreset(
        archetype="oauth2_rest",
        auth_mode="bearer_oauth2",
        envelope_kind="raw",
        supports_spool=False,
        async_poll_path=None,
        requests_per_second=0.5,
        burst_capacity=2,
        max_retries=3,
        default_timeout=30.0,
    ),
}
