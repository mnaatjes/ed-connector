"""Package root for ed-connector."""

from .adapters.driving.connector import EdConnector
from .bootstrap.container import create_connector
from .core.domain.exceptions import (
    ConnectorError,
    ConnectorTimeoutError,
    ConnectorValidationError,
    UnknownProviderError,
)
from .core.domain.provider import DEFAULT_PROVIDER_POLICIES, ProviderId, ProviderPolicy

__version__ = "0.1.0"

__all__ = [
    "DEFAULT_PROVIDER_POLICIES",
    "ConnectorError",
    "ConnectorTimeoutError",
    "ConnectorValidationError",
    "EdConnector",
    "ProviderId",
    "ProviderPolicy",
    "UnknownProviderError",
    "__version__",
    "create_connector",
]
