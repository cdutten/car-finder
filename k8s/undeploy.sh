#!/bin/bash
# Cleanup script for Kubernetes resources

set -e

echo "🗑️  Removing AutoScout24 Car Finder from Kubernetes"
echo "===================================================="

echo ""
echo "Deleting CronJob..."
kubectl delete cronjob car-finder --ignore-not-found=true

echo ""
echo "Deleting ConfigMaps..."
kubectl delete configmap car-finder-config --ignore-not-found=true
kubectl delete configmap car-finder-app --ignore-not-found=true

echo ""
echo "Deleting Secrets..."
kubectl delete secret car-finder-secrets --ignore-not-found=true

echo ""
echo "Deleting completed Jobs..."
kubectl delete jobs -l app=car-finder --ignore-not-found=true

echo ""
echo "✅ Cleanup complete!"
