"""
Processor Lambda
Triggered by SQS event source mapping. Deduplicates items against DynamoDB,
normalizes the schema, and writes new items with a TTL.
"""

import json
import os
from datetime import datetime, timezone, timedelta

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

DYNAMODB_TABLE_NAME = os.environ["DYNAMODB_TABLE_NAME"]
FEED_TTL_DAYS = int(os.environ.get("FEED_TTL_DAYS", "30"))

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(DYNAMODB_TABLE_NAME)


def compute_ttl(days: int) -> int:
    expiry = datetime.now(timezone.utc) + timedelta(days=days)
    return int(expiry.timestamp())


def process_item(item: dict) -> bool:
    """
    Write item to DynamoDB using a conditional expression to prevent duplicates.
    Returns True if written, False if duplicate.
    """
    try:
        table.put_item(
            Item={
                "guid": item["guid"],
                "title": item.get("title", ""),
                "link": item.get("link", ""),
                "summary": item.get("summary", ""),
                "published": item.get("published", ""),
                "provider": item.get("provider", ""),
                "fetched_at": item.get("fetched_at", ""),
                "ttl": compute_ttl(FEED_TTL_DAYS),
            },
            ConditionExpression="attribute_not_exists(guid)",
        )
        return True
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False  # duplicate — skip silently
        raise


def handler(event, context):
    written = 0
    skipped = 0

    for record in event.get("Records", []):
        try:
            item = json.loads(record["body"])
            if not item.get("guid"):
                print(f"WARN: item missing guid, skipping: {item.get('title')}")
                skipped += 1
                continue

            if process_item(item):
                written += 1
            else:
                skipped += 1
        except Exception as e:
            print(f"ERROR processing record: {e}")
            raise  # re-raise so SQS retries the message

    print(f"Processor complete. Written: {written}, Skipped (duplicates): {skipped}")
    return {"written": written, "skipped": skipped}
