"""Unit tests for MIDAS API connection manager.

These tests use the mock MIDAS server and do not require actual MIDAS installation.

Usage:
    pytest tests/unit/test_connection.py -v
"""

import pytest
from src.midas_mcp.midas.connection import (
    MidasConnection,
    MidasConnectionConfig,
    MidasConnectionError,
    MidasAPIError,
    ConnectionStatus,
)


@pytest.fixture
def mock_midas_url():
    """Mock MIDAS API URL."""
    return "http://localhost:5001"


@pytest.fixture
def connection_config(mock_midas_url):
    """Create connection configuration for mock server."""
    return MidasConnectionConfig(
        base_url=mock_midas_url,
        api_key="test-key",
        timeout=5,
        max_retries=2,
        mock_mode=True,
    )


@pytest.fixture
def connection(connection_config):
    """Create connection instance."""
    return MidasConnection(config=connection_config)


class TestConnectionInitialization:
    """Test connection initialization."""

    def test_create_with_config(self, connection_config):
        """Create connection with config object."""
        conn = MidasConnection(config=connection_config)

        assert conn.config.base_url == connection_config.base_url
        assert conn.config.api_key == connection_config.api_key
        assert conn.status == ConnectionStatus.DISCONNECTED

    def test_create_with_params(self, mock_midas_url):
        """Create connection with individual parameters."""
        conn = MidasConnection(base_url=mock_midas_url, api_key="test-key")

        assert conn.config.base_url == mock_midas_url
        assert conn.config.api_key == "test-key"

    def test_create_with_kwargs(self, mock_midas_url):
        """Create connection with keyword arguments."""
        conn = MidasConnection(
            base_url=mock_midas_url,
            api_key="test",
            timeout=15,
            mock_mode=True,
        )

        assert conn.config.timeout == 15
        assert conn.config.mock_mode is True

    def test_initial_status(self, connection):
        """Connection should start disconnected."""
        assert connection.status == ConnectionStatus.DISCONNECTED
        assert connection.is_connected() is False
        assert connection.session is None


class TestConnectionLifecycle:
    """Test connection lifecycle (connect, disconnect, reconnect)."""

    def test_connect_success(self, connection):
        """Successfully connect to mock server."""
        # Note: This test requires mock server running
        # In actual testing, we'd use pytest-flask or mock the requests
        pass

    def test_disconnect(self, connection):
        """Disconnect from server."""
        # Connect first
        # connection.connect()

        # Disconnect
        connection.disconnect()

        assert connection.status == ConnectionStatus.DISCONNECTED
        assert connection.session is None

    def test_reconnect(self, connection):
        """Reconnect to server."""
        # Test reconnection logic
        pass

    def test_context_manager(self, connection_config):
        """Use connection as context manager."""
        # with MidasConnection(config=connection_config) as conn:
        #     assert conn.is_connected()
        #
        # assert conn.status == ConnectionStatus.DISCONNECTED
        pass


class TestHTTPMethods:
    """Test HTTP method wrappers."""

    def test_get_request(self, connection):
        """Test GET request."""
        # Mock or skip if server not running
        pass

    def test_post_request(self, connection):
        """Test POST request."""
        pass

    def test_put_request(self, connection):
        """Test PUT request."""
        pass

    def test_delete_request(self, connection):
        """Test DELETE request."""
        pass


class TestErrorHandling:
    """Test error handling."""

    def test_connection_error_invalid_url(self):
        """Connection to invalid URL should fail."""
        conn = MidasConnection(
            base_url="http://invalid-url-12345:9999",
            api_key="test",
            timeout=1,
            max_retries=1,
        )

        with pytest.raises(MidasConnectionError):
            conn.connect()

    def test_request_without_connection(self, connection):
        """Request without connection should attempt to connect."""
        # This would fail if no server available
        pass

    def test_api_error_handling(self, connection):
        """Test handling of API errors."""
        # Test 400, 404, 500 responses
        pass


class TestConnectionInfo:
    """Test connection information methods."""

    def test_get_connection_info(self, connection):
        """Get connection information."""
        info = connection.get_connection_info()

        assert "status" in info
        assert "base_url" in info
        assert "mock_mode" in info
        assert "connected" in info

        assert info["status"] == "disconnected"
        assert info["mock_mode"] is True

    def test_repr(self, connection):
        """Test string representation."""
        repr_str = repr(connection)

        assert "MidasConnection" in repr_str
        assert connection.config.base_url in repr_str


class TestConfiguration:
    """Test configuration handling."""

    def test_default_config(self):
        """Test default configuration values."""
        config = MidasConnectionConfig()

        assert config.base_url == "http://localhost:1301"
        assert config.timeout == 30
        assert config.max_retries == 3
        assert config.mock_mode is False

    def test_custom_config(self):
        """Test custom configuration."""
        config = MidasConnectionConfig(
            base_url="http://custom:8080",
            api_key="custom-key",
            timeout=60,
            max_retries=5,
            mock_mode=True,
        )

        assert config.base_url == "http://custom:8080"
        assert config.api_key == "custom-key"
        assert config.timeout == 60
        assert config.max_retries == 5
        assert config.mock_mode is True


@pytest.mark.integration
class TestWithMockServer:
    """Integration tests with mock server.

    These tests require the mock server to be running.
    Run with: pytest tests/unit/test_connection.py -v -m integration

    To start mock server:
        python tests/mocks/mock_midas_server.py
    """

    @pytest.fixture(scope="class")
    def mock_midas_url(self):
        return "http://localhost:5001"

    @pytest.fixture(scope="class")
    def live_connection(self, mock_midas_url):
        """Create connection to running mock server."""
        conn = MidasConnection(
            base_url=mock_midas_url,
            api_key="test-key",
            mock_mode=True,
        )
        yield conn
        conn.disconnect()

    def test_connect_to_mock_server(self, live_connection):
        """Connect to mock server."""
        result = live_connection.connect()

        assert result is True
        assert live_connection.is_connected()
        assert live_connection.status == ConnectionStatus.CONNECTED

    def test_health_check(self, live_connection):
        """Health check with mock server."""
        live_connection.connect()

        response = live_connection.get("/health")

        assert response["status"] == "healthy"
        assert "Mock MIDAS" in response["service"]

    def test_get_model_info(self, live_connection):
        """Get model info from mock server."""
        live_connection.connect()

        info = live_connection.get_model_info()

        assert "name" in info
        assert "version" in info

    def test_crud_operations(self, live_connection):
        """Test CRUD operations with mock server."""
        live_connection.connect()

        # Create node
        create_data = {"Assign": {"1": {"X": 0, "Y": 0, "Z": 0}}}
        create_response = live_connection.put("/db/NODE", data=create_data)

        assert create_response["status"] == "success"

        # Read node
        read_response = live_connection.get("/db/NODE")
        assert "1" in read_response["data"]

        # Update node
        update_data = {"Assign": {"1": {"X": 10, "Y": 20, "Z": 30}}}
        update_response = live_connection.put("/db/NODE", data=update_data)

        assert update_response["status"] == "success"

        # Delete node
        delete_data = {"Assign": ["1"]}
        delete_response = live_connection.delete("/db/NODE", data=delete_data)

        assert delete_response["status"] == "success"

    def test_context_manager_with_server(self, mock_midas_url):
        """Test context manager with live server."""
        with MidasConnection(base_url=mock_midas_url, api_key="test") as conn:
            assert conn.is_connected()

            # Perform operation
            info = conn.get_model_info()
            assert info is not None

        # Connection should be closed
        assert conn.status == ConnectionStatus.DISCONNECTED


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
