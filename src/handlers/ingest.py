"""Lambda handler for data ingestion."""

import json
import logging
import os
import uuid
from datetime import datetime

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(os.environ.get('TABLE_NAME', 'data-table'))


def handler(event, context):
    """
    Handle POST /data requests to ingest JSON data.
    Receives JSON data via API Gateway, generates a unique ID,
    adds timestamp, and persists to table.
    """
    try:
        request_body = parse_request_body(event)

        if not request_body:
            return create_response(400, {
                'success': False,
                'error': 'Request body cannot be empty'
            })

        item = create_data_item(request_body)
        save_item(item)

        logger.info(f"Data ingested. Item ID: {item['id']}")

        return create_response(200, {
            'success': True,
            'message': 'Data saved',
            'id': item['id'],
            'timestamp': item['timestamp']
        })

    except json.JSONDecodeError:
        logger.error("Invalid JSON in request body")
        return create_response(400, {
            'success': False,
            'error': 'Invalid JSON format'
        })

    except ClientError as e:
        logger.error(f"DynamoDB error: {e}")
        return create_response(500, {
            'success': False,
            'error': 'Database operation error'
        })

    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return create_response(500, {
            'success': False,
            'error': 'Internal server error'
        })


def parse_request_body(event):
    """Parse and validate the request body from API Gateway"""
    body_str = event.get('body', '{}')
    return json.loads(body_str)


def create_data_item(data):
    """Create data item with generated ID and timestamp."""
    return {
        'id': str(uuid.uuid4()),
        'timestamp': int(datetime.utcnow().timestamp() * 1000),
        'data': data
    }


def save_item(item):
    """Persist item to DynamoDB table."""
    table.put_item(Item=item)


def create_response(status_code, body):
    """Create standardized API Gateway response with CORS headers."""
    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Methods': 'POST, OPTIONS',
            'Access-Control-Allow-Headers': 'Content-Type'
        },
        'body': json.dumps(body)
    }
