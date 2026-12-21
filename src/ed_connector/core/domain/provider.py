"""Provider registry, policies, and rate-limit defaults for third-party APIs."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .exceptions import DomainValidationError, UnknownProviderError


class ProviderId(StrEnum):
    """Canonical identifiers for supported third-party Elite Dangerous providers."""

    EDDN = "eddn"
    INARA = "inara"
    SPANSH = "spansh"
    EDSM = "edsm"
    CAPI = "capi"


@dataclass(frozen=True)
class ProviderPolicy:
    """Immutable transport, auth, and rate-limit policy for a third-party provider."""

    provider: ProviderId
    base_url: str
    requests_per_second: float
    burst_capacity: int
    max_retries: int = 3
    default_timeout: float = 30.0
    requires_auth: bool = False

    def __post_init__(self) -> None:
        if not self.base_url.startswith(("http://", "https://")):
            raise DomainValidationError(f"Invalid base_url for {self.provider}: {self.base_url!r}")
        if self.requests_per_second <= 0:
            raise DomainValidationError("requests_per_second must be > 0")
        if self.burst_capacity < 1:
            raise DomainValidationError("burst_capacity must be >= 1")
        if self.max_retries < 0:
            raise DomainValidationError("max_retries must be >= 0")


DEFAULT_PROVIDER_POLICIES: dict[ProviderId, ProviderPolicy] = {
    ProviderId.EDDN: ProviderPolicy(
        provider=ProviderId.EDDN,
        base_url="https://eddn.edcd.io:4430/upload/",
        requests_per_second=2.0,
        burst_capacity=5,
        max_retries=3,
    ),
    ProviderId.INARA: ProviderPolicy(
        provider=ProviderId.INARA,
        base_url="https://inara.cz/inapi/v1/",
        requests_per_second=0.5,
        burst_capacity=2,
        max_retries=3,
        requires_auth=True,
    ),
    ProviderId.SPANSH: ProviderPolicy(
        provider=ProviderId.SPANSH,
        base_url="https://spansh.co.uk/api",
        requests_per_second=1.0,
        burst_capacity=3,
        max_retries=3,
    ),
    ProviderId.EDSM: ProviderPolicy(
        provider=ProviderId.EDSM,
        base_url="https://www.edsm.net",
        requests_per_second=1.0,
        burst_capacity=3,
        max_retries=3,
        requires_auth=True,
    ),
    ProviderId.CAPI: ProviderPolicy(
        provider=ProviderId.CAPI,
        base_url="https://companion.orerve.net",
        requests_per_second=0.5,
        burst_capacity=2,
        max_retries=3,
        requires_auth=True,
    ),
}


def resolve_provider_policy(provider: str) -> ProviderPolicy:
    """Resolve a provider string to its canonical `ProviderPolicy`."""
    try:
        pid = ProviderId(provider.strip().lower())
    except ValueError as exc:
        raise UnknownProviderError(f"Unknown provider: {provider!r}") from exc
    return DEFAULT_PROVIDER_POLICIES[pid]
