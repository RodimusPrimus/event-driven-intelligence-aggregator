# Deployment Guide

## Prerequisites

- [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/install-cliv2.html) configured with appropriate credentials
- [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)
- Python 3.12+
- An S3 bucket for SAM deployment artifacts

## Environment Variables

Copy `.env.example` and fill in your values before deploying:

```bash
cp .env.example .env
```

| Variable | Description |
|---|---|
| `DYNAMODB_TABLE_NAME` | Name of the DynamoDB table for intelligence items |
| `SQS_QUEUE_URL` | URL of the SQS queue between Fetcher and Processor |
| `FEED_TTL_DAYS` | Number of days before a DynamoDB item expires (default: `30`) |
| `CLOUDFRONT_CACHE_TTL` | CloudFront cache TTL in seconds (default: `900` = 15 min) |

## Deploy

```bash
# Build the SAM application
sam build

# Deploy (guided first-time setup)
sam deploy --guided

# Subsequent deploys
sam deploy
```

SAM will output the CloudFront distribution URL and API Gateway endpoint on completion.

## Tear Down

```bash
sam delete
```

This removes all provisioned resources. DynamoDB data will be permanently deleted.
