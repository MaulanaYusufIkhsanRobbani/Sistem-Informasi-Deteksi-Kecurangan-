"""
graph.py — Graph query engine
Optimasi Opsi A:
  - DuckDB + Parquet menggantikan Pandas full-load (A1, A2)
  - Satu koneksi DuckDB per-request, bukan per-query (fix timeout)
  - visited set mencegah rekursi tak terbatas (A6)
  - set-based duplicate check O(1) menggantikan list O(n) (A4)
  - Tidak ada global mutable state per-request (A3)
  - CIF suspect selalu masuk nodes (fix missing nodes)
"""

import os
import json
import logging
import fcntl

import duckdb
import pandas as pd
import psycopg2

from config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Konstanta
# ---------------------------------------------------------------------------
MAX_HOP = 3
MAX_OVERALL_ITERATION = 100

# Path file data
PARQUET_KONEKSI = "data_fds_evidence_graph_koneksi.parquet"
PARQUET_TRX     = "data_fds_evidence_graph_trx.parquet"
CSV_KONEKSI     = "data_fds_evidence_graph_koneksi.csv"
CSV_TRX         = "data_fds_evidence_graph_trx.csv"

# Cache: apakah kolom cif_penerima ada di parquet trx
# Di-set sekali saat pertama kali query, tidak perlu cek ulang tiap request
_trx_has_penerima: bool | None = None


# ---------------------------------------------------------------------------
# Database connection (PostgreSQL)
# ---------------------------------------------------------------------------

def open_conn():
    """Buka koneksi PostgreSQL."""
    db_config = {
        "dbname":   settings.pg_database,
        "user":     settings.pg_user,
        "password": settings.pg_password,
        "host":     settings.pg_host,
        "port":     settings.pg_port,
    }
    return psycopg2.connect(**db_config)


# ---------------------------------------------------------------------------
# A1 + A2 — DuckDB engine & Parquet conversion
# ---------------------------------------------------------------------------

def _open_duckdb() -> duckdb.DuckDBPyConnection:
    """
    Buka koneksi DuckDB in-process.
    Dipanggil SEKALI per request, lalu di-pass ke semua helper.
    """
    return duckdb.connect(database=":memory:", read_only=False)


def _parquet_exists(path: str) -> bool:
    return os.path.exists(path) and os.path.getsize(path) > 0


def convert_csv_to_parquet(csv_path: str, parquet_path: str) -> None:
    """
    Konversi CSV ke Parquet menggunakan DuckDB.
    File Parquet ~4-5x lebih kecil dan query 10-50x lebih cepat.
    Menggunakan file lock agar aman dijalankan dari multiple workers.
    """
    lock_path = parquet_path + ".lock"
    lock_fd = None
    try:
        lock_fd = open(lock_path, "w")
        fcntl.flock(lock_fd, fcntl.LOCK_EX)  # blocking exclusive lock

        # Double-check: mungkin worker lain sudah selesai konversi saat kita tunggu
        if _parquet_exists(parquet_path):
            logger.info("Parquet sudah tersedia (dibuat worker lain): %s", parquet_path)
            return

        logger.info("Konversi %s -> %s ...", csv_path, parquet_path)
        con = _open_duckdb()
        try:
            con.execute(f"""
                COPY (
                    SELECT * FROM read_csv_auto('{csv_path}', ignore_errors=true)
                )
                TO '{parquet_path}' (FORMAT PARQUET, COMPRESSION 'SNAPPY')
            """)
            size_mb = os.path.getsize(parquet_path) / 1024 / 1024
            logger.info("Konversi selesai -> %s (%.1f MB)", parquet_path, size_mb)
        finally:
            con.close()
    finally:
        if lock_fd:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
            lock_fd.close()
        if os.path.exists(lock_path):
            try:
                os.remove(lock_path)
            except OSError:
                pass


def ensure_parquet_files() -> None:
    """
    Pastikan file Parquet tersedia.
    Dipanggil saat startup dan setelah refresh CSV.
    """
    global _trx_has_penerima
    for csv_path, parquet_path in [
        (CSV_KONEKSI, PARQUET_KONEKSI),
        (CSV_TRX,     PARQUET_TRX),
    ]:
        if not _parquet_exists(parquet_path):
            if os.path.exists(csv_path):
                convert_csv_to_parquet(csv_path, parquet_path)
            else:
                logger.warning("CSV tidak ditemukan: %s", csv_path)

    # Reset cache kolom setelah file baru tersedia
    _trx_has_penerima = None
    _init_trx_schema()


def _init_trx_schema() -> None:
    """Cek sekali apakah kolom cif_penerima ada di parquet trx."""
    global _trx_has_penerima
    if _trx_has_penerima is not None:
        return
    if not _parquet_exists(PARQUET_TRX):
        _trx_has_penerima = False
        return
    try:
        con = _open_duckdb()
        try:
            cols = {
                r[0] for r in con.execute(
                    f"SELECT name FROM parquet_schema('{PARQUET_TRX}')"
                ).fetchall()
            }
            _trx_has_penerima = "cif_penerima" in cols
            logger.info("cif_penerima tersedia di parquet trx: %s", _trx_has_penerima)
        finally:
            con.close()
    except Exception as e:
        logger.warning("Gagal cek schema parquet trx: %s", e)
        _trx_has_penerima = False


# ---------------------------------------------------------------------------
# Backward-compat stubs
# ---------------------------------------------------------------------------

def construct_koneksi_structure():
    """Stub kompatibilitas — Parquet dipakai langsung saat query."""
    ensure_parquet_files()
    return None


def construct_transaksi_structure():
    """Stub kompatibilitas — Parquet dipakai langsung saat query."""
    return None


# ---------------------------------------------------------------------------
# Query helpers — semua menerima koneksi DuckDB yang sama (satu per request)
# ---------------------------------------------------------------------------

def _query_suspect_identifiers(con: duckdb.DuckDBPyConnection, cif_suspect: str) -> dict:
    """
    Ambil semua identifier (ktp, hp, nik, no_rek_bank) milik satu CIF.
    Hanya baca baris yang match — tidak load seluruh file.
    """
    rows = con.execute(f"""
        SELECT
            COALESCE(CAST(ktp AS VARCHAR), '')         AS ktp,
            COALESCE(CAST(hp AS VARCHAR), '')          AS hp,
            COALESCE(CAST(nik AS VARCHAR), '')         AS nik,
            COALESCE(CAST(no_rek_bank AS VARCHAR), '') AS no_rek_bank
        FROM read_parquet('{PARQUET_KONEKSI}')
        WHERE CAST(cif AS VARCHAR) = ?
    """, [cif_suspect]).fetchall()

    result: dict = {"ktp": set(), "hp": set(), "nik": set(), "no_rek_bank": set()}
    for row in rows:
        for i, key in enumerate(result):
            val = str(row[i]).strip()
            if val and val not in ("", "nan", "None", "0"):
                result[key].add(val)
    return result


def _query_cifs_by_identifier(
    con: duckdb.DuckDBPyConnection,
    id_type: str,
    identifier: str,
) -> list:
    """Cari semua CIF yang memiliki identifier tertentu."""
    rows = con.execute(f"""
        SELECT DISTINCT CAST(cif AS VARCHAR) AS cif
        FROM read_parquet('{PARQUET_KONEKSI}')
        WHERE CAST({id_type} AS VARCHAR) = ?
          AND cif IS NOT NULL
    """, [identifier]).fetchall()
    return [r[0] for r in rows if r[0]]


def _query_transactions(con: duckdb.DuckDBPyConnection, cif: str) -> dict:
    """
    Ambil data transaksi untuk satu CIF.
    Menggunakan koneksi yang sama dengan caller — tidak buka koneksi baru.
    """
    penerima_col = (
        "CAST(cif_penerima AS VARCHAR) AS cif_penerima"
        if _trx_has_penerima
        else "NULL AS cif_penerima"
    )
    rows = con.execute(f"""
        SELECT
            CAST(row_number() OVER () AS VARCHAR)      AS trx,
            COALESCE(CAST(product AS VARCHAR), '')     AS product,
            COALESCE(CAST(kode_outlet AS VARCHAR), '') AS kode_outlet,
            {penerima_col}
        FROM read_parquet('{PARQUET_TRX}')
        WHERE CAST(cif AS VARCHAR) = ?
    """, [cif]).fetchall()

    result: dict = {
        "trx": [],
        "product": set(),
        "kode_outlet": set(),
        "penerima_by_trx": {},
    }
    for trx_id, product, kode_outlet, penerima in rows:
        result["trx"].append(trx_id)
        if product:
            result["product"].add(product)
        if kode_outlet:
            result["kode_outlet"].add(kode_outlet)
        if penerima and str(penerima).strip() not in ("", "nan", "None"):
            result["penerima_by_trx"].setdefault(trx_id, set()).add(str(penerima).strip())
    return result


# ---------------------------------------------------------------------------
# Pair-set helper — O(1) duplicate check (A4)
# ---------------------------------------------------------------------------

class _PairAccumulator:
    """Akumulasi pasangan unik dengan O(1) duplicate check."""

    def __init__(self):
        self._seen: set = set()
        self._items: list = []

    def add(self, triplet: tuple) -> None:
        if triplet not in self._seen:
            self._seen.add(triplet)
            self._items.append(list(triplet))

    def extend(self, triplets) -> None:
        for t in triplets:
            self.add(tuple(t))

    def to_list(self) -> list:
        return self._items


# ---------------------------------------------------------------------------
# find_transaction helpers
# ---------------------------------------------------------------------------

def _process_trx_penerima(
    trx_id: str,
    penerima_set: set,
    acc: _PairAccumulator,
) -> None:
    """Proses penerima transfer untuk satu transaksi."""
    for penerima in penerima_set:
        try:
            penerima_str = str(int(float(penerima)))
        except (ValueError, TypeError):
            penerima_str = penerima
        if penerima_str.strip() not in ("", "nan"):
            acc.add((penerima_str, trx_id, "transfer_te"))


def _process_trx_list(
    cif: str,
    trx_data: dict,
    iteration_counter: list,
    visited_trx: set,
    acc: _PairAccumulator,
) -> None:
    """Proses daftar transaksi dan penerima untuk satu CIF."""
    for trx_id in trx_data["trx"]:
        if trx_id in visited_trx:
            continue
        visited_trx.add(trx_id)
        iteration_counter[0] += 1
        if iteration_counter[0] >= MAX_OVERALL_ITERATION:
            break
        acc.add((cif, trx_id, "trx"))
        _process_trx_penerima(
            trx_id,
            trx_data["penerima_by_trx"].get(trx_id, set()),
            acc,
        )


def find_transaction(
    con: duckdb.DuckDBPyConnection,
    cif: str,
    iteration_counter: list,
    visited_trx: set,
) -> list:
    """Cari pasangan transaksi untuk satu CIF."""
    acc = _PairAccumulator()
    if iteration_counter[0] >= MAX_OVERALL_ITERATION:
        return acc.to_list()

    logger.debug("find_transaction: cif=%s", cif)
    trx_data = _query_transactions(con, cif)
    _process_trx_list(cif, trx_data, iteration_counter, visited_trx, acc)

    for product in trx_data["product"]:
        acc.add((cif, product, "product"))
    for kode in trx_data["kode_outlet"]:
        acc.add((cif, kode, "kode_outlet"))

    return acc.to_list()


# ---------------------------------------------------------------------------
# find_identifier helpers
# ---------------------------------------------------------------------------

def _format_identifier(id_type: str, identifier: str) -> str:
    """Format identifier untuk display (KTP dikonversi ke int string)."""
    if id_type == "ktp":
        try:
            return str(int(float(identifier)))
        except (ValueError, TypeError):
            pass
    return identifier


def _process_connected_cif(
    con: duckdb.DuckDBPyConnection,
    cif: str,
    str_identifier: str,
    id_type: str,
    hop: int,
    visited: set,
    iteration_counter: list,
    visited_trx: set,
    acc: _PairAccumulator,
) -> None:
    """Proses satu CIF yang terhubung: tambah pair, transaksi, dan rekursi."""
    if not cif:
        return

    acc.add((cif, str_identifier, id_type))

    trx_pairs = find_transaction(con, cif, iteration_counter, visited_trx)
    acc.extend(trx_pairs)

    if hop + 1 < MAX_HOP and iteration_counter[0] < MAX_OVERALL_ITERATION:
        recursive_pairs = _find_identifier_internal(
            con, cif,
            hop=hop + 1,
            visited=visited,
            iteration_counter=iteration_counter,
            visited_trx=visited_trx,
        )
        acc.extend(recursive_pairs)


def _process_identifier_value(
    con: duckdb.DuckDBPyConnection,
    identifier: str,
    id_type: str,
    hop: int,
    visited: set,
    iteration_counter: list,
    visited_trx: set,
    acc: _PairAccumulator,
) -> None:
    """Proses satu nilai identifier: cari CIF terhubung lalu proses tiap CIF."""
    if not identifier:
        return

    str_identifier = _format_identifier(id_type, identifier)
    connected_cifs = _query_cifs_by_identifier(con, id_type, identifier)

    for cif in connected_cifs:
        _process_connected_cif(
            con, cif, str_identifier, id_type,
            hop, visited, iteration_counter, visited_trx, acc,
        )


def _find_identifier_internal(
    con: duckdb.DuckDBPyConnection,
    pcif_suspect: str,
    hop: int,
    visited: set,
    iteration_counter: list,
    visited_trx: set,
) -> list:
    """Internal rekursi — menggunakan koneksi DuckDB yang sudah ada."""
    if pcif_suspect in visited:
        return []
    visited.add(pcif_suspect)

    if iteration_counter[0] >= MAX_OVERALL_ITERATION:
        return []

    iteration_counter[0] += 1
    logger.debug(
        "find_identifier: cif=%s, hop=%d, iter=%d",
        pcif_suspect, hop, iteration_counter[0],
    )

    acc = _PairAccumulator()
    identifiers = _query_suspect_identifiers(con, pcif_suspect)

    identifier_types = [
        ("ktp",         "KTP"),
        ("hp",          "HP"),
        ("nik",         "NIK Karyawan"),
        ("no_rek_bank", "No Rek Bank"),
    ]

    for id_type, _ in identifier_types:
        for identifier in identifiers[id_type]:
            _process_identifier_value(
                con, identifier, id_type,
                hop, visited, iteration_counter, visited_trx, acc,
            )

    return acc.to_list()


def find_identifier(
    pcif_suspect: str,
    hop: int = 0,
    _visited: set = None,
    _iteration_counter: list = None,
    _visited_trx: set = None,
) -> list:
    """
    Entry point publik — buka SATU koneksi DuckDB untuk seluruh request,
    lalu delegasikan ke _find_identifier_internal.

    Fix:
    - Satu koneksi DuckDB per request (fix timeout)
    - CIF suspect awal selalu masuk sebagai node (fix missing nodes)
    """
    if _visited is None:
        _visited = set()
    if _iteration_counter is None:
        _iteration_counter = [0]
    if _visited_trx is None:
        _visited_trx = set()

    # Pastikan schema sudah di-cache
    if _trx_has_penerima is None:
        _init_trx_schema()

    con = _open_duckdb()
    try:
        pairs = _find_identifier_internal(
            con, pcif_suspect,
            hop=hop,
            visited=_visited,
            iteration_counter=_iteration_counter,
            visited_trx=_visited_trx,
        )
    finally:
        con.close()

    return pairs


# ---------------------------------------------------------------------------
# JSON formatter
# Fix: CIF suspect selalu masuk nodes meskipun tidak ada di kolom 'from'
# ---------------------------------------------------------------------------

def json_formatter(df_return: pd.DataFrame, cif_suspect: str = None) -> str:
    return_dict: dict = {
        "responseCode": "2005313600",
        "responseDesc": "Successfully retrieved graph visualisation data",
        "data": {
            "nodes": [],
            "links": {},
        },
    }

    # Kumpulkan semua CIF yang muncul sebagai 'from'
    cif_nodes: set = set(df_return["from"].unique())

    # Pastikan CIF suspect awal selalu masuk nodes
    if cif_suspect:
        cif_nodes.add(str(cif_suspect))

    for n in sorted(cif_nodes):
        return_dict["data"]["nodes"].append(
            {"id": "customer", "label": n, "type": "customer"}
        )

    for _, rn in df_return[["to", "description"]].drop_duplicates().iterrows():
        return_dict["data"]["nodes"].append(
            {"id": rn["description"], "label": rn["to"], "type": rn["description"]}
        )

    df_unique_tos = (
        df_return[["to", "description"]]
        .drop_duplicates()
        .sort_values(by=["to", "description"])
    )

    for _, ut in df_unique_tos.iterrows():
        to_val   = ut["to"]
        desc_val = ut["description"]

        df_detail = df_return[
            (df_return["to"] == to_val) & (df_return["description"] == desc_val)
        ]
        list_detail = [
            {"id": f"cif_{dn['from']}", "cif": dn["from"], "label": dn["description"]}
            for _, dn in df_detail.iterrows()
        ]

        if desc_val not in return_dict["data"]["links"]:
            return_dict["data"]["links"][desc_val] = {}
        return_dict["data"]["links"][desc_val][to_val] = list_detail

    return json.dumps(return_dict)
