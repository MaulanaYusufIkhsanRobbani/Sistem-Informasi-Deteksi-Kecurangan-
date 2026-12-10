#!/bin/bash

# Script untuk upload file CSV ke RHEL server
# File CSV akan di-upload ke server sebelum deploy container

set -e

# Configuration
SERVER_USER="${SSH_USER:-your_username}"
SERVER_HOST="${SSH_HOST:-rhel-server}"
SERVER_PATH="${SERVER_PATH:-/opt/graphapi}"

# CSV Files
CSV_DIR="/Users/macbookpro/Desktop/8-fds/be-new-fds-graph/graphapi"
CSV_FILES=(
    "data_fds_evidence_graph_koneksi.csv"
    "data_fds_evidence_graph_trx.csv"
)

echo "🚀 Upload CSV Files to RHEL Server"
echo "=================================="
echo ""
echo "📍 Source: $CSV_DIR"
echo "🖥️  Target: $SERVER_USER@$SERVER_HOST:$SERVER_PATH"
echo ""

# Confirm before upload
read -p "Continue? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]
then
    echo "❌ Upload cancelled."
    exit 1
fi

# Create directory on server
echo "📁 Creating directory on server..."
ssh "$SERVER_USER@$SERVER_HOST" "mkdir -p $SERVER_PATH"

echo ""
echo "📦 Uploading CSV files (this may take a while)..."
echo ""

# Upload each CSV file with progress
for csv_file in "${CSV_FILES[@]}"; do
    local_file="$CSV_DIR/$csv_file"
    
    if [ -f "$local_file" ]; then
        echo "⬆️  Uploading: $csv_file"
        file_size=$(ls -lh "$local_file" | awk '{print $5}')
        echo "   Size: $file_size"
        
        # Use rsync for better progress and resume capability
        rsync -avz --progress "$local_file" "$SERVER_USER@$SERVER_HOST:$SERVER_PATH/"
        
        echo "✅ Uploaded: $csv_file"
        echo ""
    else
        echo "⚠️  Warning: File not found - $csv_file"
        echo ""
    fi
done

echo "✅ All CSV files uploaded successfully!"
echo ""
echo "📝 Next steps:"
echo "1. Build Docker image: ./build-for-rhel.sh"
echo "2. Transfer image: scp graphapi-latest.tar.gz $SERVER_USER@$SERVER_HOST:/tmp/"
echo "3. SSH to server and deploy: ssh $SERVER_USER@$SERVER_HOST"
echo ""
