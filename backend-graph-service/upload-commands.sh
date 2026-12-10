#!/bin/bash

# Quick upload script dengan perintah manual
# Untuk upload file CSV yang besar ke server RHEL

# ============================================
# CARA 1: Menggunakan SCP (Simple, tapi lambat)
# ============================================

echo "📋 CARA 1: Upload dengan SCP"
echo "================================"
echo ""
echo "# Upload file koneksi (46MB)"
echo "scp data_fds_evidence_graph_koneksi.csv user@rhel-server:/opt/graphapi/"
echo ""
echo "# Upload file transaksi (678MB)"  
echo "scp data_fds_evidence_graph_trx.csv user@rhel-server:/opt/graphapi/"
echo ""

# ============================================
# CARA 2: Menggunakan RSYNC (Recommended - bisa resume)
# ============================================

echo "📋 CARA 2: Upload dengan RSYNC (Recommended)"
echo "============================================="
echo ""
echo "# Upload kedua file sekaligus dengan progress"
echo "rsync -avz --progress *.csv user@rhel-server:/opt/graphapi/"
echo ""
echo "# Atau satu per satu:"
echo "rsync -avz --progress data_fds_evidence_graph_koneksi.csv user@rhel-server:/opt/graphapi/"
echo "rsync -avz --progress data_fds_evidence_graph_trx.csv user@rhel-server:/opt/graphapi/"
echo ""

# ============================================
# CARA 3: SSH dengan Custom Port
# ============================================

echo "📋 CARA 3: Jika menggunakan custom SSH port"
echo "=============================================="
echo ""
echo "# SCP dengan port custom"
echo "scp -P 2222 data_fds_evidence_graph_koneksi.csv user@rhel-server:/opt/graphapi/"
echo ""
echo "# RSYNC dengan port custom"
echo "rsync -avz --progress -e 'ssh -p 2222' *.csv user@rhel-server:/opt/graphapi/"
echo ""

# ============================================
# CARA 4: Compress dulu sebelum upload
# ============================================

echo "📋 CARA 4: Compress dulu untuk upload lebih cepat"
echo "=================================================="
echo ""
echo "# Compress dulu"
echo "tar -czf csv-data.tar.gz *.csv"
echo ""
echo "# Upload file compressed"
echo "scp csv-data.tar.gz user@rhel-server:/tmp/"
echo ""
echo "# Di server, extract"
echo "ssh user@rhel-server 'cd /opt/graphapi && tar -xzf /tmp/csv-data.tar.gz'"
echo ""

# ============================================
# TEMPLATE UNTUK COPY-PASTE
# ============================================

echo "📋 QUICK COPY-PASTE COMMAND"
echo "============================"
echo ""
echo "# 1. Buat directory di server"
echo "ssh user@rhel-server 'mkdir -p /opt/graphapi'"
echo ""
echo "# 2. Upload dengan rsync (replace 'user' dan 'rhel-server')"
echo "cd /Users/macbookpro/Desktop/8-fds/be-new-fds-graph/graphapi"
echo "rsync -avz --progress data_fds_evidence_graph_koneksi.csv user@rhel-server:/opt/graphapi/"
echo "rsync -avz --progress data_fds_evidence_graph_trx.csv user@rhel-server:/opt/graphapi/"
echo ""
echo "# 3. Verify di server"
echo "ssh user@rhel-server 'ls -lh /opt/graphapi/'"
echo ""
