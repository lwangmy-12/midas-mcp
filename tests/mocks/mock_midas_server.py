"""Mock MIDAS Civil NX API Server for Development and Testing.

This mock server simulates the MIDAS Civil NX RESTful API, allowing development
and testing without requiring an actual MIDAS installation.

Features:
- Simulates all major MIDAS API endpoints (/db/NODE, /db/ELEM, etc.)
- Provides realistic responses
- Supports PUT, GET, POST, DELETE operations
- Validates request structure
- Can simulate errors and edge cases

Usage:
    # Start in code
    from tests.mocks.mock_midas_server import create_mock_app
    app = create_mock_app()
    app.run(port=5001)

    # Or use pytest fixture (see conftest.py)
"""

from typing import Any, Dict
from flask import Flask, jsonify, request
from dataclasses import dataclass, field
import copy


# Map hyphenated URL table names (post-.upper()) to Python attribute names
_TABLE_ALIAS: Dict[str, str] = {
    "LCOM-GEN":     "LCOM_GEN",
    "LCOM-STEEL":   "LCOM_GEN",
    "LCOM-STLCOMP": "LCOM_GEN",
    "LCOM-CONC":    "LCOM_GEN",
    "LCOM-SRC":     "LCOM_GEN",
}


@dataclass
class MockMidasDatabase:
    """In-memory database for mock MIDAS model."""

    # Model data tables (keys match real MIDAS /db/<TABLE> endpoints)
    NODE: Dict[str, Dict[str, float]] = field(default_factory=dict)
    ELEM: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    MATL: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    SECT: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    CONS: Dict[str, Dict[str, Any]] = field(default_factory=dict)        # Supports    → /db/cons
    STLD: Dict[str, Dict[str, Any]] = field(default_factory=dict)        # Load cases  → /db/STLD
    BODF: Dict[str, Dict[str, Any]] = field(default_factory=dict)        # Self-weight → /db/BODF
    BMLD: Dict[str, Dict[str, Any]] = field(default_factory=dict)        # Beam loads  → /db/bmld
    CNLD: Dict[str, Dict[str, Any]] = field(default_factory=dict)        # Nodal loads → /db/CNLD
    GRUP: Dict[str, Dict[str, Any]] = field(default_factory=dict)        # Struct groups → /db/GRUP
    LCOM_GEN: Dict[str, Dict[str, Any]] = field(default_factory=dict)    # Load combos (general)
    MVCD: Dict[str, Dict[str, Any]] = field(default_factory=dict)        # Moving load code
    LLAN: Dict[str, Dict[str, Any]] = field(default_factory=dict)        # Traffic lanes
    MVHL: Dict[str, Dict[str, Any]] = field(default_factory=dict)        # Vehicles
    UNIT: Dict[str, Dict[str, Any]] = field(default_factory=lambda: {
        "1": {"LENGTH": "M", "FORCE": "KN", "HEAT": "CAL", "TEMPER": "C"}
    })

    # Analysis state
    model_info: Dict[str, Any] = field(
        default_factory=lambda: {
            "name": "Mock Model",
            "version": "2024",
            "unit": {"length": "m", "force": "kN"},
        }
    )

    analysis_status: str = "ready"
    analysis_results: Dict[str, Any] = field(default_factory=dict)

    def reset(self) -> None:
        """Reset all data to initial state."""
        self.__init__()

    def get_table(self, table_name: str) -> Dict[str, Any]:
        """Get table data by name (handles hyphenated load-combo names)."""
        attr = _TABLE_ALIAS.get(table_name, table_name)
        return getattr(self, attr, {})

    def set_table(self, table_name: str, data: Dict[str, Any]) -> None:
        """Set table data (handles hyphenated load-combo names)."""
        attr = _TABLE_ALIAS.get(table_name, table_name)
        setattr(self, attr, data)


def create_mock_app() -> Flask:
    """Create Flask app with mock MIDAS API endpoints."""

    app = Flask(__name__)
    db = MockMidasDatabase()

    # ========== Helper Functions ==========

    def validate_api_key() -> tuple[bool, str]:
        """Validate API key from headers."""
        api_key = request.headers.get("MAPI-Key")
        if not api_key:
            return False, "Missing MAPI-Key header"
        # In mock mode, accept any non-empty key
        return True, ""

    def success_response(data: Any = None) -> tuple[Dict[str, Any], int]:
        """Create success response."""
        if data is None:
            return {"status": "success", "message": "Operation completed"}, 200
        return {"status": "success", "data": data}, 200

    def error_response(message: str, code: int = 400) -> tuple[Dict[str, Any], int]:
        """Create error response."""
        return {"status": "error", "message": message}, code

    # ========== API Endpoints ==========

    @app.route("/health", methods=["GET"])
    def health_check():
        """Health check endpoint."""
        return jsonify(
            {
                "status": "healthy",
                "service": "Mock MIDAS Civil NX API",
                "version": "1.0.0-mock",
                "model_loaded": True,
            }
        )

    @app.route("/db/<table>", methods=["GET"])
    def get_table(table: str):
        """Get all data from a table."""
        valid, error = validate_api_key()
        if not valid:
            return error_response(error, 401)

        table_upper = table.upper()
        data = db.get_table(table_upper)

        if data is None:
            return error_response(f"Table {table} not found", 404)

        return success_response(data)

    @app.route("/db/<table>", methods=["PUT"])
    def update_table(table: str):
        """Update/create records in a table (MIDAS uses PUT for create/update)."""
        valid, error = validate_api_key()
        if not valid:
            return error_response(error, 401)

        try:
            data = request.get_json()
            if not data or "Assign" not in data:
                return error_response("Request must contain 'Assign' key")

            table_upper = table.upper()
            table_data = db.get_table(table_upper)

            if table_data is None:
                return error_response(f"Table {table} not found", 404)

            # Update or create records
            assign_data = data["Assign"]
            for record_id, record_value in assign_data.items():
                table_data[str(record_id)] = record_value

            db.set_table(table_upper, table_data)

            return success_response({"updated_count": len(assign_data)})

        except Exception as e:
            return error_response(f"Error processing request: {str(e)}", 500)

    @app.route("/db/<table>", methods=["DELETE"])
    def delete_records(table: str):
        """Delete records from a table."""
        valid, error = validate_api_key()
        if not valid:
            return error_response(error, 401)

        try:
            data = request.get_json()
            if not data or "Assign" not in data:
                return error_response("Request must contain 'Assign' key")

            table_upper = table.upper()
            table_data = db.get_table(table_upper)

            if table_data is None:
                return error_response(f"Table {table} not found", 404)

            # Delete specified records
            delete_ids = data["Assign"]
            deleted_count = 0

            for record_id in delete_ids:
                if str(record_id) in table_data:
                    del table_data[str(record_id)]
                    deleted_count += 1

            db.set_table(table_upper, table_data)

            return success_response({"deleted_count": deleted_count})

        except Exception as e:
            return error_response(f"Error processing request: {str(e)}", 500)

    @app.route("/db/<table>/<record_id>", methods=["GET"])
    def get_record(table: str, record_id: str):
        """Get a specific record from a table."""
        valid, error = validate_api_key()
        if not valid:
            return error_response(error, 401)

        table_upper = table.upper()
        table_data = db.get_table(table_upper)

        if table_data is None:
            return error_response(f"Table {table} not found", 404)

        if record_id not in table_data:
            return error_response(f"Record {record_id} not found in {table}", 404)

        return success_response({record_id: table_data[record_id]})

    @app.route("/model/info", methods=["GET"])
    def get_model_info():
        """Get model information."""
        valid, error = validate_api_key()
        if not valid:
            return error_response(error, 401)

        return success_response(db.model_info)

    @app.route("/model/new", methods=["POST"])
    def create_new_model():
        """Create a new model (resets database)."""
        valid, error = validate_api_key()
        if not valid:
            return error_response(error, 401)

        db.reset()

        # Set model info from request if provided
        data = request.get_json() or {}
        if "name" in data:
            db.model_info["name"] = data["name"]
        if "unit" in data:
            db.model_info["unit"] = data["unit"]

        return success_response({"message": "New model created", "info": db.model_info})

    @app.route("/model/open", methods=["POST"])
    def open_model():
        """Open an existing model path or identifier."""
        valid, error = validate_api_key()
        if not valid:
            return error_response(error, 401)

        data = request.get_json() or {}
        path = data.get("path", "")
        if not path:
            return error_response("path is required", 400)

        db.model_info["name"] = path
        return success_response({"message": f"Model opened: {path}", "info": db.model_info})

    @app.route("/model/save", methods=["POST"])
    def save_model():
        """Save current model information to a path."""
        valid, error = validate_api_key()
        if not valid:
            return error_response(error, 401)

        data = request.get_json() or {}
        path = data.get("path", "")
        if not path:
            return error_response("path is required", 400)

        return success_response({"message": f"Model saved to {path}", "path": path})

    @app.route("/analysis/run", methods=["POST"])
    def run_analysis():
        """Simulate running analysis."""
        valid, error = validate_api_key()
        if not valid:
            return error_response(error, 401)

        # Check if model has minimum required data
        if not db.NODE or not db.ELEM:
            return error_response("Model must have nodes and elements to run analysis", 400)

        db.analysis_status = "running"

        # Simulate analysis results (mock data)
        db.analysis_results = {
            "reactions": {
                "NODE": {
                    "1": {"FX": 0, "FY": -50.5, "FZ": 0, "MX": 0, "MY": 0, "MZ": 0}
                }
            },
            "displacements": {
                "NODE": {"1": {"UX": 0, "UY": 0, "UZ": 0, "RX": 0, "RY": 0, "RZ": 0}}
            },
            "forces": {
                "ELEM": {
                    "1": {
                        "I": {"FX": 0, "FY": 50.5, "FZ": 0},
                        "J": {"FX": 0, "FY": 50.5, "FZ": 0},
                    }
                }
            },
        }

        db.analysis_status = "completed"

        return success_response(
            {
                "status": "completed",
                "message": "Analysis completed successfully (mock)",
                "warnings": 0,
                "errors": 0,
            }
        )

    @app.route("/analysis/status", methods=["GET"])
    def get_analysis_status():
        """Get analysis status."""
        valid, error = validate_api_key()
        if not valid:
            return error_response(error, 401)

        return success_response({"status": db.analysis_status})

    @app.route("/post/reactions", methods=["GET"])
    def get_reactions():
        """Get support reactions."""
        valid, error = validate_api_key()
        if not valid:
            return error_response(error, 401)

        if db.analysis_status != "completed":
            return error_response("Analysis must be run first", 400)

        return success_response(db.analysis_results.get("reactions", {}))

    @app.route("/post/displacements", methods=["GET"])
    def get_displacements():
        """Get node displacements."""
        valid, error = validate_api_key()
        if not valid:
            return error_response(error, 401)

        if db.analysis_status != "completed":
            return error_response("Analysis must be run first", 400)

        return success_response(db.analysis_results.get("displacements", {}))

    @app.route("/post/forces", methods=["GET"])
    def get_forces():
        """Get element forces."""
        valid, error = validate_api_key()
        if not valid:
            return error_response(error, 401)

        if db.analysis_status != "completed":
            return error_response("Analysis must be run first", 400)

        return success_response(db.analysis_results.get("forces", {}))

    @app.route("/reset", methods=["POST"])
    def reset_database():
        """Reset mock database (testing utility)."""
        db.reset()
        return success_response({"message": "Database reset successfully"})

    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return error_response("Endpoint not found", 404)

    @app.errorhandler(500)
    def internal_error(error):
        return error_response(f"Internal server error: {str(error)}", 500)

    # Store db reference for testing access
    app.mock_db = db

    return app


# ========== Standalone Server ==========

if __name__ == "__main__":
    print("=" * 60)
    print("Mock MIDAS Civil NX API Server")
    print("=" * 60)
    print("Starting server on http://localhost:5001")
    print("API Key: Use any non-empty string for MAPI-Key header")
    print()
    print("Available endpoints:")
    print("  GET  /health")
    print("  GET  /model/info")
    print("  POST /model/new")
    print("  GET  /db/<table>")
    print("  PUT  /db/<table>")
    print("  DELETE /db/<table>")
    print("  GET  /db/<table>/<id>")
    print("  POST /analysis/run")
    print("  GET  /analysis/status")
    print("  GET  /post/reactions")
    print("  GET  /post/displacements")
    print("  GET  /post/forces")
    print("  POST /reset (testing only)")
    print("=" * 60)
    print()

    app = create_mock_app()
    app.run(host="localhost", port=5001, debug=True)
