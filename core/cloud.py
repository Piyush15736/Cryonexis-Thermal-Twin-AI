import json
import math
import os

import boto3
from botocore.config import Config

from .optimizer import solve


PROFILE = "cryonexis"
REGION = "ap-south-1"
FUNCTION = "cryonexis-thermal-twin"
ROLE = "cryonexis-lambda-execution"


def client(service):
    return boto3.Session(profile_name=PROFILE, region_name=REGION).client(
        service,
        region_name=REGION,
        config=Config(
            connect_timeout=4, read_timeout=10, retries={"total_max_attempts": 1}
        ),
    )


def matches(actual, expected):
    if type(expected) is dict:
        return (
            type(actual) is dict
            and actual.keys() == expected.keys()
            and all(matches(actual[k], v) for k, v in expected.items())
        )
    if type(expected) is list:
        return (
            type(actual) is list
            and len(actual) == len(expected)
            and all(matches(a, b) for a, b in zip(actual, expected))
        )
    if type(expected) is float:
        return type(actual) in (int, float) and math.isclose(
            actual, expected, abs_tol=1e-8
        )
    return type(actual) == type(expected) and actual == expected


def invoke(home, outdoor):
    name = FUNCTION
    response = client("lambda").invoke(
        FunctionName=name,
        InvocationType="RequestResponse",
        Payload=json.dumps(dict(home=home, outdoor=outdoor), allow_nan=False).encode(),
    )
    if response.get("FunctionError") or response["StatusCode"] != 200:
        raise RuntimeError("Lambda error")
    body = json.load(response["Payload"])
    if body.get("statusCode") != 200 or not matches(
        body.get("result"), solve(home, outdoor)
    ):
        raise RuntimeError("Unexpected cloud response")
    return body["result"]


def order_facts(facts):
    # Generative output is restricted to a permutation of deterministic statements.
    response = client("bedrock-runtime").converse(
        modelId=os.environ["CRYONEXIS_BEDROCK_MODEL"],
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "text": "Order these facts for a household, most important first. Return only a JSON array of all zero-based indices. "
                        + json.dumps(facts)
                    }
                ],
            }
        ],
        inferenceConfig={"maxTokens": 40, "temperature": 0},
    )
    order = json.loads(response["output"]["message"]["content"][0]["text"])
    if (
        type(order) != list
        or not all(type(i) == int for i in order)
        or sorted(order) != list(range(len(facts)))
    ):
        raise ValueError("Invalid order")
    return [facts[i] for i in order]
