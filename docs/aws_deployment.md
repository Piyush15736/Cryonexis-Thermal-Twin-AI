# Private Lambda deployment and verification

On 19 December 2026 the project deployed one Python 3.13 Lambda in Mumbai and verified its output through both the signed SDK client and the running Streamlit dashboard. The deployment reused the existing execution role. No IAM grants or public endpoints were added. The browser starts locally and displays the verification state of its current session.

![Earlier verified Lambda response before the light interface redesign](../assets/aws-verified.png)

The [redesigned verification page](../assets/aws.png) starts with no invocation in the current session. The redesign did not change cloud configuration or initiate new AWS requests.

## Run locally or verify an existing deployment

The local path needs no AWS credentials. For access to an authorized deployment, use the local AWS profile `cryonexis` with region `ap-south-1`. The code pins the profile, region and function `cryonexis-thermal-twin`. Profile names are local aliases and contain no credentials. The AWS account and its configuration are private. Cloning the code does not grant cloud access.

Use your existing approved sign-in method to renew the profile when necessary. See [Boto3 authentication](https://docs.aws.amazon.com/boto3/latest/guide/credentials.html). Never paste sign-in responses into the repository. This PowerShell check displays only whether the call succeeded.

```powershell
aws sts get-caller-identity --profile cryonexis --region ap-south-1 --query "Account != null" --no-cli-pager
```

Each invocation may incur charges. Once authorized, select **AWS Integration → Test AWS Connection**. Inspect the calculated values and verification time, then select **Use Lambda for household changes**. New room inputs, weather or budget can trigger a new invocation. Select **Switch to local** before experimenting offline. Alternatively, run one standalone verification from the repository root.

```powershell
.\.venv\Scripts\python -m aws_backend.verify
```

## Deploy once in an authorized account

First confirm budget and credit availability in [AWS Billing](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/credits-view-balance.html). The script requires an existing role named `cryonexis-lambda-execution` that trusts Lambda. It creates no roles. It checks identity and the role, refuses mismatched configurations, packages allowlisted source files and creates a private 128 MB function with a 10 s timeout if absent. It preserves an existing function and invokes it once. It does not update code automatically.

```powershell
.\.venv\Scripts\python -m aws_backend.deploy
```

Handler path is `aws_backend.lambda_function.handler`. The ZIP contains standard-library-only code and the two data files. See [Lambda packaging](https://docs.aws.amazon.com/lambda/latest/dg/python-package.html). No API Gateway, provisioned concurrency or function URL is required.

## Contract

[Sample request](../aws_backend/test_event.json) has exactly two keys, home and outdoor. Outdoor is a list of twelve numbers in °C. Home fields and bounds are in [model.py](../core/model.py). Response statusCode 200 carries result with base, greedy, best, sensitivity and alternatives. Each simulation includes ordered catalog indices, INR, thirteen temperatures, minimum, average, cdh, losses and capacity. Invalid input returns 400 and a safe error. Unexpected calculation errors return 500. The SDK client also checks transport status, FunctionError and agreement with the shared local solver. For the supplied event expect ₹1,450 and about 79.61 °C·h. Expected results alone do not verify deployment.

## Permissions

Deployment needs iam:GetRole and iam:PassRole scoped to the specified execution role, with passing limited to Lambda. Function checks and deployment use lambda:GetFunctionConfiguration, lambda:CreateFunction and lambda:InvokeFunction on this function. No AWS data-service permissions are needed by the solver. A separate dashboard identity only needs invocation on this function. Substitute your account locally.

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": "lambda:InvokeFunction",
    "Resource": "arn:aws:lambda:ap-south-1:ACCOUNT_ID:function:cryonexis-thermal-twin"
  }]
}
```

Bedrock remains optional and unused. Leave CRYONEXIS_BEDROCK_MODEL unset without separate cost approval and model access.

## Costs and cleanup

An example 100 ms billed execution at 128 MB uses 0.0125 GB-seconds plus one request. Multiply by invocation count and the current [regional Lambda rates](https://aws.amazon.com/lambda/pricing/). Initialization, retries, account allowances and other services can change costs. Assume no free allowance. Billing alerts are not hard spending caps.

For example, 5 calls at 128 MB and 100 ms each would use 0.0625 GB-seconds plus request fees. This example is illustrative. Actual billed duration and available credits depend on the account. The execution role may permit separate log charges. Check the billing console. Do not assume free coverage.

After judging, confirm ownership and obtain deletion authorization before using the following cleanup command. Preserve the existing execution role.

```powershell
aws lambda delete-function --function-name cryonexis-thermal-twin --region ap-south-1 --profile cryonexis
```
