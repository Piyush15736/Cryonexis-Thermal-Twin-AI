from core.optimizer import solve


def handler(event, context):
    if type(event) != dict or set(event) != {"home", "outdoor"}:
        return {"statusCode": 400, "error": "Expected home and outdoor."}
    try:
        return {"statusCode": 200, "result": solve(event["home"], event["outdoor"])}
    except ValueError as exc:
        return {"statusCode": 400, "error": str(exc)}
    except Exception:
        return {"statusCode": 500, "error": "Calculation unavailable."}
