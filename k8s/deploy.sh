#!/bin/bash
# Deployment script for Kubernetes

set -e

echo "🚗 Deploying AutoScout24 Car Finder to Kubernetes"
echo "=================================================="

# Check if kubectl is available
if ! command -v kubectl &> /dev/null; then
    echo "❌ kubectl not found. Please install kubectl first."
    exit 1
fi

# Check if .env file exists
if [ ! -f "../.env" ]; then
    echo "❌ .env file not found. Please create it from .env.example"
    exit 1
fi

# Load environment variables
source ../.env

echo ""
echo "📝 Step 1: Creating ConfigMap for search configuration..."
kubectl create configmap car-finder-config \
    --from-file=../search_config.csv \
    --dry-run=client -o yaml | kubectl apply -f -

echo ""
echo "📝 Step 2: Creating ConfigMap for application code..."
kubectl create configmap car-finder-app \
    --from-file=../autoscout_scraper.py \
    --from-file=../notifier.py \
    --from-file=../requirements.txt \
    --dry-run=client -o yaml | kubectl apply -f -

echo ""
echo "🔐 Step 3: Creating Secret for credentials..."

# Build secret creation command
SECRET_CMD="kubectl create secret generic car-finder-secrets"

if [ ! -z "$TELEGRAM_BOT_TOKEN" ]; then
    SECRET_CMD="$SECRET_CMD --from-literal=TELEGRAM_BOT_TOKEN=$TELEGRAM_BOT_TOKEN"
fi

if [ ! -z "$TELEGRAM_CHAT_ID" ]; then
    SECRET_CMD="$SECRET_CMD --from-literal=TELEGRAM_CHAT_ID=$TELEGRAM_CHAT_ID"
fi

if [ ! -z "$SEARCH_KEYWORDS" ]; then
    SECRET_CMD="$SECRET_CMD --from-literal=SEARCH_KEYWORDS=\"$SEARCH_KEYWORDS\""
fi

if [ ! -z "$SLACK_WEBHOOK_URL" ]; then
    SECRET_CMD="$SECRET_CMD --from-literal=SLACK_WEBHOOK_URL=$SLACK_WEBHOOK_URL"
fi

if [ ! -z "$EMAIL_FROM" ]; then
    SECRET_CMD="$SECRET_CMD --from-literal=EMAIL_FROM=$EMAIL_FROM"
fi

if [ ! -z "$EMAIL_TO" ]; then
    SECRET_CMD="$SECRET_CMD --from-literal=EMAIL_TO=$EMAIL_TO"
fi

if [ ! -z "$EMAIL_PASSWORD" ]; then
    SECRET_CMD="$SECRET_CMD --from-literal=EMAIL_PASSWORD=$EMAIL_PASSWORD"
fi

SECRET_CMD="$SECRET_CMD --dry-run=client -o yaml | kubectl apply -f -"

eval $SECRET_CMD

echo ""
echo "📝 Step 4: Applying CronJob..."
kubectl apply -f cronjob.yaml

echo ""
echo "✅ Deployment complete!"
echo ""
echo "📊 Verify deployment:"
echo "  kubectl get cronjob car-finder"
echo "  kubectl get configmap"
echo "  kubectl get secrets"
echo ""
echo "🔍 View logs:"
echo "  kubectl get jobs"
echo "  kubectl logs -l app=car-finder"
echo ""
echo "▶️  Trigger manual run:"
echo "  kubectl create job --from=cronjob/car-finder car-finder-manual-\$(date +%s)"
echo ""
