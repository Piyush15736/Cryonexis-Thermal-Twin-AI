"""Create a dedicated role and one private function. Never update existing resources."""

import json
from pathlib import Path
import subprocess
import sys
import time
from botocore.exceptions import ClientError
from core.cloud import client, invoke

STACK = "cryonexis-execution"
FUNCTION = "cryonexis-thermal-twin"


def deploy():
    import os

    if os.getenv("CRYONEXIS_FUNCTION", FUNCTION) not in ("", FUNCTION):
        raise ValueError("Unset CRYONEXIS_FUNCTION before deployment")
    client("sts").get_caller_identity()
    lam = client("lambda")
    try:
        lam.get_function_configuration(FunctionName=FUNCTION)
    except lam.exceptions.ResourceNotFoundException:
        pass
    else:
        raise SystemExit(
            "Function already exists. No changes made. Run aws_backend.verify."
        )
    subprocess.run([sys.executable, "aws_backend/package.py"], check=True)
    cf = client("cloudformation")
    cf.create_stack(
        StackName=STACK,
        TemplateBody=Path("aws_backend/template.yaml").read_text(),
        Capabilities=["CAPABILITY_IAM"],
    )
    print("Role stack requested. Waiting for completion.", flush=True)
    cf.get_waiter("stack_create_complete").wait(
        StackName=STACK, WaiterConfig={"Delay": 4, "MaxAttempts": 45}
    )
    role = cf.describe_stacks(StackName=STACK)["Stacks"][0]["Outputs"][0]["OutputValue"]
    for attempt in range(10):
        try:
            lam.create_function(
                FunctionName=FUNCTION,
                Role=role,
                Runtime="python3.13",
                Handler="aws_backend.lambda_function.handler",
                MemorySize=128,
                Timeout=10,
                Code={"ZipFile": Path("function.zip").read_bytes()},
            )
            break
        except lam.exceptions.InvalidParameterValueException:
            if attempt == 9:
                raise
            time.sleep(4)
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
