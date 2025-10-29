"""Lambda handler for weekly summaries."""

import json
import logging
import os
from datetime import datetime, timedelta

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource('dynamodb')
s3 = boto3.client('s3')

table = dynamodb.Table(os.environ.get('TABLE_NAME', 'data-table'))
bucket_name = os.environ.get('BUCKET_NAME', 'summaries')


def handler(event, context):
    """
    Generate weekly summary with total item count from DynamoDB.
    This function counts all items in the database and generates a summary
    file stored in S3. 
    """
    try:
        total_items = count_all_items()

        now = datetime.utcnow()
        period_start = now - timedelta(days=7)

        summary = create_summary(period_start, now, total_items)
        upload_summary_to_s3(summary, now)

        logger.info(f"Summary generated. Total items: {total_items}")
        return {
            'statusCode': 200,
            'body': json.dumps({
                'success': True,
                'summary': summary
            })
        }

    except ClientError as e:
        logger.error(f"AWS error: {e}")
        return {
            'statusCode': 500,
            'body': json.dumps({
                'success': False,
                'error': 'AWS error occurred'
            })
        }
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return {
            'statusCode': 500,
            'body': json.dumps({
                'success': False,
                'error': 'Internal server error'
            })
        }


def count_all_items():
    """Count total number of items in DynamoDB."""
    response = table.scan(Select='COUNT')
    return response.get('Count', 0)


def create_summary(period_start, period_end, total_items):
    """Create summary with report period and item count."""
    return {
        'periodStart': period_start.isoformat() + 'Z',
        'periodEnd': period_end.isoformat() + 'Z',
        'totalItems': total_items,
        'generatedAt': int(period_end.timestamp() * 1000)
    }


def upload_summary_to_s3(summary, timestamp):
    """Upload summary JSON file to S3 bucket."""
    filename = f"summary-{timestamp.strftime('%Y-%m-%d')}.json"

    s3.put_object(
        Bucket=bucket_name,
        Key=filename,
        Body=json.dumps(summary, indent=2),
        ContentType='application/json'
    )

    logger.info(f"Summary uploaded to s3://{bucket_name}/{filename}")
