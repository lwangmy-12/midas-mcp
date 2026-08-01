import asyncio

from midas_mcp.server import _model_create, _model_open, _model_save, _validation_run


class DummyConn:
    def __init__(self):
        self.calls = []

    def post(self, endpoint, data=None):
        self.calls.append((endpoint, data))
        return {"data": {"message": "ok", "info": {"name": data.get("name", "Untitled"), "unit": data.get("unit", {})}}}

    def get(self, endpoint, params=None):
        self.calls.append((endpoint, params))
        if endpoint == "/db/NODE":
            return {"data": {"1": {"X": 0, "Y": 0, "Z": 0}}}
        if endpoint == "/db/ELEM":
            return {"data": {"1": {"TYPE": "BEAM"}}}
        if endpoint == "/db/cons":
            return {"data": {"1": {"CONSTRAINT": "1110000"}}}
        if endpoint == "/db/STLD":
            return {"data": {"1": {"NAME": "DC", "TYPE": "DC"}}}
        return {"data": {}}


class TestServerModelValidationTools:
    def test_model_create(self):
        conn = DummyConn()
        text = asyncio.run(_model_create(conn, {"name": "Bridge A", "unit": {"length": "m", "force": "kN"}}))
        assert "Bridge A" in text[0].text

    def test_model_open(self):
        conn = DummyConn()
        text = asyncio.run(_model_open(conn, {"path": "D:/model.mcb"}))
        assert "D:/model.mcb" in text[0].text

    def test_model_save(self):
        conn = DummyConn()
        text = asyncio.run(_model_save(conn, {"path": "D:/model.mcb"}))
        assert "saved" in text[0].text.lower()

    def test_validation_run(self):
        conn = DummyConn()
        text = asyncio.run(_validation_run(conn))
        assert "Validation Summary" in text[0].text
        assert "Errors: none" in text[0].text
