"""Package root for ed-connector."""

from .adapters.driven.fleet_adapters import OAuthRefreshCredentialAdapter
from .adapters.driven.jsonschema_validator import JsonSchemaValidatorAdapter
from .adapters.driving.async_connector import AsyncEdConnector
from .adapters.driving.connector import EdConnector
from .bootstrap.container import create_async_connector, create_connector
from .core.domain.exceptions import (
    ConnectorError,
    ConnectorTimeoutError,
    ConnectorValidationError,
    UnknownProviderError,
)
from .core.domain.provider import DEFAULT_PROVIDER_POLICIES, ProviderId, ProviderPolicy

__version__ = "0.2.0"

__all__ = [
    "DEFAULT_PROVIDER_POLICIES",
    "AsyncEdConnector",
    "ConnectorError",
    "ConnectorTimeoutError",
    "ConnectorValidationError",
    "EdConnector",
    "JsonSchemaValidatorAdapter",
    "OAuthRefreshCredentialAdapter",
    "ProviderId",
    "ProviderPolicy",
    "UnknownProviderError",
    "__version__",
    "create_async_connector",
    "create_connector",
]
