import os
import json
import boto3


BUCKET_NAME = os.getenv("BUCKET_NAME")
OBJECT_KEY = os.getenv("OBJECT_KEY", "garmin/latest/data.json")
API_KEY = os.getenv("API_KEY")


def _cors_headers():
    return {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Headers": "*",
        "Access-Control-Allow-Methods": "GET,OPTIONS",
        "Cache-Control": "no-store",
        "Content-Type": "application/json",
    }


def _unauthorized():
    return {
        "statusCode": 401,
        "headers": _cors_headers(),
        "body": json.dumps({"error": "Unauthorized"}),
    }


def lambda_handler(event, context):
    # Preflight
    if event.get("requestContext", {}).get("http", {}).get("method") == "OPTIONS":
        return {"statusCode": 200, "headers": _cors_headers(), "body": ""}

    # Simple API key check: header x-api-key OR Authorization: Bearer <key>
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    provided_key = headers.get("x-api-key")
    if not provided_key:
        auth = headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            provided_key = auth.split(" ", 1)[1]

    if not API_KEY or not provided_key or provided_key != API_KEY:
        return _unauthorized()

    if not BUCKET_NAME:
        return {
            "statusCode": 500,
            "headers": _cors_headers(),
            "body": json.dumps({"error": "Server misconfigured: BUCKET_NAME missing"}),
        }

    s3 = boto3.client("s3")
    try:
        obj = s3.get_object(Bucket=BUCKET_NAME, Key=OBJECT_KEY)
        body = obj["Body"].read().decode("utf-8")
        # Validate JSON
        data = json.loads(body)
        return {
            "statusCode": 200,
            "headers": _cors_headers(),
            "body": json.dumps(data),
        }
    except Exception as e:
        return {
            "statusCode": 500,
            "headers": _cors_headers(),
            "body": json.dumps(
                {"error": "Failed to read data", "detail": str(e)[:200]}
            ),
        }
