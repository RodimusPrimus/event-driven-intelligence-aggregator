# Architecture

## Diagram

![Architecture Diagram](architecture.png)

## AWS Services

| Service | Purpose |
|---|---|
| **EventBridge Scheduler** | Cron-based trigger — fires the ingestion pipeline on a defined interval (e.g. every 15 minutes) |
| **Lambda — Fetcher** | Pulls RSS/Atom feeds from configured cloud provider sources and pushes each item to SQS |
| **SQS** | Decouples feed ingestion from processing; buffers items and provides retry/DLQ support |
| **Lambda — Processor** | Consumes SQS messages, deduplicates against DynamoDB, normalizes schema, writes new items with TTL |
| **DynamoDB** | Primary data store for processed intelligence items; TTL ensures automatic expiry of stale records |
| **Lambda — API** | Reads from DynamoDB and returns structured JSON — invoked only on CloudFront cache misses |
| **API Gateway (HTTP API)** | Lightweight HTTP endpoint that fronts the API Lambda |
| **CloudFront** | Global edge cache — absorbs the majority of read traffic before it reaches API Gateway or Lambda |
| **S3** | Hosts the static dashboard HTML/JS/CSS; served via CloudFront |
| **CloudWatch** | Centralized logging and monitoring for all Lambda functions and pipeline health |

## Connection Flow

```
EventBridge Scheduler
        │
        │ (cron trigger)
        ▼
Lambda — Fetcher
        │
        │ (SendMessage per feed item)
        ▼
      SQS Queue
        │
        │ (event source mapping)
        ▼
Lambda — Processor
        │
        │ (PutItem / conditional write)
        ▼
    DynamoDB Table
        │
        │ (QueryItems)
        ▼
Lambda — API  ◄──── API Gateway ◄──── CloudFront ◄──── User Browser
                                            │
                                            │ (cache hit → served at edge)
                                            │ (cache miss → origin request)
                                            ▼
                                         S3 Bucket
                                    (static dashboard)
```

## Step-by-Step Flow

### Write Path (Ingestion)

1. **EventBridge Scheduler** fires on a configured cron interval (e.g. `rate(15 minutes)`)
2. **Fetcher Lambda** is invoked — it reads `feeds.json` and fetches each RSS/Atom feed URL
3. Each parsed feed item is sent as an individual message to **SQS**
4. **SQS** triggers the **Processor Lambda** via event source mapping (batch size configurable)
5. **Processor Lambda** checks DynamoDB for duplicates using the item's GUID/URL as the partition key
6. New items are written to **DynamoDB** with a TTL (e.g. 30 days) for automatic expiry
7. **CloudWatch** captures logs and metrics from both Lambda functions throughout

### Read Path (Dashboard)

1. User navigates to the dashboard URL — **CloudFront** serves static assets from **S3**
2. Dashboard JavaScript calls the API endpoint — request hits **CloudFront** first
3. **Cache hit** → CloudFront returns the cached JSON response instantly (no Lambda invocation)
4. **Cache miss** → CloudFront forwards the request to **API Gateway**
5. **API Gateway** invokes the **API Lambda**
6. **API Lambda** queries **DynamoDB** and returns the structured JSON payload
7. **CloudFront** caches the response at the edge — subsequent requests are served without touching Lambda or DynamoDB

## Key Design Decisions

### Why SQS between Fetcher and Processor?
Decoupling ingestion from processing means a slow or failing processor doesn't block the fetcher. SQS also provides built-in retry logic and a Dead Letter Queue (DLQ) for poison-pill messages.

### Why CloudFront in front of API Gateway?
The intelligence feed doesn't change on every request — it updates every 15 minutes. CloudFront with a matching TTL means Lambda and DynamoDB are only hit once per cache interval per edge location, not once per user request. This is the primary cost optimization lever.

### Why DynamoDB TTL over manual cleanup?
TTL offloads expiry to DynamoDB natively at no extra cost, keeping the table lean without any scheduled cleanup Lambda or cron job.

### Why HTTP API Gateway over REST API?
HTTP API is ~70% cheaper than REST API for this use case. The pipeline doesn't require REST API features like request validation, usage plans, or API keys.
