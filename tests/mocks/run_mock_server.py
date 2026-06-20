"""Start the Mock MIDAS server on port 5001."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from tests.mocks.mock_midas_server import create_mock_app

if __name__ == "__main__":
    app = create_mock_app()
    print("Mock MIDAS Civil NX API running at http://localhost:5001")
    print("Health check: http://localhost:5001/health")
    print("Press Ctrl+C to stop.")
    app.run(host="localhost", port=5001, debug=False)
