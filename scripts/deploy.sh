#!/bin/bash

# Badger Running Dashboard - Deployment Script
# Handles clean builds and deployment with proper dependency management

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
TEMPLATE_FILE="$REPO_ROOT/cloud/infrastructure/template.yaml"

# Configuration
STACK_NAME="badger-dashboard"
BUCKET_NAME="${BUCKET_NAME:-badger-dashboard-data}"
REGION="${AWS_REGION:-eu-central-1}"
GARMIN_EMAIL="${GARMIN_EMAIL}"
GARMIN_PASSWORD="${GARMIN_PASSWORD}"
GARMIN_API_KEY="${GARMIN_API_KEY:-badger-simple-key-12345}"

echo "🏃‍♂️ Deploying Badger Running Dashboard"
echo "======================================"

# Validate environment variables
if [[ -z "$GARMIN_EMAIL" || -z "$GARMIN_PASSWORD" ]]; then
    echo "❌ Missing required environment variables:"
    echo "   GARMIN_EMAIL and GARMIN_PASSWORD must be set"
    echo "   Run: source .env && $0"
    exit 1
fi

cd "$REPO_ROOT"

# Clean previous builds
echo "🧹 Cleaning previous builds..."
rm -rf .aws-sam/
rm -rf cloud/functions/*/.__pycache__/

# Handle conflicting dependency files for SAM container builds
echo "🔧 Preparing for containerized build..."
BACKUP_DIR="/tmp/badger-backup-$$"
mkdir -p "$BACKUP_DIR"

# Backup and temporarily remove files that conflict with SAM's pip-based builds
GARMIN_FETCHER_DIR="cloud/functions/garmin-fetcher"
for file in pyproject.toml uv.lock .venv; do
    if [[ -e "$GARMIN_FETCHER_DIR/$file" ]]; then
        echo "   Backing up $file"
        cp -r "$GARMIN_FETCHER_DIR/$file" "$BACKUP_DIR/"
        rm -rf "$GARMIN_FETCHER_DIR/$file"
    fi
done

# Build with containerized environment for consistent dependencies
echo "🔨 Building SAM application..."
sam build --template-file "$TEMPLATE_FILE" --use-container

# Restore backed up files
echo "🔄 Restoring dependency files..."
for file in pyproject.toml uv.lock .venv; do
    if [[ -e "$BACKUP_DIR/$file" ]]; then
        cp -r "$BACKUP_DIR/$file" "$GARMIN_FETCHER_DIR/"
    fi
done
rm -rf "$BACKUP_DIR"

# Deploy
echo "🚀 Deploying to AWS..."
sam deploy \
  --stack-name "$STACK_NAME" \
  --parameter-overrides \
    BucketName="$BUCKET_NAME" \
    GarminEmail="$GARMIN_EMAIL" \
    GarminPassword="$GARMIN_PASSWORD" \
    GarminApiKey="$GARMIN_API_KEY" \
  --capabilities CAPABILITY_IAM \
  --region "$REGION" \
  --resolve-s3

# Get API URL
echo "📡 Retrieving API endpoint..."
API_URL=$(aws cloudformation describe-stacks \
  --stack-name "$STACK_NAME" \
  --region "$REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='GarminDataApiUrl'].OutputValue" \
  --output text 2>/dev/null || echo "")

echo ""
echo "✅ Deployment Complete!"
echo "======================="
if [[ -n "$API_URL" ]]; then
    echo "🔗 API URL: $API_URL"
    echo "📝 Update firmware/WIFI_CONFIG.py:"
    echo "   GARMIN_API_URL = \"$API_URL\""
else
    echo "⚠️  Could not retrieve API URL - check CloudFormation outputs"
fi
echo "⏰ Garmin data will be fetched every 4 hours"
echo "🔋 Flash firmware to your Badger2040W and enjoy!"