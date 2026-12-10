#!/bin/bash

# Build script untuk RHEL Server
# Platform: linux/amd64

set -e

echo "🐳 Building GraphAPI Docker Image for RHEL Server..."
echo "Platform: linux/amd64"
echo ""

# Build image
docker build --platform linux/amd64 -t graphapi:latest .

echo ""
echo "✅ Build completed successfully!"
echo ""
echo "📦 Next steps:"
echo ""
echo "1️⃣  Save image to file:"
echo "   docker save graphapi:latest | gzip > graphapi-latest.tar.gz"
echo ""
echo "2️⃣  Transfer to server:"
echo "   scp graphapi-latest.tar.gz user@server:/path/to/destination/"
echo ""
echo "3️⃣  On RHEL server, load image:"
echo "   gunzip -c graphapi-latest.tar.gz | docker load"
echo ""
echo "4️⃣  Run container on server:"
echo "   docker run -d --name graphapi -p 5000:5000 graphapi:latest"
echo ""


scp *.csv Sparkstream@10.253.11.194:/home/Sparkstream/new-fds/fds-graph