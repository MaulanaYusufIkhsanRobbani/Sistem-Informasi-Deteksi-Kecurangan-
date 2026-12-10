# 📊 GraphAPI - FDS Network Graph Service

> **Fraud Detection System (FDS) Network Graph API** - Menganalisis koneksi antar CIF untuk fraud detection menggunakan Flask dan Docker/Podman

---

## 📖 Table of Contents

- [Overview](#overview)
- [Quick Start](#-quick-start)
- [API Endpoints](#-api-endpoints)
- [Deployment](#-deployment)
  - [Docker (Mac → RHEL)](#docker-deployment)
  - [Podman (RHEL)](#podman-deployment)
- [CSV Data Upload](#-csv-data-upload)
- [Configuration](#%EF%B8%8F-configuration)
- [Monitoring & Logs](#-monitoring--logs)
- [Troubleshooting](#-troubleshooting)
- [File Structure](#-file-structure)

---

## Overview

GraphAPI adalah service untuk menganalisis network graph dari data FDS. Service ini:
- Membaca data koneksi dan transaksi dari file CSV
- Menggunakan NetworkX untuk graph analysis
- Menyediakan REST API via Flask
- Support deployment dengan Docker atau Podman

**Platform**: macOS (build) → RHEL Server (deploy)

---

## 🚀 Quick Start

### Prerequisites

**Local (Mac):**
- Docker Desktop installed
- Network access ke RHEL server

**RHEL Server:**
- Docker atau Podman installed
- Port 5000 available

**Memasukan kata kunci pada variabel pg_password:**
- Pada file docker-compose.yaml, pg_password diinisiasi dengan kata kunci 'docker'

### 1️⃣ Upload CSV ke Server (Pertama Kali)

```bash
cd /path/to/graphapi

# Buat directory di server
ssh user@rhel-server 'mkdir -p /opt/graphapi'

# Upload CSV files
rsync -avz --progress *.csv user@rhel-server:/opt/graphapi/
```

### 2️⃣ Build Docker Image (di Local Mac)

```bash
# Build untuk RHEL (linux/amd64)
docker build --platform linux/amd64 -t graphapi:latest .

# Export image
docker save graphapi:latest | gzip > graphapi-latest.tar.gz

# Transfer ke server
scp graphapi-latest.tar.gz user@rhel-server:/tmp/
```

### 3️⃣ Deploy di RHEL Server

```bash
ssh user@rhel-server

# Load image
gunzip -c /tmp/graphapi-latest.tar.gz | docker load

# Run container dengan volume mount
docker run -d --name graphapi --restart unless-stopped -p 5000:5000 \
    -v /opt/graphapi/data_fds_evidence_graph_koneksi.csv:/app/data_fds_evidence_graph_koneksi.csv \
    -v /opt/graphapi/data_fds_evidence_graph_trx.csv:/app/data_fds_evidence_graph_trx.csv \
    graphapi:latest

# Test
curl http://localhost:5000/
```

---

## 🌐 API Endpoints

| Endpoint | Method | Description | Example |
|----------|--------|-------------|---------|
| `/` | GET | Health check | `curl http://localhost:5000/` |
| `/get_network_graph` | GET | Get network graph for CIF | `curl "http://localhost:5000/get_network_graph?cif_suspect=12345"` |
| `/refresh_df` | GET | Refresh dataframes from CSV | `curl http://localhost:5000/refresh_df` |

---

## 🚢 Deployment

### Docker Deployment

#### Build Options

```bash
# Option 1: Using Script (Recommended)
./build-for-rhel.sh

# Option 2: Manual Build
docker build --platform linux/amd64 -t graphapi:latest .

# Option 3: Docker Compose
docker-compose build
```

#### Export & Transfer

```bash
# Save ke file (compressed)
docker save graphapi:latest | gzip > graphapi-latest.tar.gz

# Transfer ke server
scp graphapi-latest.tar.gz user@rhel-server:/tmp/

# Atau dengan rsync
rsync -avz --progress graphapi-latest.tar.gz user@rhel-server:/tmp/
```

#### Deploy di Server

```bash
# Using deploy script
scp deploy-on-rhel.sh user@rhel-server:/tmp/
ssh user@rhel-server 'chmod +x /tmp/deploy-on-rhel.sh && /tmp/deploy-on-rhel.sh'

# Atau manual
ssh user@rhel-server
gunzip -c /tmp/graphapi-latest.tar.gz | docker load
docker run -d --name graphapi --restart unless-stopped -p 5000:5000 \
    -e DB_NAME=analytic-dev \
    -e DB_USER=postgres \
    -e DB_PASSWORD=docker \
    -e DB_HOST=10.251.4.79 \
    -e DB_PORT=8432 \
    graphapi:latest
```

---

### Podman Deployment

#### Build & Push to Artifactory

```bash
# Build untuk Artifactory
docker build --platform linux/amd64 \
  -t artifactory.co.id:5443/big-data/fds-graph:latest .

# Login & Push
docker login artifactory.co.id:5443
docker push artifactory.co.id:5443/big-data/fds-graph:latest
```

#### Run dengan Podman (RHEL Server)

```bash
# Pull dari Artifactory
podman pull artifactory.co.id:5443/big-data/fds-graph:latest

# Run container dengan volume mounts
podman run -d \
  --name graphapi \
  --platform linux/amd64 \
  -p 5000:5000 \
  -e FLASK_APP=main.py \
  -e PYTHONUNBUFFERED=1 \
  -e DB_NAME=analytic-dev \
  -e DB_USER=postgres \
  -e DB_PASSWORD=docker \
  -e DB_HOST=10.251.4.79 \
  -e DB_PORT=8432 \
  -v ./data_fds_evidence_graph_koneksi.csv:/app/data_fds_evidence_graph_koneksi.csv:z \
  -v ./data_fds_evidence_graph_trx.csv:/app/data_fds_evidence_graph_trx.csv:z \
  -v ./graph.py:/app/graph.py:z \
  --restart unless-stopped \
  artifactory.co.id:5443/big-data/fds-graph:latest
```

> **Note**: `:z` flag untuk SELinux compatibility di RHEL

---

## 📤 CSV Data Upload

**Files Required:**
- `data_fds_evidence_graph_koneksi.csv` (~46 MB)
- `data_fds_evidence_graph_trx.csv` (~678 MB)

### Method 1: RSYNC (Recommended)

```bash
# Bisa resume jika terputus, show progress
rsync -avz --progress *.csv user@rhel-server:/opt/graphapi/
```

### Method 2: SCP (Simple)

```bash
scp data_fds_evidence_graph_koneksi.csv user@rhel-server:/opt/graphapi/
scp data_fds_evidence_graph_trx.csv user@rhel-server:/opt/graphapi/
```

### Method 3: Compress & Upload (Fastest)

```bash
# Compress
tar -czf csv-data.tar.gz *.csv

# Upload
scp csv-data.tar.gz user@rhel-server:/tmp/

# Extract di server
ssh user@rhel-server 'mkdir -p /opt/graphapi && cd /opt/graphapi && tar -xzf /tmp/csv-data.tar.gz'
```

### Verify Upload

```bash
ssh user@rhel-server 'ls -lh /opt/graphapi/'
```

---

## ⚙️ Configuration

### Environment Variables

```yaml
environment:
  - FLASK_APP=main.py
  - PYTHONUNBUFFERED=1
  - DB_NAME=analytic-dev
  - DB_USER=postgres
  - DB_PASSWORD=docker
  - DB_HOST=10.251.4.79
  - DB_PORT=8432
```

### Network Mode

```yaml
network_mode: bridge  # Bisa diakses dari luar
```

---

## 🔍 Monitoring & Logs

```bash
# View logs
docker logs -f graphapi
# atau
podman logs -f graphapi

# Container status
docker ps | grep graphapi

# Resource usage
docker stats graphapi

# Health check
docker inspect graphapi | grep -A 10 Health
```

---

## 🔄 Update Process

### Update Data (CSV)

```bash
# 1. Upload CSV baru ke server
rsync -avz --progress data_fds_evidence_graph_trx.csv user@rhel-server:/opt/graphapi/

# 2. Restart container atau trigger refresh
docker restart graphapi
# atau
curl http://server-ip:5000/refresh_df
```

> **Note**: Tidak perlu rebuild Docker image! CSV di-mount sebagai volume.

### Update Application Code

```bash
# 1. Rebuild image
./build-for-rhel.sh
docker save graphapi:latest | gzip > graphapi-latest.tar.gz

# 2. Upload & deploy
scp graphapi-latest.tar.gz user@rhel-server:/tmp/
ssh user@rhel-server 'cd /tmp && ./deploy-on-rhel.sh'
```

---

## 🐛 Troubleshooting

### Container tidak bisa diakses dari luar

```bash
# Check & buka firewall
sudo firewall-cmd --list-ports
sudo firewall-cmd --permanent --add-port=5000/tcp
sudo firewall-cmd --reload
```

### CSV file not found

```bash
# Verify files exist
ssh user@rhel-server 'ls -lh /opt/graphapi/'

# Check container mounts
docker inspect graphapi | grep -A 20 Mounts
```

### Permission denied (Podman/SELinux)

```bash
# Option 1: Add :z flag to volumes
-v ./file.csv:/app/file.csv:z

# Option 2: Disable SELinux temporarily
sudo setenforce 0

# Option 3: Fix host permissions
chmod 666 data_fds_evidence_graph_koneksi.csv
chmod 666 data_fds_evidence_graph_trx.csv
chmod 644 graph.py
```

### Port sudah digunakan

```bash
# Cek & gunakan port lain
sudo lsof -i :5000
docker run -d --name graphapi -p 5001:5000 graphapi:latest
```

### Container shell access

```bash
docker exec -it graphapi /bin/bash
# atau
podman exec -it graphapi /bin/bash
```

---

## 📁 File Structure

```
graphapi/
├── 📄 Dockerfile              # Docker image definition
├── 📄 docker-compose.yml      # Docker Compose config
├── 📄 requirements.txt        # Python dependencies
│
├── 🐍 main.py                 # Flask application
├── 🐍 graph.py                # Graph analysis logic
│
├── 📊 data_fds_evidence_graph_koneksi.csv  # Connection data (~46 MB)
├── 📊 data_fds_evidence_graph_trx.csv      # Transaction data (~678 MB)
│
├── 📜 build-for-rhel.sh       # Build script untuk RHEL
├── 📜 build-and-push.sh       # Build & push to Artifactory
├── 📜 deploy-on-rhel.sh       # Deploy script for server
├── 📜 upload-csv-to-server.sh # Upload CSV script
└── 📜 upload-commands.sh      # Upload commands reference
```

---

## ✅ Deployment Checklist

- [ ] Upload CSV files ke `/opt/graphapi/` di server
- [ ] Build Docker image dengan `--platform linux/amd64`
- [ ] Export image ke tar.gz
- [ ] Transfer image ke server
- [ ] Load image di server
- [ ] Run container dengan volume mounts
- [ ] Verify container running: `docker ps`
- [ ] Test health endpoint: `curl http://localhost:5000/`
- [ ] Test API dengan sample CIF
- [ ] Setup firewall untuk port 5000
- [ ] Verify accessible dari network lain

---

**Last Updated**: 2025-12-10  
**Platform**: macOS → RHEL (linux/amd64)  
**Docker Version**: 20.10+
