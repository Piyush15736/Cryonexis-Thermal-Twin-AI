"""Deploy once using the existing project role. No IAM writes."""

import json
from pathlib import Path
import subprocess
import sys
from botocore.exceptions import ClientError
from core.cloud import client, invoke, FUNCTION, ROLE


def deploy():
    identity = client("sts").get_caller_identity()
    role = client("iam").get_role(RoleName=ROLE)["Role"]
    if role["Arn"].split(":")[4] != identity["Account"] or role["RoleName"] != ROLE:
        raise SystemExit("Unexpected execution role")
    lam = client("lambda")
    try:
        cfg = lam.get_function_configuration(FunctionName=FUNCTION)
    except lam.exceptions.ResourceNotFoundException:
        subprocess.run([sys.executable, "aws_backend/package.py"], check=True)
        lam.create_function(
            FunctionName=FUNCTION,
            Role=role["Arn"],
            Runtime="python3.13",
            Handler="aws_backend.lambda_function.handler",
            MemorySize=128,
            Timeout=10,
            Code={"ZipFile": Path("function.zip").read_bytes()},
        )
    else:
        if cfg["Role"] != role["Arn"]:
            raise SystemExit(
                "Existing function uses a different role. No changes made."
            )
        print("Existing function preserved.")
    lam.get_waiter("function_active_v2").wait(FunctionName=FUNCTION)
    print("Function active. Verifying signed invocation.", flush=True)
    result = invoke(**json.loads(Path("aws_backend/test_event.json").read_text()))
    print("Verified against local engine", json.dumps(result["best"]))


if __name__ == "__main__":
    try:
        deploy()
    except ClientError as error:
        raise SystemExit(
            "AWS stopped deployment: "
            + error.response["Error"]["Code"]
            + ". Check resources before retrying."
        ) from None
    except Exception as error:
        raise SystemExit(
            "Deployment stopped: "
            + type(error).__name__
            + ". Check login and resource state."
        ) from None
