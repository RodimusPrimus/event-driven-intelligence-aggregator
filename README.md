# Event Driven Intelligence Aggregator

An event-driven, serverless pipeline utilizing AWS Lambda and CloudFront to globally aggregate and cache real-time cloud intelligence at the edge.

![Architecture Diagram](docs/architecture.png)

## Overview

This project delivers a fully autonomous, zero-maintenance intelligence pipeline engineered for global scale. By leveraging event-driven serverless architecture and edge caching, it automatically extracts and processes real-time data streams into a unified, low-latency dashboard.

The result is a highly available, cost-optimized solution that completely eliminates traditional server management overhead while ensuring instant, reliable access to critical industry insights from anywhere in the world.

## The Challenge

Cloud providers like AWS release hundreds of updates, deprecation notices, and security patches weekly across fragmented channels (RSS, blogs, release notes). Engineering teams waste expensive billable hours manually hunting for this information — or worse, miss a critical update that leads to a security vulnerability or a broken deployment.

This project acts as the centralized **Signal**. It completely automates the ingestion process, ensuring teams have a single, unified source of truth without spending a single minute hunting for it.

## Architecture

See [docs/architecture.md](docs/architecture.md) for the full service breakdown and connection flow.

### AWS Services Used

| Service | Role |
|---|---|
| EventBridge Scheduler | Triggers the pipeline on a cron schedule |
| Lambda (Fetcher) | Fetches and parses RSS/Atom feeds from cloud providers |
| SQS | Decouples ingestion from processing, buffers feed items |
| Lambda (Processor) | Normalizes, deduplicates, and structures data |
| DynamoDB | Stores processed intelligence items with TTL auto-expiry |
| Lambda (API) | Reads from DynamoDB and returns JSON responses |
| API Gateway (HTTP API) | Exposes the Lambda API as a public endpoint |
| CloudFront | Caches API responses at the edge globally |
| S3 | Hosts the static dashboard frontend |
| CloudWatch | Logs and monitors all Lambda executions |

## Outcome

By replacing traditional hosted infrastructure with an event-driven serverless model, this architecture achieves a **100% reduction in idle compute costs** and completely eliminates server maintenance.

The ROI is realized immediately through recaptured engineering hours — the team no longer spends billable time hunting for updates, patching OS vulnerabilities, or managing server capacity.

## Project Structure

```
event-driven-intelligence-aggregator/
├── docs/
│   ├── architecture.md       # Detailed architecture and connection flow
│   └── architecture.png      # Architecture diagram
├── src/
│   ├── fetcher/
│   │   ├── index.py          # Fetcher Lambda handler
│   │   └── feeds.json        # Configured RSS/Atom feed sources
│   ├── processor/
│   │   └── index.py          # Processor Lambda handler
│   └── api/
│       └── index.py          # API Lambda handler
├── frontend/
│   └── index.html            # Static dashboard
├── infra/
│   └── template.yaml         # AWS SAM / CloudFormation template
├── .gitignore
└── README.md
```

## Getting Started

See [docs/deployment.md](docs/deployment.md) for prerequisites and deployment steps.

## License

MIT
