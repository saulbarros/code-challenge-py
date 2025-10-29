#!/bin/bash
set -e
# Get CDK outputs
API_ENDPOINT=$(aws cloudformation --region us-east-1 describe-stacks \
    --stack-name DataIngestionStack \
    --query 'Stacks[0].Outputs[?OutputKey==`ApiEndpoint`].OutputValue' \
    --output text)

BUCKET_NAME=$(aws cloudformation --region us-east-1 describe-stacks \
    --stack-name DataIngestionStack \
    --query 'Stacks[0].Outputs[?OutputKey==`BucketName`].OutputValue' \
    --output text)

TABLE_NAME=$(aws cloudformation --region us-east-1 describe-stacks \
    --stack-name DataIngestionStack \
    --query 'Stacks[0].Outputs[?OutputKey==`TableName`].OutputValue' \
    --output text)

SUMMARY_FUNCTION=$(aws cloudformation --region us-east-1 describe-stacks \
    --stack-name DataIngestionStack \
    --query 'Stacks[0].Outputs[?OutputKey==`SummaryFunctionName`].OutputValue' \
    --output text)

echo "API Endpoint: $API_ENDPOINT"
echo "Bucket Name: $BUCKET_NAME"
echo "Table Name: $TABLE_NAME"
echo "Summary Function: $SUMMARY_FUNCTION"

echo "Ingesting test data via API"
RESPONSE=$(curl -s -X POST "${API_ENDPOINT}data" \
    -H "Content-Type: application/json" \
    -d '{
        "test": true,
        "source": "validation-script",
        "timestamp": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'",
        "value": 42
    }')

echo ""
echo "Verifying data in DynamoDB"
ITEM_COUNT=$(aws dynamodb scan --table-name "$TABLE_NAME" --select COUNT --query 'Count' --output text)
echo "Total items in DynamoDB: $ITEM_COUNT"

echo ""
echo "Triggering summary generation"
aws lambda invoke \
    --function-name "$SUMMARY_FUNCTION" \
    --payload '{}' \
    /tmp/summary-response.json > /dev/null

echo ""
echo "Verifying summary file in S3"
sleep 3

SUMMARY_FILE="summary-$(date -u +%Y-%m-%d).json"
aws s3 ls "s3://${BUCKET_NAME}/${SUMMARY_FILE}" > /dev/null 2>&1 

aws s3 cp "s3://${BUCKET_NAME}/${SUMMARY_FILE}" /tmp/summary.json > /dev/null
echo "Summary content:"
cat /tmp/summary.json 