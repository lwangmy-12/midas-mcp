from types import SimpleNamespace

from midas_mcp.server import (
    _analysis_get_status,
    _load_apply_nodal,
    _loadcomb_create,
    _result_export,
)


class DummyConn:
    def __init__(self):
        self.calls = []

    def put(self, endpoint, data=None):
        self.calls.append((endpoint, data))
        return {"status": "success"}

    def get(self, endpoint, params=None):
        self.calls.append((endpoint, params))
        return {
            "data": {
                "NODE": {"1": {"FX": 10.0, "FY": 5.0, "FZ": 0.0}},
                "ELEM": {"1": {"I": {"FX": 1.0}, "J": {"FX": 2.0}}},
            }
        }

    def post(self, endpoint, data=None):
        self.calls.append((endpoint, data))
        return {"data": {"status": "completed", "message": "ok", "warnings": 0, "errors": 0}}


class TestToolAdditions:
    def test_loadcomb_create(self):
        conn = DummyConn()
        text = awaitable(_loadcomb_create(conn, {
            "name": "DC+DW",
            "cases": [
                {"loadcase_name": "DC", "factor": 1.2},
                {"loadcase_name": "DW", "factor": 0.8},
            ],
        }))
        assert "DC+DW" in text[0].text
        assert conn.calls[0][0] == "/db/LCOM-GEN"

    def test_load_apply_nodal(self):
        conn = DummyConn()
        text = awaitable(_load_apply_nodal(conn, {
            "loadcase_name": "LL",
            "loads": [
                {"node_id": 1, "FX": 10.0, "FY": 0.0, "FZ": 0.0},
            ],
        }))
        assert "Applied nodal load" in text[0].text
        assert conn.calls[0][0] == "/db/CNLD"

    def test_analysis_get_status(self):
        conn = DummyConn()
        text = awaitable(_analysis_get_status(conn))
        assert "Status" in text[0].text

    def test_result_export_json(self):
        conn = DummyConn()
        text = awaitable(_result_export(conn, {"format": "json"}))
        assert "\"status\"" in text[0].text


def awaitable(coro):
    import asyncio
    return asyncio.run(coro)
