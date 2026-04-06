"""
Fetcher Lambda
Triggered by EventBridge Scheduler. Reads feeds.json, fetches each RSS/Atom
feed, and pushes individual items to SQS for downstream processing.
"""

import json
import os
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

import boto3

SQS_QUEUE_URL = os.environ["SQS_QUEUE_URL"]
sqs = boto3.client("sqs")


def parse_feed(url: str, provider: str) -> list[dict]:
    """Fetch and parse an RSS/Atom feed, returning a list of normalized items."""
    with urllib.request.urlopen(url, timeout=10) as response:  # nosec — URLs are from controlled config
        content = response.read()

    root = ET.fromstring(content)
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    items = []

    # RSS 2.0
    for item in root.findall(".//item"):
        guid = item.findtext("guid") or item.findtext("link") or ""
        items.append({
            "guid": guid,
            "title": item.findtext("title", ""),
            "link": item.findtext("link", ""),
            "summary": item.findtext("description", ""),
            "published": item.findtext("pubDate", ""),
            "provider": provider,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        })

    # Atom
    for entry in root.findall("atom:entry", ns):
        link_el = entry.find("atom:link", ns)
        link = link_el.get("href", "") if link_el is not None else ""
        guid = entry.findtext("atom:id", link, ns)
        items.append({
            "guid": guid,
            "title": entry.findtext("atom:title", "", ns),
            "link": link,
            "summary": entry.findtext("atom:summary", "", ns),
            "published": entry.findtext("atom:updated", "", ns),
            "provider": provider,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        })

    return items


def handler(event, context):
    feeds_path = os.path.join(os.path.dirname(__file__), "feeds.json")
    with open(feeds_path) as f:
        feeds = json.load(f)

    total_sent = 0
    for feed in feeds:
        try:
            items = parse_feed(feed["url"], feed["provider"])
            for item in items:
                sqs.send_message(
                    QueueUrl=SQS_QUEUE_URL,
                    MessageBody=json.dumps(item),
                    MessageGroupId=feed["provider"],  # for FIFO queues
                )
                total_sent += 1
        except Exception as e:
            # Log and continue — one failing feed should not block others
            print(f"ERROR fetching {feed['name']}: {e}")

    print(f"Fetcher complete. Items sent to SQS: {total_sent}")
    return {"statusCode": 200, "itemsSent": total_sent}
