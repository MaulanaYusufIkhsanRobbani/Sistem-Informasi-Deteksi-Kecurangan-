#!/bin/bash

# Build and Push to Artifactory
# For Company RHEL Server with Podman

set -e

REGISTRY="artifactory.co.id:5443"
IMAGE_NAME="big-data/fds-graph"
FULL_IMAGE="$REGISTRY/$IMAGE_NAME"

echo "🐳 Building GraphAPI for Artifactory"
echo "===================================="
echo ""
echo "Registry: $REGISTRY"
echo "Image: $IMAGE_NAME"
echo "Full tag: $FULL_IMAGE"
echo ""

# Build image
echo "🔨 Building Docker image..."
docker build --platform linux/amd64 -t "$FULL_IMAGE:latest" .

echo ""
echo "✅ Build completed!"
echo ""

# Tag with version (optional)
VERSION=$(date +%Y%m%d-%H%M%S)
docker tag "$FULL_IMAGE:latest" "$FULL_IMAGE:$VERSION"

echo "📦 Tagged images:"
docker images | grep fds-graph

echo ""
echo "🚀 Ready to push to Artifactory!"
echo ""
echo "To push:"
echo "  docker push $FULL_IMAGE:latest"
echo "  docker push $FULL_IMAGE:$VERSION"
echo ""
echo "Or run on server with Podman:"
echo "  podman run -d \\"
echo "    --name graphapi \\"
echo "    --platform linux/amd64 \\"
echo "    -p 5000:5000 \\"
echo "    -v ./data_fds_evidence_graph_koneksi.csv:/app/data_fds_evidence_graph_koneksi.csv:z \\"
echo "    -v ./data_fds_evidence_graph_trx.csv:/app/data_fds_evidence_graph_trx.csv:z \\"
echo "    -v ./graph.py:/app/graph.py:z \\"
echo "    --restart unless-stopped \\"
echo "    $FULL_IMAGE:latest"
echo ""

# Ask if user wants to push
read -p "Push to Artifactory now? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]
then
    echo "📤 Pushing to Artifactory..."
    docker push "$FULL_IMAGE:latest"
    docker push "$FULL_IMAGE:$VERSION"
    echo ""
    echo "✅ Images pushed successfully!"
else
    echo "⏭️  Skipping push. You can push manually later."
fi

echo ""
echo "Done! 🎉"
