"""Tests for Mock MIDAS Server.

Run these tests to verify the mock server works correctly.

Usage:
    pytest tests/mocks/test_mock_server.py -v
"""

import pytest
import requests
from tests.mocks.mock_midas_server import create_mock_app


@pytest.fixture
def mock_server():
    """Create mock server for testing."""
    app = create_mock_app()
    app.config["TESTING"] = True
    return app


@pytest.fixture
def client(mock_server):
    """Create test client."""
    return mock_server.test_client()


@pytest.fixture
def api_headers():
    """Standard API headers."""
    return {"MAPI-Key": "test-api-key", "Content-Type": "application/json"}


class TestHealthCheck:
    """Test health check endpoint."""

    def test_health_check(self, client):
        """Test /health endpoint."""
        response = client.get("/health")
        assert response.status_code == 200

        data = response.get_json()
        assert data["status"] == "healthy"
        assert "Mock MIDAS" in data["service"]


class TestAuthentication:
    """Test API key authentication."""

    def test_missing_api_key(self, client):
        """Request without API key should fail."""
        response = client.get("/db/NODE")
        assert response.status_code == 401

        data = response.get_json()
        assert data["status"] == "error"
        assert "MAPI-Key" in data["message"]

    def test_valid_api_key(self, client, api_headers):
        """Request with API key should succeed."""
        response = client.get("/db/NODE", headers=api_headers)
        assert response.status_code == 200


class TestNodeOperations:
    """Test node CRUD operations."""

    def test_get_empty_nodes(self, client, api_headers):
        """Get nodes from empty database."""
        response = client.get("/db/NODE", headers=api_headers)
        assert response.status_code == 200

        data = response.get_json()
        assert data["data"] == {}

    def test_create_node(self, client, api_headers):
        """Create a node."""
        payload = {"Assign": {"1": {"X": 0, "Y": 0, "Z": 0}}}

        response = client.put("/db/NODE", json=payload, headers=api_headers)
        assert response.status_code == 200

        data = response.get_json()
        assert data["status"] == "success"
        assert data["data"]["updated_count"] == 1

    def test_get_created_node(self, client, api_headers):
        """Create and retrieve a node."""
        # Create node
        payload = {"Assign": {"1": {"X": 10, "Y": 20, "Z": 30}}}
        client.put("/db/NODE", json=payload, headers=api_headers)

        # Get all nodes
        response = client.get("/db/NODE", headers=api_headers)
        data = response.get_json()

        assert "1" in data["data"]
        assert data["data"]["1"]["X"] == 10
        assert data["data"]["1"]["Y"] == 20
        assert data["data"]["1"]["Z"] == 30

    def test_get_specific_node(self, client, api_headers):
        """Get a specific node by ID."""
        # Create node
        payload = {"Assign": {"1": {"X": 5, "Y": 10, "Z": 15}}}
        client.put("/db/NODE", json=payload, headers=api_headers)

        # Get specific node
        response = client.get("/db/NODE/1", headers=api_headers)
        assert response.status_code == 200

        data = response.get_json()
        assert "1" in data["data"]

    def test_update_node(self, client, api_headers):
        """Update an existing node."""
        # Create node
        payload = {"Assign": {"1": {"X": 0, "Y": 0, "Z": 0}}}
        client.put("/db/NODE", json=payload, headers=api_headers)

        # Update node
        update_payload = {"Assign": {"1": {"X": 100, "Y": 200, "Z": 300}}}
        client.put("/db/NODE", json=update_payload, headers=api_headers)

        # Verify update
        response = client.get("/db/NODE/1", headers=api_headers)
        data = response.get_json()

        assert data["data"]["1"]["X"] == 100
        assert data["data"]["1"]["Y"] == 200

    def test_create_multiple_nodes(self, client, api_headers):
        """Create multiple nodes at once."""
        payload = {
            "Assign": {
                "1": {"X": 0, "Y": 0, "Z": 0},
                "2": {"X": 10, "Y": 0, "Z": 0},
                "3": {"X": 10, "Y": 10, "Z": 0},
            }
        }

        response = client.put("/db/NODE", json=payload, headers=api_headers)
        data = response.get_json()

        assert data["data"]["updated_count"] == 3

        # Verify all nodes exist
        response = client.get("/db/NODE", headers=api_headers)
        nodes = response.get_json()["data"]

        assert len(nodes) == 3
        assert "1" in nodes
        assert "2" in nodes
        assert "3" in nodes

    def test_delete_node(self, client, api_headers):
        """Delete a node."""
        # Create nodes
        payload = {
            "Assign": {
                "1": {"X": 0, "Y": 0, "Z": 0},
                "2": {"X": 10, "Y": 0, "Z": 0},
            }
        }
        client.put("/db/NODE", json=payload, headers=api_headers)

        # Delete node 1
        delete_payload = {"Assign": ["1"]}
        response = client.delete("/db/NODE", json=delete_payload, headers=api_headers)

        assert response.status_code == 200
        data = response.get_json()
        assert data["data"]["deleted_count"] == 1

        # Verify only node 2 remains
        response = client.get("/db/NODE", headers=api_headers)
        nodes = response.get_json()["data"]

        assert "1" not in nodes
        assert "2" in nodes


class TestElementOperations:
    """Test element operations."""

    def test_create_beam_element(self, client, api_headers):
        """Create a beam element."""
        # Create nodes first
        nodes = {
            "Assign": {
                "1": {"X": 0, "Y": 0, "Z": 0},
                "2": {"X": 10, "Y": 0, "Z": 0},
            }
        }
        client.put("/db/NODE", json=nodes, headers=api_headers)

        # Create element
        element = {
            "Assign": {
                "1": {
                    "TYPE": "BEAM",
                    "NODE": [1, 2],
                    "MATL": 1,
                    "SECT": 1,
                }
            }
        }
        response = client.put("/db/ELEM", json=element, headers=api_headers)

        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "success"


class TestAnalysis:
    """Test analysis operations."""

    def test_analysis_without_model(self, client, api_headers):
        """Running analysis without model should fail."""
        response = client.post("/analysis/run", headers=api_headers)

        assert response.status_code == 400
        data = response.get_json()
        assert "nodes and elements" in data["message"].lower()

    def test_run_analysis(self, client, api_headers):
        """Run analysis with a valid model."""
        # Create simple model
        nodes = {
            "Assign": {
                "1": {"X": 0, "Y": 0, "Z": 0},
                "2": {"X": 10, "Y": 0, "Z": 0},
            }
        }
        client.put("/db/NODE", json=nodes, headers=api_headers)

        element = {"Assign": {"1": {"TYPE": "BEAM", "NODE": [1, 2]}}}
        client.put("/db/ELEM", json=element, headers=api_headers)

        # Run analysis
        response = client.post("/analysis/run", headers=api_headers)

        assert response.status_code == 200
        data = response.get_json()
        assert data["data"]["status"] == "completed"

    def test_get_analysis_status(self, client, api_headers):
        """Get analysis status."""
        response = client.get("/analysis/status", headers=api_headers)

        assert response.status_code == 200
        data = response.get_json()
        assert "status" in data["data"]

    def test_get_reactions_without_analysis(self, client, api_headers):
        """Getting reactions without analysis should fail."""
        response = client.get("/post/reactions", headers=api_headers)

        assert response.status_code == 400

    def test_get_results_after_analysis(self, client, api_headers):
        """Get results after running analysis."""
        # Create and analyze model
        nodes = {
            "Assign": {
                "1": {"X": 0, "Y": 0, "Z": 0},
                "2": {"X": 10, "Y": 0, "Z": 0},
            }
        }
        client.put("/db/NODE", json=nodes, headers=api_headers)

        element = {"Assign": {"1": {"TYPE": "BEAM", "NODE": [1, 2]}}}
        client.put("/db/ELEM", json=element, headers=api_headers)

        client.post("/analysis/run", headers=api_headers)

        # Get results
        reactions = client.get("/post/reactions", headers=api_headers)
        assert reactions.status_code == 200

        displacements = client.get("/post/displacements", headers=api_headers)
        assert displacements.status_code == 200

        forces = client.get("/post/forces", headers=api_headers)
        assert forces.status_code == 200


class TestModelManagement:
    """Test model management operations."""

    def test_get_model_info(self, client, api_headers):
        """Get model information."""
        response = client.get("/model/info", headers=api_headers)

        assert response.status_code == 200
        data = response.get_json()
        assert "name" in data["data"]
        assert "unit" in data["data"]

    def test_create_new_model(self, client, api_headers):
        """Create a new model."""
        payload = {"name": "Test Bridge", "unit": {"length": "ft", "force": "kip"}}

        response = client.post("/model/new", json=payload, headers=api_headers)

        assert response.status_code == 200
        data = response.get_json()
        assert data["data"]["info"]["name"] == "Test Bridge"
        assert data["data"]["info"]["unit"]["length"] == "ft"

    def test_reset_clears_data(self, client, api_headers):
        """Reset should clear all model data."""
        # Add some data
        nodes = {"Assign": {"1": {"X": 0, "Y": 0, "Z": 0}}}
        client.put("/db/NODE", json=nodes, headers=api_headers)

        # Reset
        client.post("/reset", headers=api_headers)

        # Verify data cleared
        response = client.get("/db/NODE", headers=api_headers)
        data = response.get_json()
        assert data["data"] == {}


class TestErrorHandling:
    """Test error handling."""

    def test_invalid_table(self, client, api_headers):
        """Accessing invalid table should fail gracefully."""
        response = client.get("/db/INVALID_TABLE", headers=api_headers)
        # Should return empty dict for unknown tables
        assert response.status_code in [200, 404]

    def test_missing_assign_key(self, client, api_headers):
        """PUT without Assign key should fail."""
        payload = {"wrong_key": {"1": {"X": 0}}}

        response = client.put("/db/NODE", json=payload, headers=api_headers)

        assert response.status_code == 400
        data = response.get_json()
        assert "Assign" in data["message"]

    def test_get_nonexistent_record(self, client, api_headers):
        """Getting nonexistent record should return 404."""
        response = client.get("/db/NODE/999", headers=api_headers)

        assert response.status_code == 404


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
