"""Provider registry, policies, and rate-limit defaults for third-party APIs."""

from __future__ import annotations

from dataclasses import dataclass

from ..._generated.providers import PROVIDER_SPECS, AuthMode, ProviderId
from .exceptions import DomainValidationError, UnknownProviderError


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
    ProviderId(pid): ProviderPolicy(
        provider=ProviderId(pid),
        base_url=spec.base_url,
        requests_per_second=spec.requests_per_second,
        burst_capacity=spec.burst_capacity,
        max_retries=spec.max_retries,
        default_timeout=spec.default_timeout,
        requires_auth=spec.auth_mode is not AuthMode.NONE,
    )
    for pid, spec in PROVIDER_SPECS.items()
}


def resolve_provider_policy(provider: str) -> ProviderPolicy:
    """Resolve a provider string to its canonical `ProviderPolicy`."""
    try:
        pid = ProviderId(provider.strip().lower())
    except ValueError as exc:
        raise UnknownProviderError(f"Unknown provider: {provider!r}") from exc
    return DEFAULT_PROVIDER_POLICIES[pid]
