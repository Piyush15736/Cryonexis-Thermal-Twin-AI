from io import BytesIO
import json
import pytest
from core import cloud
from core.weather import DEMO
from core.model import HOMES
from aws_backend.lambda_function import handler


def test_signed_client_contract(monkeypatch):
    class Stub:
        bad = False

        def invoke(self, **kwargs):
            assert kwargs["InvocationType"] == "RequestResponse"
            response = handler(json.loads(kwargs["Payload"]), None)
            if self.bad:
                response["result"]["best"]["cost"] = -100
            return {
                "StatusCode": 200,
                "Payload": BytesIO(json.dumps(response).encode()),
            }

    stub = Stub()
    monkeypatch.setattr(cloud, "client", lambda service: stub)
    assert cloud.invoke(HOMES[0], DEMO)["best"]["cost"] == 1450
    stub.bad = True
    with pytest.raises(RuntimeError):
        cloud.invoke(HOMES[0], DEMO)


def test_fact_filter(monkeypatch):
    class Stub:
        text = "[1,0]"

        def converse(self, **kwargs):
            return {"output": {"message": {"content": [{"text": self.text}]}}}

    stub = Stub()
    monkeypatch.setenv("CRYONEXIS_BEDROCK_MODEL", "stub")
    monkeypatch.setattr(cloud, "client", lambda service: stub)
    assert cloud.order_facts(["A", "B"]) == ["B", "A"]
    stub.text = '["new fact"]'
    with pytest.raises(ValueError):
        cloud.order_facts(["A", "B"])
