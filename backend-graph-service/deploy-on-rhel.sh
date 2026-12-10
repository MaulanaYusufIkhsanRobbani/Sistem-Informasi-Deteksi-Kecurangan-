#!/bin/bash

# Deploy script - to be run on RHEL server
# This script loads and runs the GraphAPI container

set -e

IMAGE_FILE="graphapi-latest.tar.gz"

if [ ! -f "$IMAGE_FILE" ]; then
    echo "❌ Error: $IMAGE_FILE not found!"
    echo "Please transfer the image file first."
    exit 1
fi

echo "📦 Loading GraphAPI Docker Image..."
gunzip -c $IMAGE_FILE | docker load

echo ""
echo "🗑️  Stopping and removing old container (if exists)..."
docker stop graphapi 2>/dev/null || true
docker rm graphapi 2>/dev/null || true

echo ""
echo "🚀 Starting GraphAPI container..."
docker run -d \
    --name graphapi \
    --restart unless-stopped \
    -p 5000:5000 \
    -v /opt/graphapi/data_fds_evidence_graph_koneksi.csv:/app/data_fds_evidence_graph_koneksi.csv \
    -v /opt/graphapi/data_fds_evidence_graph_trx.csv:/app/data_fds_evidence_graph_trx.csv \
    graphapi:latest

echo ""
echo "✅ GraphAPI container started successfully!"
echo ""
echo "📊 Container status:"
docker ps | grep graphapi

echo ""
echo "📝 View logs:"
echo "   docker logs -f graphapi"
echo ""
echo "🔍 Test API:"
echo "   curl http://localhost:5000/"
echo ""
echo "💡 CSV Files are mounted from /opt/graphapi/"
echo "   To update data, just replace CSV files and restart container:"
echo "   docker restart graphapi"
echo ""
