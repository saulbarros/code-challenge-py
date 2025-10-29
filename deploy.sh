#!/bin/bash
# Deployment script for data ingestion service
set -e
if [ ! -d "venv" ]; then
    echo "VENV not found run setup first"
    exit 1
fi

source venv/bin/activate

if ! aws sts get-caller-identity &>/dev/null; then
    echo "AWS credentials not configured. Run 'aws configure' first"
    exit 1
fi

cdk bootstrap
cdk synth
cdk deploy --require-approval never

echo ""
echo "Deployment complete"
echo ""
echo "To validate deployment, run:"
echo "  ./test-deployment.sh"
