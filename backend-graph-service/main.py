"""
main.py — FastAPI application
"""

import logging
import threading
from datetime import datetime

import pandas as pd
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

import graph as g
from config import settings
from data_dumper import refresh_df_and_dump_csv

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Graph API",
    version="2.0.0",
    description="API for analyzing suspicious customers — optimized with DuckDB + Parquet",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Sesuaikan untuk production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# A3 — Thread-safe refresh lock
# Tidak ada lagi global df_koneksi / df_trx.
# Data di-query langsung dari Parquet per-request via DuckDB.
# ---------------------------------------------------------------------------
_refresh_lock = threading.RLock()
last_refresh_time: str | None = None


def _do_refresh():
    """
    Refresh CSV dari DB lalu konversi ke Parquet.
    Dibungkus lock agar tidak ada dua refresh berjalan bersamaan.
    """
    global last_refresh_time
    with _refresh_lock:
        logger.info("Memulai refresh data ...")
        try:
            refresh_df_and_dump_csv("fds_evidence_graph_koneksi")
            logger.info("CSV koneksi selesai di-dump.")

            refresh_df_and_dump_csv("fds_evidence_graph_trx")
            logger.info("CSV transaksi selesai di-dump.")

            # A2 — Konversi ulang ke Parquet setelah CSV baru tersedia
            g.convert_csv_to_parquet(g.CSV_KONEKSI, g.PARQUET_KONEKSI)
            g.convert_csv_to_parquet(g.CSV_TRX,     g.PARQUET_TRX)

            last_refresh_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            logger.info(f"Refresh selesai pada {last_refresh_time}.")
        except Exception as e:
            logger.error(f"Refresh gagal: {e}", exc_info=True)


# ---------------------------------------------------------------------------
# Startup — pastikan Parquet tersedia sebelum menerima request
# ---------------------------------------------------------------------------
@app.on_event("startup")
def on_startup():
    logger.info("Startup: memastikan file Parquet tersedia ...")
    g.ensure_parquet_files()
    logger.info("Startup selesai. Siap menerima request.")


# ---------------------------------------------------------------------------
# Scheduler — refresh harian jam 08:00 WIB
# ---------------------------------------------------------------------------
from apscheduler.schedulers.background import BackgroundScheduler

scheduler = BackgroundScheduler()
scheduler.add_job(
    _do_refresh,
    "cron",
    hour=8,
    minute=0,
    timezone="Asia/Jakarta",
)
scheduler.start()

# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/")
def home():
    return {"status": "Graph API is running", "version": "2.0.0"}


@app.get("/scheduler_info")
def scheduler_info():
    job = scheduler.get_jobs()[0] if scheduler.get_jobs() else None
    next_run = str(job.next_run_time) if job else None
    return {
        "last_refresh": last_refresh_time or "Belum pernah dijalankan sejak startup",
        "next_refresh": next_run,
        "schedule": "Setiap hari jam 08:00 WIB",
    }


@app.get("/get_network_graph")
def get_network_graph(cif_suspect: str = None):
    if not cif_suspect:
        return JSONResponse(
            status_code=400,
            content={"success": False, "error": "Missing cif_suspect parameter"},
        )

    try:
        # A1/A3 — tidak ada global DataFrame, query langsung ke Parquet
        pair_data = g.find_identifier(cif_suspect, hop=0)

        if not pair_data:
            return JSONResponse(
                content={
                    "success": False,
                    "data": {
                        "nodes": [
                            {"id": "customer", "label": cif_suspect, "type": "customer"}
                        ],
                        "links": {},
                    },
                    "message": "CIF tidak ditemukan",
                }
            )

        df_return = pd.DataFrame(pair_data, columns=["from", "to", "description"])
        return_json = g.json_formatter(df_return, cif_suspect=cif_suspect)
        return Response(content=return_json, media_type="application/json")

    except Exception as e:
        logger.error(f"Error processing graph untuk cif={cif_suspect}: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"success": False, "error": "Processing failed"},
        )


@app.get("/refresh_now")
def refresh_now():
    """Trigger manual refresh (untuk testing / kebutuhan darurat)."""
    try:
        _do_refresh()
        return {"success": True, "message": f"Refresh selesai pada {last_refresh_time}"}
    except Exception as e:
        logger.error(f"Manual refresh gagal: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"success": False, "error": str(e)},
        )


@app.get("/refresh_df/{table_name}")
def refresh_df(table_name: str):
    """Dump satu tabel dari DB ke CSV (legacy endpoint)."""
    # Whitelist statis — path & nama tabel tidak pernah berasal dari input user
    ALLOWED_TABLE_FILES: dict = {
        "fds_evidence_graph_koneksi": g.CSV_KONEKSI,
        "fds_evidence_graph_trx":     g.CSV_TRX,
    }
    if table_name not in ALLOWED_TABLE_FILES:
        return JSONResponse(
            status_code=400,
            content={"success": False, "error": "Table name tidak diizinkan"},
        )

    # Nama file dan query diambil dari whitelist, bukan dari input user
    safe_file_name  = ALLOWED_TABLE_FILES[table_name]
    safe_table_name = table_name  # sudah divalidasi via whitelist

    try:
        conn = g.open_conn()
        cursor = conn.cursor()
        with open(safe_file_name, "w") as f:
            cursor.copy_expert(
                f"COPY {safe_table_name} TO STDOUT WITH CSV HEADER", f
            )
        conn.close()
        return {"success": True, "file": safe_file_name}
    except Exception as e:
        logger.error("refresh_df gagal: %s", e, exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"success": False, "error": "Dump gagal"},
        )
