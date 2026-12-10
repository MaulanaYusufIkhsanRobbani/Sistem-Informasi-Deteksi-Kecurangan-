# 📤 Upload CSV Files ke RHEL Server

## 📊 File CSV yang Perlu Di-upload

1. **data_fds_evidence_graph_koneksi.csv** (~46 MB)
2. **data_fds_evidence_graph_trx.csv** (~678 MB)

**Total Size**: ~724 MB

---

## 🚀 Method 1: RSYNC (Recommended)

### Keuntungan:
- ✅ Bisa resume jika terputus
- ✅ Show progress bar
- ✅ Faster transfer dengan compression
- ✅ Hanya upload file yang berubah

### Commands:

```bash
cd /Users/macbookpro/Desktop/8-fds/be-new-fds-graph/graphapi

# 1. Buat directory di server
ssh user@rhel-server 'mkdir -p /opt/graphapi'

# 2. Upload kedua file CSV sekaligus
rsync -avz --progress *.csv user@rhel-server:/opt/graphapi/

# Atau satu per satu:
rsync -avz --progress data_fds_evidence_graph_koneksi.csv user@rhel-server:/opt/graphapi/
rsync -avz --progress data_fds_evidence_graph_trx.csv user@rhel-server:/opt/graphapi/
```

### Jika menggunakan SSH Config:

Lihat file `~/.ssh/config`, jika ada entry untuk server, misalnya:

```
Host rhel-prod
    HostName 10.251.4.79
    User youruser
    Port 22
```

Maka bisa langsung:

```bash
rsync -avz --progress *.csv rhel-prod:/opt/graphapi/
```

---

## 🚀 Method 2: SCP (Simple)

### Keuntungan:
- ✅ Simple, built-in
- ✅ Tidak perlu install tool tambahan

### Kekurangan:
- ❌ Tidak bisa resume
- ❌ Tidak ada progress bar

### Commands:

```bash
cd /Users/macbookpro/Desktop/8-fds/be-new-fds-graph/graphapi

# Upload file koneksi
scp data_fds_evidence_graph_koneksi.csv user@rhel-server:/opt/graphapi/

# Upload file transaksi (ini akan lama ~10-30 menit tergantung bandwidth)
scp data_fds_evidence_graph_trx.csv user@rhel-server:/opt/graphapi/
```

---

## 🚀 Method 3: Compress & Upload (Fastest)

### Keuntungan:
- ✅ Upload size lebih kecil
- ✅ Lebih cepat jika bandwidth terbatas

### Commands:

```bash
cd /Users/macbookpro/Desktop/8-fds/be-new-fds-graph/graphapi

# 1. Compress CSV files
tar -czf csv-data.tar.gz *.csv
echo "Compressed file size:"
ls -lh csv-data.tar.gz

# 2. Upload compressed file
scp csv-data.tar.gz user@rhel-server:/tmp/

# 3. Di server, extract
ssh user@rhel-server 'mkdir -p /opt/graphapi && cd /opt/graphapi && tar -xzf /tmp/csv-data.tar.gz && rm /tmp/csv-data.tar.gz'

# 4. Verify
ssh user@rhel-server 'ls -lh /opt/graphapi/'
```

---

## 🚀 Method 4: Using Script (Automated)

```bash
cd /Users/macbookpro/Desktop/8-fds/be-new-fds-graph/graphapi

# Edit variables di script sesuai server Anda
export SSH_USER="your_username"
export SSH_HOST="rhel-server-ip"
export SERVER_PATH="/opt/graphapi"

# Run upload script
./upload-csv-to-server.sh
```

---

## ✅ Verification

Setelah upload, verify bahwa file sudah ada di server:

```bash
# Check files exist
ssh user@rhel-server 'ls -lh /opt/graphapi/'

# Check file size
ssh user@rhel-server 'du -sh /opt/graphapi/*'

# Count lines untuk verify integrity
ssh user@rhel-server 'wc -l /opt/graphapi/*.csv'
```

Expected output:
```
46M  data_fds_evidence_graph_koneksi.csv
678M data_fds_evidence_graph_trx.csv
```

---

## 🔧 Troubleshooting

### Permission Denied

```bash
# Di server, fix permissions
ssh user@rhel-server 'sudo chown -R $(whoami):$(whoami) /opt/graphapi'
```

### Connection Timeout

```bash
# Increase timeout
rsync -avz --progress --timeout=300 *.csv user@rhel-server:/opt/graphapi/
```

### Resume Interrupted Transfer

```bash
# Rsync automatically resumes, just run the same command again
rsync -avz --progress *.csv user@rhel-server:/opt/graphapi/
```

### Check SSH Connection First

```bash
# Test SSH connection
ssh user@rhel-server 'echo "Connection OK"'
```

---

## 📋 Complete Workflow

### Step-by-Step dari Local ke Server:

```bash
# 1. Go to directory
cd /Users/macbookpro/Desktop/8-fds/be-new-fds-graph/graphapi

# 2. Test SSH connection
ssh user@rhel-server 'echo "SSH OK"'

# 3. Create directory on server
ssh user@rhel-server 'mkdir -p /opt/graphapi'

# 4. Upload CSV files
rsync -avz --progress \
    data_fds_evidence_graph_koneksi.csv \
    data_fds_evidence_graph_trx.csv \
    user@rhel-server:/opt/graphapi/

# 5. Verify upload
ssh user@rhel-server 'ls -lh /opt/graphapi/'

# 6. Build Docker image
./build-for-rhel.sh

# 7. Save Docker image
docker save graphapi:latest | gzip > graphapi-latest.tar.gz

# 8. Upload Docker image
scp graphapi-latest.tar.gz user@rhel-server:/tmp/

# 9. Deploy on server
ssh user@rhel-server
cd /tmp
gunzip -c graphapi-latest.tar.gz | docker load
docker run -d --name graphapi --restart unless-stopped -p 5000:5000 \
    -v /opt/graphapi/data_fds_evidence_graph_koneksi.csv:/app/data_fds_evidence_graph_koneksi.csv \
    -v /opt/graphapi/data_fds_evidence_graph_trx.csv:/app/data_fds_evidence_graph_trx.csv \
    graphapi:latest

# 10. Test API
curl http://localhost:5000/
```

---

## ⏱️ Estimated Upload Time

Assuming 10 Mbps upload speed:

| Method | File | Size | Est. Time |
|--------|------|------|-----------|
| SCP | koneksi | 46 MB | ~37 seconds |
| SCP | transaksi | 678 MB | ~9 minutes |
| RSYNC (compressed) | koneksi | 46 MB | ~25 seconds |
| RSYNC (compressed) | transaksi | 678 MB | ~6 minutes |
| Compressed TAR | both | ~200 MB | ~3 minutes |

**Total time**: 3-10 minutes depending on method and bandwidth.

---

## 💡 Tips

1. **Use rsync** - Bisa resume jika koneksi terputus
2. **Upload di off-peak hours** - Bandwidth lebih cepat
3. **Compress first** jika bandwidth sangat terbatas
4. **Keep original files** - Jangan delete setelah upload, backup!
5. **Verify checksums** - Untuk data integrity:

```bash
# Local
md5 data_fds_evidence_graph_trx.csv

# Server
ssh user@rhel-server 'md5sum /opt/graphapi/data_fds_evidence_graph_trx.csv'
```
