#!/bin/bash
# Kubernetes deployment script

set -e

echo "=========================================="
echo "☸️  Jenkins Log Analyzer - Kubernetes Deploy"
echo "=========================================="

NAMESPACE="${1:-default}"

echo "📦 Deploying to namespace: ${NAMESPACE}"

# Create namespace if not exists
kubectl create namespace ${NAMESPACE} --dry-run=client -o yaml | kubectl apply -f -

# Apply Kubernetes manifests
echo "🔧 Applying Kubernetes manifests..."
kubectl apply -f k8s/pvc.yaml -n ${NAMESPACE}
kubectl apply -f k8s/configmap.yaml -n ${NAMESPACE}
kubectl apply -f k8s/deployment.yaml -n ${NAMESPACE}
kubectl apply -f k8s/service.yaml -n ${NAMESPACE}

# Wait for deployment
echo "⏳ Waiting for deployment to be ready..."
kubectl wait --for=condition=available --timeout=300s deployment/jenkins-log-analyzer -n ${NAMESPACE}

echo "✅ Deployment completed!"
echo ""
echo "📋 Deployment status:"
kubectl get deployment jenkins-log-analyzer -n ${NAMESPACE}
echo ""
echo "📋 Pods:"
kubectl get pods -l app=jenkins-log-analyzer -n ${NAMESPACE}
echo ""
echo "📋 Service:"
kubectl get svc jenkins-log-analyzer-service -n ${NAMESPACE}
echo ""
echo "🔍 To check logs:"
echo "   kubectl logs -f -l app=jenkins-log-analyzer -n ${NAMESPACE}"
echo ""
echo "🌐 To port-forward:"
echo "   kubectl port-forward svc/jenkins-log-analyzer-service 5000:80 -n ${NAMESPACE}"

