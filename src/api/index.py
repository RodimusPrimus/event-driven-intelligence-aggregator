"""
API Lambda
Invoked by API Gateway on CloudFront cache misses. Queries DynamoDB and
returns a structured JSON payload of intelligence items.
"""

import json
import os
from datetime import datetime, timezone

import boto3
from boto3.dynamodb.conditions import Attr

DYNAMODB_TABLE_NAME = os.environ["DYNAMODB_TABLE_NAME"]

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(DYNAMODB_TABLE_NAME)

CORS_HEADERS = {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*",
    "Cache-Control": "public, max-age=900",  # align with CloudFront TTL
}


def handler(event, context):
    try:
        provider = event.get("queryStringParameters", {}) or {}
        provider_filter = provider.get("provider")

        now_ts = int(datetime.now(timezone.utc).timestamp())

        # Filter out expired items (belt-and-suspenders alongside DynamoDB TTL)
        filter_expr = Attr("ttl").gt(now_ts)
        if provider_filter:
            filter_expr = filter_expr & Attr("provider").eq(provider_filter)

        response = table.scan(
            FilterExpression=filter_expr,
            ProjectionExpression="guid, title, link, summary, published, provider",
        )

        items = sorted(
            response.get("Items", []),
            key=lambda x: x.get("published", ""),
            reverse=True,
        )

        return {
            "statusCode": 200,
            "headers": CORS_HEADERS,
            "body": json.dumps({"items": items, "count": len(items)}),
        }

    except Exception as e:
        print(f"ERROR in API handler: {e}")
        return {
            "statusCode": 500,
            "headers": CORS_HEADERS,
            "body": json.dumps({"error": "Internal server error"}),
        }
