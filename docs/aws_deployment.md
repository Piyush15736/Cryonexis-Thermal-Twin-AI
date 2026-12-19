# Private Lambda deployment

The local demo works without AWS. The deployment attempt stopped during the identity check with ExpiredToken. No stack or function was created in that attempt. Only deploy with authorization for requests, compute and any related charges.

## PowerShell from the project root

Use a recent AWS CLI v2 with [AWS console login support](https://docs.aws.amazon.com/boto3/latest/guide/credentials.html) and the environment in the README. Complete sign-in privately. Never paste login output or tokens into chat, source files or a recording.

```powershell
$env:AWS_DEFAULT_REGION = "ap-south-1"
aws login --region ap-south-1
if ($LASTEXITCODE -ne 0) { throw "Sign-in failed" }
.\.venv\Scripts\python -m aws_backend.deploy
```

The script checks STS, checks for an existing function, creates function.zip using an explicit allowlist, creates a CloudFormation stack named cryonexis-execution for the role, deploys cryonexis-thermal-twin (Python 3.13, 128 MB, 10 s), waits and performs one signed invocation. It refuses to overwrite a function. No URL, API Gateway, database, reserved capacity or external library layer is provisioned. The role only trusts Lambda. It has no data-service or logging permissions.

If authentication fails, renew the session. If creation fails later, inspect the stack and Lambda in Mumbai before retrying. A stack left behind without a function must be removed before a fresh creation. Never delete resources unless you have verified this deployment created them. If the function exists, use the verification command instead of deploying again.

## Verify and demonstrate

Additional invocations can incur charges. Once authorized, run either the verification command or **AWS Integration → Test AWS Connection**. To use verified cloud outputs for changed inputs, explicitly switch to Lambda on that page. Changing a budget in cloud mode may invoke Lambda again.

```powershell
.\.venv\Scripts\python -m aws_backend.verify
```

[Sample request](../aws_backend/test_event.json) has exactly two keys, home and outdoor. Outdoor is a list of twelve numbers in °C. Home fields and bounds are in [model.py](../core/model.py). Response statusCode 200 carries result with base, greedy, best, sensitivity and alternatives. Each simulation includes ordered catalog indices, INR, thirteen temperatures, minimum, average, cdh, losses and capacity. Invalid input returns 400 and a safe error. Unexpected calculation errors return 500. The SDK client also checks transport status, FunctionError and agreement with the shared local solver. For the supplied event expect ₹1,450 and about 79.61 °C·h. Expected results alone do not verify deployment.

## Permissions

Use a temporary deployment identity scoped to the target resources. It needs CloudFormation CreateStack and DescribeStacks, IAM CreateRole, GetRole, tagging and PassRole restricted to the stack execution role and lambda.amazonaws.com, plus Lambda GetFunctionConfiguration, CreateFunction and InvokeFunction for this function. Allow stack rollback and deletion actions for cleanup. Organizational policy may require an administrator or a permissions boundary. Keep the dashboard identity separate after deployment. A minimal invocation policy follows. Substitute the account locally.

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

AWS_DEFAULT_REGION defaults to ap-south-1 in the SDK client. CRYONEXIS_FUNCTION overrides the invocation target only. Leave CRYONEXIS_BEDROCK_MODEL unset unless separate model access, bedrock:InvokeModel permission and cost approval exist. The optional feature uses Converse and only reorders fixed facts.

## Costs and cleanup

An example 100 ms billed execution at 128 MB uses 0.0125 GB-seconds plus one request. Multiply by invocation count and the current [regional Lambda rates](https://aws.amazon.com/lambda/pricing/). Initialization, retries, account allowances and other services can change costs. Assume no free allowance. Billing alerts are not hard spending caps. The CloudFormation template creates only an IAM role. No log permission is granted by this stack.

Switch the dashboard to local first. Only for resources created by this deployment, with deletion authorized:

```powershell
aws lambda delete-function --function-name cryonexis-thermal-twin --region ap-south-1
if ($LASTEXITCODE -ne 0) { throw "Check function state before deleting role" }
aws cloudformation delete-stack --stack-name cryonexis-execution --region ap-south-1
aws cloudformation wait stack-delete-complete --stack-name cryonexis-execution --region ap-south-1
```

For a failed role-only deployment, omit the function commands after checking no function depends on the role. See [Lambda packaging](https://docs.aws.amazon.com/lambda/latest/dg/python-package.html).
