"""MIDAS Civil NX API Connection Manager.

This module handles HTTP connections to the MIDAS Civil NX RESTful API.
Supports both real MIDAS installations and mock server for development/testing.

Architecture:
    MCP Server → MidasConnection → HTTP Client → MIDAS API (real or mock)

Features:
- Connection lifecycle management (connect, disconnect, reconnect)
- API key authentication
- Request/response handling
- Error handling and retry logic
- Health monitoring
- Support for mock mode (development without MIDAS)

Usage:
    # Real MIDAS
    conn = MidasConnection(
        base_url="http://localhost:1301",
        api_key="your-api-key"
    )

    # Mock MIDAS (development)
    conn = MidasConnection(
        base_url="http://localhost:5001",
        api_key="mock-key",
        mock_mode=True
    )

    # Use connection
    with conn:
        response = conn.get("/model/info")
        print(response)
"""

from typing import Any, Dict, Optional, Union
import requests
from requests.adapters import HTTPAdapter, Retry
from loguru import logger
from dataclasses import dataclass
from enum import Enum
import time


class ConnectionStatus(Enum):
    """Connection status enumeration."""

    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"


@dataclass
class MidasConnectionConfig:
    """Configuration for MIDAS API connection."""

    base_url: str = "http://localhost:1301"
    api_key: str = ""
    timeout: int = 30
    max_retries: int = 3
    retry_backoff: float = 0.5
    verify_ssl: bool = False
    mock_mode: bool = False


class MidasConnectionError(Exception):
    """Exception raised for MIDAS connection errors."""

    pass


class MidasAPIError(Exception):
    """Exception raised for MIDAS API errors."""

    def __init__(self, message: str, status_code: Optional[int] = None, response: Optional[Dict] = None):
        super().__init__(message)
        self.status_code = status_code
        self.response = response


class MidasConnection:
    """MIDAS Civil NX API Connection Manager.

    Handles HTTP communication with MIDAS Civil NX RESTful API.

    Attributes:
        config: Connection configuration
        session: Requests session with retry logic
        status: Current connection status
        last_error: Last error message (if any)
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        config: Optional[MidasConnectionConfig] = None,
        **kwargs: Any,
    ):
        """Initialize MIDAS connection.

        Args:
            base_url: MIDAS API base URL (e.g., http://localhost:1301)
            api_key: MIDAS API key for authentication
            config: Full configuration object (overrides individual params)
            **kwargs: Additional config parameters
        """
        # Create config
        if config is None:
            config_dict = {
                "base_url": base_url or "http://localhost:1301",
                "api_key": api_key or "",
            }
            config_dict.update(kwargs)
            self.config = MidasConnectionConfig(**config_dict)
        else:
            self.config = config

        # Connection state
        self.status = ConnectionStatus.DISCONNECTED
        self.last_error: Optional[str] = None
        self.session: Optional[requests.Session] = None
        self._connected_at: Optional[float] = None

        logger.info(
            f"Initialized MIDAS connection to {self.config.base_url} "
            f"(mock_mode={self.config.mock_mode})"
        )

    def connect(self) -> bool:
        """Establish connection to MIDAS API.

        Returns:
            True if connection successful, False otherwise

        Raises:
            MidasConnectionError: If connection fails
        """
        logger.info(f"Connecting to MIDAS API at {self.config.base_url}")
        self.status = ConnectionStatus.CONNECTING

        try:
            # Create session with retry logic
            self.session = requests.Session()

            # Configure retry strategy
            retry_strategy = Retry(
                total=self.config.max_retries,
                backoff_factor=self.config.retry_backoff,
                status_forcelist=[429, 500, 502, 503, 504],
                allowed_methods=["GET", "POST", "PUT", "DELETE"],
            )

            adapter = HTTPAdapter(max_retries=retry_strategy)
            self.session.mount("http://", adapter)
            self.session.mount("https://", adapter)

            # Set default headers
            self.session.headers.update(
                {
                    "MAPI-Key": self.config.api_key,
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                }
            )

            # Verify connection with health check
            if not self._health_check():
                raise MidasConnectionError("Health check failed")

            self.status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            logger.success(f"Connected to MIDAS API successfully")

            return True

        except Exception as e:
            self.status = ConnectionStatus.ERROR
            self.last_error = str(e)
            logger.error(f"Failed to connect to MIDAS API: {e}")
            raise MidasConnectionError(f"Connection failed: {e}") from e

    def disconnect(self) -> None:
        """Disconnect from MIDAS API."""
        if self.session:
            self.session.close()
            self.session = None

        self.status = ConnectionStatus.DISCONNECTED
        self._connected_at = None
        logger.info("Disconnected from MIDAS API")

    def reconnect(self) -> bool:
        """Reconnect to MIDAS API.

        Returns:
            True if reconnection successful
        """
        logger.info("Reconnecting to MIDAS API")
        self.disconnect()
        time.sleep(self.config.retry_backoff)
        return self.connect()

    def _health_check(self) -> bool:
        """Perform health check on MIDAS API.

        Returns:
            True if API is healthy
        """
        try:
            response = self.session.get(
                f"{self.config.base_url}/health",
                timeout=self.config.timeout,
                verify=self.config.verify_ssl,
            )

            if response.status_code == 200:
                data = response.json()
                logger.debug(f"Health check response: {data}")
                return True

            logger.warning(f"Health check returned status {response.status_code}")
            return False

        except Exception as e:
            logger.warning(f"Health check failed: {e}")
            return False

    def is_connected(self) -> bool:
        """Check if connection is active.

        Returns:
            True if connected and healthy
        """
        if self.status != ConnectionStatus.CONNECTED:
            return False

        if self.session is None:
            return False

        # Optionally perform health check
        return True

    def _ensure_connected(self) -> None:
        """Ensure connection is active, reconnect if needed.

        Raises:
            MidasConnectionError: If not connected and cannot connect
        """
        if not self.is_connected():
            if not self.connect():
                raise MidasConnectionError("Not connected to MIDAS API")

    def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Make HTTP request to MIDAS API.

        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint (e.g., "/db/NODE")
            data: JSON data to send in request body
            params: URL query parameters

        Returns:
            Response data as dictionary

        Raises:
            MidasAPIError: If API returns error
            MidasConnectionError: If connection fails
        """
        self._ensure_connected()

        url = f"{self.config.base_url}{endpoint}"
        method_upper = method.upper()

        logger.debug(f"{method_upper} {url}")
        if data:
            logger.debug(f"Request data: {data}")

        try:
            response = self.session.request(
                method=method_upper,
                url=url,
                json=data,
                params=params,
                timeout=self.config.timeout,
                verify=self.config.verify_ssl,
            )

            # Log response
            logger.debug(f"Response status: {response.status_code}")

            # Handle HTTP errors
            if response.status_code >= 400:
                error_data = response.json() if response.content else {}
                error_message = error_data.get("message", f"HTTP {response.status_code}")

                logger.error(f"API error: {error_message}")
                raise MidasAPIError(
                    message=error_message,
                    status_code=response.status_code,
                    response=error_data,
                )

            # Parse JSON response
            if response.content:
                response_data = response.json()
                logger.debug(f"Response data: {response_data}")
                return response_data

            return {}

        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {e}")
            raise MidasConnectionError(f"Request failed: {e}") from e

    def get(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """GET request to MIDAS API.

        Args:
            endpoint: API endpoint
            params: Query parameters

        Returns:
            Response data
        """
        return self._make_request("GET", endpoint, params=params)

    def post(
        self,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """POST request to MIDAS API.

        Args:
            endpoint: API endpoint
            data: Request body data

        Returns:
            Response data
        """
        return self._make_request("POST", endpoint, data=data)

    def put(
        self,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """PUT request to MIDAS API.

        Args:
            endpoint: API endpoint
            data: Request body data

        Returns:
            Response data
        """
        return self._make_request("PUT", endpoint, data=data)

    def delete(
        self,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """DELETE request to MIDAS API.

        Args:
            endpoint: API endpoint
            data: Request body data (for record IDs)

        Returns:
            Response data
        """
        return self._make_request("DELETE", endpoint, data=data)

    def get_model_info(self) -> Dict[str, Any]:
        """Get model information.

        Returns:
            Model info dictionary
        """
        response = self.get("/model/info")
        return response.get("data", {})

    def get_connection_info(self) -> Dict[str, Any]:
        """Get connection information.

        Returns:
            Connection info dictionary
        """
        uptime = None
        if self._connected_at:
            uptime = time.time() - self._connected_at

        return {
            "status": self.status.value,
            "base_url": self.config.base_url,
            "mock_mode": self.config.mock_mode,
            "connected": self.is_connected(),
            "uptime_seconds": uptime,
            "last_error": self.last_error,
        }

    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()
        return False

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"MidasConnection(url={self.config.base_url}, "
            f"status={self.status.value}, "
            f"mock={self.config.mock_mode})"
        )
