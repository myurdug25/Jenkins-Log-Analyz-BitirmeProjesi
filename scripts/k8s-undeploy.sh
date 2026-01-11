#!/bin/bash
# Kubernetes undeploy script

set -e

echo "=========================================="
echo "🗑️  Jenkins Log Analyzer - Kubernetes Undeploy"
echo "=========================================="

NAMESPACE="${1:-default}"

echo "🗑️  Removing from namespace: ${NAMESPACE}"

# Delete resources
kubectl delete -f k8s/service.yaml -n ${NAMESPACE} --ignore-not-found=true
kubectl delete -f k8s/deployment.yaml -n ${NAMESPACE} --ignore-not-found=true
kubectl delete -f k8s/configmap.yaml -n ${NAMESPACE} --ignore-not-found=true

# PVC'leri silmek istiyorsanız yorum satırını kaldırın
# kubectl delete -f k8s/pvc.yaml -n ${NAMESPACE} --ignore-not-found=true

echo "✅ Undeploy completed!"

