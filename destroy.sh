#!/bin/bash
# Cleanup script for data ingestion service
if [ ! -d "venv" ]; then
    echo "VENV not found run setup first"
    exit 1
fi

source venv/bin/activate
read -p "Are you sure you want to continue? (yes/no): " confirm
if [ "$confirm" != "yes" ]; then
    echo "Destroy cancelled"
    exit 0
fi

echo "Destroying stack"
cdk destroy --force

echo "Stack destroyed successfully"
