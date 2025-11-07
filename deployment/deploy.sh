#!/bin/bash

# Code Review Agent Deployment Script
# This script builds and deploys the Lambda function to AWS

set -e

echo "🚀 Code Review Agent Deployment"
echo "================================"

# Check if AWS CLI is installed
if ! command -v aws &> /dev/null; then
    echo "❌ AWS CLI is not installed. Please install it first."
    exit 1
fi

# Check if SAM CLI is installed
if ! command -v sam &> /dev/null; then
    echo "❌ AWS SAM CLI is not installed. Please install it first."
    echo "Install with: pip install aws-sam-cli"
    exit 1
fi

# Load environment variables
if [ -f ../.env ]; then
    echo "✅ Loading environment variables from .env"
    export $(cat ../.env | grep -v '^#' | xargs)
else
    echo "⚠️  No .env file found. Using environment variables."
fi

# Check required environment variables
if [ -z "$GITHUB_TOKEN" ]; then
    echo "❌ GITHUB_TOKEN is not set"
    exit 1
fi

echo "✅ Environment variables loaded"

# Build the Lambda package
echo ""
echo "📦 Building Lambda package..."
cd ..
sam build -t deployment/template.yaml

# Deploy
echo ""
echo "🚀 Deploying to AWS..."
sam deploy \
    --template-file .aws-sam/build/template.yaml \
    --config-file deployment/samconfig.toml \
    --parameter-overrides \
        GitHubToken="$GITHUB_TOKEN" \
        GitHubWebhookSecret="${GITHUB_WEBHOOK_SECRET:-}" \
        JiraUrl="${JIRA_URL:-}" \
        JiraEmail="${JIRA_EMAIL:-}" \
        JiraApiToken="${JIRA_API_TOKEN:-}" \
    --no-confirm-changeset \
    --no-fail-on-empty-changeset

# Get outputs
echo ""
echo "✅ Deployment complete!"
echo ""
echo "📋 Stack Outputs:"
aws cloudformation describe-stacks \
    --stack-name code-review-agent \
    --query 'Stacks[0].Outputs' \
    --output table

# Get webhook URL
WEBHOOK_URL=$(aws cloudformation describe-stacks \
    --stack-name code-review-agent \
    --query 'Stacks[0].Outputs[?OutputKey==`WebhookUrl`].OutputValue' \
    --output text)

echo ""
echo "🎯 Next Steps:"
echo "=============="
echo ""
echo "1. Configure GitHub Webhook:"
echo "   URL: $WEBHOOK_URL"
echo "   Content type: application/json"
echo "   Secret: [Your GITHUB_WEBHOOK_SECRET if configured]"
echo "   Events: Pull requests, Issue comments"
echo ""
echo "2. Test the webhook by:"
echo "   - Creating a new PR"
echo "   - Commenting 'agent review' on an existing PR"
echo ""
echo "3. Monitor logs:"
echo "   aws logs tail /aws/lambda/code-review-agent --follow"
echo ""
