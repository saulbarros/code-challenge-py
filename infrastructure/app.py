#!/usr/bin/env python3
"""CDK App"""

import os
from aws_cdk import (
    App,
    Stack,
    Duration,
    RemovalPolicy,
    CfnOutput,
    aws_lambda as lambda_,
    aws_apigateway as apigateway,
    aws_dynamodb as dynamodb,
    aws_s3 as s3,
    aws_events as events,
    aws_events_targets as targets,
)


class DataIngestionStack(Stack):
    """Simple stack."""

    def __init__(self, scope, id, **kwargs):
        super().__init__(scope, id, **kwargs)

        # Get absolute path to handlers directory
        handlers_dir = os.path.join(os.path.dirname(__file__), '..', 'src', 'handlers')

        # DynamoDB
        table = dynamodb.Table(
            self, 'DataTable',
            table_name='data-table',
            partition_key=dynamodb.Attribute(
                name='id',
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY
        )

        # S3
        bucket = s3.Bucket(
            self, 'SummaryBucket',
            bucket_name=f'summaries-{self.account}',
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True
        )

        # Ingest Lambda
        ingest_fn = lambda_.Function(
            self, 'IngestFunction',
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler='ingest.handler',
            code=lambda_.Code.from_asset(handlers_dir),
            environment={
                'TABLE_NAME': table.table_name
            },
            timeout=Duration.seconds(30)
        )
        table.grant_write_data(ingest_fn)

        # Summary Lambda
        summary_fn = lambda_.Function(
            self, 'SummaryFunction',
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler='summary.handler',
            code=lambda_.Code.from_asset(handlers_dir),
            environment={
                'TABLE_NAME': table.table_name,
                'BUCKET_NAME': bucket.bucket_name
            },
            timeout=Duration.seconds(60)
        )
        table.grant_read_data(summary_fn)
        bucket.grant_write(summary_fn)

        # API Gateway
        api = apigateway.RestApi(
            self, 'DataApi',
            rest_api_name='Data Ingestion API',
            default_cors_preflight_options=apigateway.CorsOptions(
                allow_origins=apigateway.Cors.ALL_ORIGINS,
                allow_methods=apigateway.Cors.ALL_METHODS
            )
        )
        api.root.add_resource('data').add_method(
            'POST',
            apigateway.LambdaIntegration(ingest_fn)
        )

        # Weekly schedule (Mondays at 9 AM)
        events.Rule(
            self, 'WeeklyRule',
            schedule=events.Schedule.cron(minute='0', hour='9', week_day='MON'),
        ).add_target(targets.LambdaFunction(summary_fn))

        # Outputs
        CfnOutput(
            self, 'ApiEndpoint',
            value=api.url,
            description='API Gateway endpoint URL',
            export_name='DataIngestionApiEndpoint'
        )

        CfnOutput(
            self, 'BucketName',
            value=bucket.bucket_name,
            description='S3 bucket name for summaries',
            export_name='DataIngestionBucketName'
        )

        CfnOutput(
            self, 'TableName',
            value=table.table_name,
            description='DynamoDB table name',
            export_name='DataIngestionTableName'
        )

        CfnOutput(
            self, 'SummaryFunctionName',
            value=summary_fn.function_name,
            description='Summary Lambda function name',
            export_name='DataIngestionSummaryFunction'
        )


# Create app
app = App()
DataIngestionStack(app, 'DataIngestionStack',
    env={
        'account': os.environ.get('CDK_DEFAULT_ACCOUNT'),
        'region': os.environ.get('CDK_DEFAULT_REGION')
    }
)
app.synth()
