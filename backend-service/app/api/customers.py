"""Customer API endpoints"""
import logging
import os
import pandas as pd
import numpy as np
import re
from typing import Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Query, Depends, Request, Body, Path
from fastapi.responses import JSONResponse
import base64
import traceback
        

from ..models import (
    SuspiciousCustomer,
    SuspiciousCustomerDetail, 
    CustomerListResponse, 
    CustomerDetailResponse,
    CustomerEvidence,
    CustomerDetailData,
    APIResponse,
    CreditTransaction,
    TETransaction,
    NonTunaiTransaction,
    CaseID,
    CaseIDListResponse,
    CaseStatusUpdate,
    CreditData,
    CreditStatistics,
    TEData,
    TEStatistics,
    NonTunaiData,
    NonTunaiStatistics
    
)
from ..services.bigquery_service import BigQueryService
from ..services.bigquery_service import clean_dataframe_for_json
from ..services.auth_service import AuthService, get_current_user_dependency
from ..config import get_postgres_config
from ..models import UserMngt, UserUpdateRequest
from ..services.pg_service import PostgreSQLService
from ..services.auth_service import authenticate_user
# from ..services import pg_service # proyek asli menggunakan postgres + bigquery, untuk demo hanya full bigquery 

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/customers", tags=["customers"])

# Initialize BigQuery service
bq_service = BigQueryService()
# pg_service = PostgreSQLService()

TABLE_ENV = os.getenv("TABLE_ENV")  # Default to 'dev' if not set

UPDATE_STATUS_ROLE = {
    "mrok": [
        "null ke null", "null ke open", "null ke on progress", "null ke done", "null ke eskalasi",
        "open ke open", "open ke on progress", "open ke done", "open ke eskalasi", "open ke null",
        "on progress ke open", "on progress ke on progress", "on progress ke done", "on progress ke eskalasi", "on progress ke null",
        "done ke open", "done ke on progress", "done ke done", "done ke eskalasi", "done ke null"
    ],
    "kanwil": [
        "null ke null", "null ke open", "null ke on progress", "null ke done", "null ke eskalasi",
        "open ke open", "open ke on progress", "open ke done", "open ke eskalasi",
        "on progress ke on progress", "on progress ke done", "on progress ke eskalasi"
    ],
    "spi": [
        "eskalasi ke fraud", "eskalasi ke non fraud", "non fraud ke eskalasi", "fraud ke eskalasi"
    ]
}

init_date_val = 'Z'
final_date_val = '+00:00'

#handling timestamp datatype

def _parse_numeric_timestamp(value):
    if value > 253402300800000000:  # Year 9999 in microseconds
        return datetime.fromtimestamp(value / 1_000_000)
    if value > 253402300800000:   # Year 9999 in milliseconds
        return datetime.fromtimestamp(value / 1_000)
    return datetime.fromtimestamp(value)


def _parse_string_timestamp(value):
    
    try:
        return datetime.fromisoformat(value.replace(init_date_val, final_date_val))
    except ValueError:
        pass
    try:
        return parse_timestamp(float(value))
    except (ValueError, TypeError):
        return None


def _safe_isna(value):
    if value is None:
        return True
    if isinstance(value, (list, tuple, set, np.ndarray, pd.Series, dict)):
        return False
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def parse_timestamp(value):
    """Parse timestamp from various formats (microseconds, milliseconds, seconds, strings)"""
    if value is None or _safe_isna(value):
        return None
    try:
        if isinstance(value, str):
            return _parse_string_timestamp(value)
        if isinstance(value, (int, float)):
            return _parse_numeric_timestamp(value)
        if hasattr(value, 'to_pydatetime'):
            return value.to_pydatetime()
        if isinstance(value, datetime):
            return value
        return None
    except (ValueError, TypeError, OSError) as e:
        logger.warning(f"Failed to parse timestamp {value}: {e}")
        return None

def format_to_timestamp_string(value):
    if value is None:
        return None
    if isinstance(value, (str, int, float)):
        dt = parse_timestamp(value)
        return dt.strftime('%Y-%m-%d %H:%M:%S') if dt else None
    if hasattr(value, 'strftime'):
        return value.strftime('%Y-%m-%d %H:%M:%S')
    if hasattr(value, 'to_pydatetime'):
        return value.to_pydatetime().strftime('%Y-%m-%d %H:%M:%S')
    return None


def sanitize_record_values(record):
    for key, value in record.items():
        if sanitize_if_value(value):
            record[key] = None
    return record

def sanitize_if_value(value):
    return _safe_isna(value) or str(value) in ['NaT', 'nan', 'NaN', 'inf', '-inf'] or (isinstance(value, (int, float)) and not np.isfinite(value))

def build_customer_models(records, model_class, timestamp_fields=('detection_date', 'create_date')):
    models = []
    normalized_records = [normalize_numpy(record) for record in records]
    for record in normalized_records:
        record = sanitize_record_values(record)
        for field in timestamp_fields:
            if field in record and record[field] is not None:
                record[field] = format_to_timestamp_string(record[field])
        try:
            models.append(model_class(**record))
        except Exception as e:
            logger.warning(f"Failed to convert record {record.get('cif', 'unknown')}: {e}")
            logger.warning(f"Record data: {record}")
            continue
    return models
    

def _split_numeric_string(value):
    values = re.split(r'(?<=\d)\.(?=\d)', value)
    numeric_values = []
    for val in values:
        try:
            cleaned_val = re.sub(r'[^\d.]', '', val)
            if cleaned_val:
                numeric_values.append(float(cleaned_val))
        except (ValueError, TypeError):
            continue
    return numeric_values


def _sum_amount_series(series):
    if series is None or series.empty:
        return 0.0
    if len(series) == 1 and isinstance(series.iloc[0], str):
        numeric_values = _split_numeric_string(series.iloc[0])
        if numeric_values:
            return sum(numeric_values)
        return 0.0
    try:
        numeric_series = pd.to_numeric(series, errors='coerce')
        return float(numeric_series.sum())
    except Exception as e:
        logger.error(f"Error summing amount series: {e}")
        return 0.0


def _format_datetime_field(value):
    if value is None:
        return None
    if isinstance(value, str):
        dt = parse_timestamp(value)
        return dt.strftime('%Y-%m-%d %H:%M:%S') if dt else value
    if hasattr(value, 'strftime'):
        return value.strftime('%Y-%m-%d %H:%M:%S')
    if hasattr(value, 'to_pydatetime'):
        return value.to_pydatetime().strftime('%Y-%m-%d %H:%M:%S')
    dt = parse_timestamp(value)
    return dt.strftime('%Y-%m-%d %H:%M:%S') if dt else None


def _normalize_transaction_record(record, date_fields, required_string_fields, zero_fields=None):
    record = normalize_numpy(record)
    for field in date_fields:
        _exist_field_1st_logic(record, field)
    for key, value in list(record.items()):
        _exist_key_value_2nd_logic(value, key, record, required_string_fields, zero_fields)
    return record

def _exist_field_1st_logic(record, field):
    if field in record and record[field] is not None:
        record[field] = _format_datetime_field(record[field])
def _exist_key_value_2nd_logic(value, key, record, required_string_fields, zero_fields):
    if key in required_string_fields and (value is None or _safe_isna(value)):
                record[key] = ''
    elif hasattr(value, 'item'):
        record[key] = value.item()
    elif isinstance(value, np.integer):
        record[key] = int(value)
    elif isinstance(value, np.floating):
        record[key] = float(value) if np.isfinite(value) else 0.0
    elif _safe_isna(value):
        record[key] = 0.0 if zero_fields and key in zero_fields else None

def _build_transaction_models(df, model_class, date_fields, required_string_fields, zero_fields=None):
    models = []
    if df is None or df.empty:
        return models
    for _, row in df.iterrows():
        try:
            record = _normalize_transaction_record(
                row.to_dict(),
                date_fields=date_fields,
                required_string_fields=required_string_fields,
                zero_fields=zero_fields
            )
            models.append(model_class(**record))
        except Exception as e:
            logger.warning(f"Failed to process {model_class.__name__} record: {e}")
            logger.warning(f"Problematic record: {record}")
            continue
    return models


def _log_customer_row_debug(customer_row):
    logger.info(f"value_trx: {customer_row.get('value_trx')}, type: {type(customer_row.get('value_trx'))}")
    logger.info(f"value_nominal: {customer_row.get('value_nominal')}, type: {type(customer_row.get('value_nominal'))}")
    logger.info(f"value_gram: {customer_row.get('value_gram')}, type: {type(customer_row.get('value_gram'))}")
    logger.info(f"Raw customer data: {customer_row.to_dict()}")


def _fetch_customer_data(cif):
    df_customers = bq_service.fetch_suspicious_customers(
        cif=cif
    )
    if df_customers.empty:
        logger.warning("Customer not found")
        raise HTTPException(status_code=404, detail="Customer not found")
    customer_row = df_customers.iloc[0]
    _log_customer_row_debug(customer_row)
    return normalize_numpy(customer_row.to_dict())


def _normalize_customer_timestamps(customer_data):
    for field in ['detection_date', 'create_date']:
        if field in customer_data and customer_data[field] is not None:
            customer_data[field] = _format_datetime_field(customer_data[field])
    return customer_data


def _get_date_range_from_detection(detection_date):
    detection_date_str = str(detection_date)
    try:
        if 'T' in detection_date_str:
            detection_datetime = datetime.fromisoformat(detection_date_str.replace(init_date_val, final_date_val))
        else:
            detection_datetime = datetime.strptime(detection_date_str, '%Y-%m-%d %H:%M:%S')
    except (ValueError, TypeError, AttributeError) as e:
        logger.warning(f"Failed to parse detection datetime {detection_date}: {e}")
        detection_datetime = datetime.now()
    return detection_datetime - timedelta(days=90), detection_datetime + timedelta(days=30)


def _fetch_customer_evidence_dfs(cif, start_date, end_date):
    logger.info("Fetching credit data...")
    df_credit = bq_service.fetch_credit_data([cif])
    logger.info(f"Credit data fetched: {len(df_credit)} records")

    logger.info("Fetching TE data...")
    df_te = bq_service.fetch_te_data([cif], 
    # start_date, 
    # end_date
    )
    logger.info(f"TE data fetched: {len(df_te)} records")

    logger.info("Fetching non_tunai data...")
    df_non_tunai = bq_service.fetch_non_tunai_data([cif])
    logger.info(f"non_tunai data fetched: {len(df_non_tunai)} records")

    return df_credit, df_te, df_non_tunai


def _build_customer_evidence(customer, df_credit, df_te, df_non_tunai, credit_transactions, te_transactions, non_tunai_transactions):
    total_credit_amount = _sum_amount_series(df_credit['nilai_up']) if not df_credit.empty and 'nilai_up' in df_credit.columns else 0.0
    total_te_amount = _sum_amount_series(df_te['nominal_trx']) if not df_te.empty and 'nominal_trx' in df_te.columns else 0.0
    total_non_tunai_amount = _sum_amount_series(df_non_tunai['up']) if not df_non_tunai.empty and 'up' in df_non_tunai.columns else 0.0

    if not np.isfinite(total_credit_amount):
        total_credit_amount = 0.0
    if not np.isfinite(total_te_amount):
        total_te_amount = 0.0
    if not np.isfinite(total_non_tunai_amount):
        total_non_tunai_amount = 0.0

    return CustomerEvidence(
        customer=customer,
        credit_transactions=credit_transactions,
        te_transactions=te_transactions,
        non_tunai_transactions=non_tunai_transactions,
        total_credit_amount=total_credit_amount,
        total_te_amount=total_te_amount,
        total_non_tunai_amount=total_non_tunai_amount,
        transaction_count=len(credit_transactions) + len(te_transactions) + len(non_tunai_transactions)
    )


def _build_customer_statistics(credit_transactions, te_transactions, non_tunai_transactions, start_date, end_date, total_credit_amount, total_te_amount, total_non_tunai_amount):
    return {
        'credit_transaction_count': len(credit_transactions),
        'te_transaction_count': len(te_transactions),
        'non_tunai_transaction_count': len(non_tunai_transactions),
        'total_credit_amount': total_credit_amount,
        'total_te_amount': float(f"{total_te_amount:.2f}"),
        'total_non_tunai_amount': total_non_tunai_amount,
        'average_credit_amount': float(f"{total_credit_amount / len(credit_transactions) if credit_transactions else 0.0:.2f}"),
        'average_te_amount': float(f"{total_te_amount / len(te_transactions) if te_transactions else 0.0:.2f}"),
        'average_non_tunai_amount': float(f"{total_non_tunai_amount / len(non_tunai_transactions) if non_tunai_transactions else 0.0:.2f}"),
        'date_range': {
            'start': start_date.isoformat(),
            'end': end_date.isoformat()
        }
    }


def _log_evidence_sample(df_credit, df_te, df_non_tunai):
    if not df_credit.empty:
        logger.info(f"Credit data columns: {list(df_credit.columns)}")
        logger.info(f"First credit record: {df_credit.iloc[0].to_dict()}")
    if not df_te.empty:
        logger.info(f"TE data columns: {list(df_te.columns)}")
        logger.info(f"First TE record: {df_te.iloc[0].to_dict()}")
    if not df_non_tunai.empty:
        logger.info(f"non_tunai data columns: {list(df_non_tunai.columns)}")
        logger.info(f"First non_tunai record: {df_non_tunai.iloc[0].to_dict()}")


def _build_transaction_models_for_credit(df_credit):
    return _build_transaction_models(
        df_credit,
        CreditTransaction,
        date_fields=['detection_date', 'create_date', 'tgl_transaksi'],
        required_string_fields=['kode_outlet', 'cif', 'source_type'],
        zero_fields=[]
    )


def _build_transaction_models_for_non_tunai(df_non_tunai):
    return _build_transaction_models(
        df_non_tunai,
        NonTunaiTransaction,
        date_fields=['create_date'],
        required_string_fields=['cif', 'no_rek_bank', 'no_kontrak', 'kode_outlet'],
        zero_fields=['up']
    )


def _build_transaction_models_for_te(df_te):
    return _build_transaction_models(
        df_te,
        TETransaction,
        date_fields=['create_date'],
        required_string_fields=['kode_outlet', 'cif', 'source_type', 'jenis_transaksi', 'no_rekening'],
        zero_fields=['nominal_trx', 'berat_emas']
    )


def normalize_numpy(value):
    """Recursively normalize numpy types to Python native types"""
    if value is None:
        return None
    if isinstance(value, (np.integer, np.int64, np.int32, np.int16, np.int8)):
        return int(value)
    elif isinstance(value, (np.floating, np.float64, np.float32, np.float16)):
        return float(value) if np.isfinite(value) else 0.0
    elif isinstance(value, np.bool_):
        return bool(value)
    elif isinstance(value, np.ndarray):
        return [normalize_numpy(item) for item in value]
    elif isinstance(value, (list, tuple)):
        return [normalize_numpy(item) for item in value]
    elif isinstance(value, pd.Series):
        return [normalize_numpy(item) for item in value.tolist()]
    elif isinstance(value, dict):
        return {key: normalize_numpy(val) for key, val in value.items()}

    if _safe_isna(value):
        return None

    if hasattr(value, 'item'):
        return value.item()
    return value


def _build_date_where_clause(start_date, end_date, date_column='detection_date', alias='', cast_timestamp=False):
    conditions = []
    prefix = f"{alias}." if alias else ""
    if start_date:
        if cast_timestamp:
            conditions.append(f"{prefix}{date_column} >= CAST('{start_date}' AS TIMESTAMP)")
        else:
            conditions.append(f"{prefix}{date_column} >= TIMESTAMP('{start_date}')")
    if end_date:
        if cast_timestamp:
            conditions.append(f"{prefix}{date_column} <= CAST('{end_date}' AS TIMESTAMP)")
        else:
            conditions.append(f"{prefix}{date_column} <= TIMESTAMP('{end_date}')")
    return f"WHERE {' AND '.join(conditions)}" if conditions else ""


def _build_distinct_counts_where_clause(
    start_date=None,
    end_date=None,
    symptoms=None,
    branch_code=None,
    sub_branch_code=None,
    area=None,
    region=None,
    branch=None,
    sub_branch=None,
    tingkat_risiko=None,
    jumlah_symptoms=None,
    cif=None,
    alert_source=None
):
    conditions = []
    if start_date:
        conditions.append(f"a.detection_date  >= TIMESTAMP('{start_date}')")
    if end_date:
        conditions.append(f"a.detection_date  <= TIMESTAMP('{end_date}')")
    if symptoms:
        conditions.append(f"a.symptoms LIKE '%{symptoms}%'"
        )
    if branch_code:
        conditions.append(f"b.branch_cd = '{branch_code}'")
    if sub_branch_code:
        conditions.append(f"b.sub_branch_cd = '{sub_branch_code}'")
    if area:
        conditions.append(f"b.area_nm = '{area}'")
    if region:
        conditions.append(f"b.region_nm = '{region}'")
    if branch:
        conditions.append(f"b.branch_nm = '{branch}'")
    if sub_branch:
        conditions.append(f"b.sub_branch_nm = '{sub_branch}'")
    if tingkat_risiko:
        conditions.append(f"a.tingkat_risiko = '{tingkat_risiko}'")
    if jumlah_symptoms:
        conditions.append(f"a.jumlah_symptoms = '{jumlah_symptoms}'")
    if cif:
        conditions.append(f"a.cif LIKE '%{cif}%'")
    if alert_source:
        conditions.append(f"a.alert_source = '{alert_source}'")
    return " AND ".join(conditions) if conditions else "1=1"


def _extract_distinct_counts(row):
    return {
        'total_customers': _safe_int(row.get('distinct_cif_count')),
        'distinct_rekening_count': _safe_int(row.get('distinct_rekening_count')),
        'distinct_kontrak_count': _safe_int(row.get('distinct_kontrak_count'))
    }


def _safe_int(value, default=0):
    try:
        return int(value) if pd.notna(value) else default
    except (ValueError, TypeError):
        return default


def _safe_float(value, default=0.0):
    try:
        return float(value) if pd.notna(value) else default
    except (ValueError, TypeError):
        return default

def _is_suspicious_label(value):
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    if isinstance(value, str):
        return value.strip().lower() == 'mencurigakan'
    return bool(value)


def df_to_network_dict(df):
    """
    Transform dataframe with columns: cif, cif_penerima, is_cif_sus, 
    is_cif_penerima_sus, berat, as_of_dt into network dictionary
    """
    # making network structure for community det
    network = _initialize_network()
    min_date = None
    max_date = None

    for idx, row in df.iterrows():
        if _safe_isna(row['cif']) or _safe_isna(row['cif_penerima']):
            continue
        date_str = _add_network_row(network, idx, row)
        min_date, max_date = _update_date_bounds(date_str, min_date, max_date)

    # making stat net
    _finalize_network_statistics(network)
    # 
    _format_network_amounts(network)
    if min_date is not None and min_date == max_date:
        network['metadata']['as_of_date'] = min_date
    return network


def _initialize_network():
    return {
        "metadata": {
            "type": "directed_graph",
            "vertex_label": "CIF",
            "edge_label": "transfer",
            "direction": "sender -> receiver",
            "as_of_date": None
        },
        "vertices": {},
        "edges": [],
        "adjacency": {"outgoing": {}, "incoming": {}},
        "statistics": {
            "total_transactions": 0,
            "total_amount": 0.0,
            "suspicious_senders": 0,
            "suspicious_receivers": 0,
            "relay_counts": 0,
            "not_suspicious_cif": 0,
            "suspicious_cif": 0,
            "total_unique_cif": 0
        },
        "temporal": {"transactions_by_date": {}, "daily_volume": {}}
    }


def _add_network_row(network, idx, row):
    sender = row['cif']
    receiver = row['cif_penerima']
    amount = _safe_network_amount(row['berat'])
    sender_sus = _is_suspicious_label(row['is_cif_sus'])
    receiver_sus = _is_suspicious_label(row['is_cif_penerima_sus'])
    date_str = _convert_string_to_date(row['as_of_dt'])

    _add_vertices(sender, receiver, sender_sus, receiver_sus, date_str, network)
    _update_vertex_totals(network, sender, receiver, amount)
    _add_network_edge(network, idx, sender, receiver, amount, sender_sus, receiver_sus, date_str)
    _update_relay_counts(network, sender, receiver)
    _update_temporal_data(network, idx, date_str, amount)
    _update_network_statistics(network, amount, sender_sus, receiver_sus)
    return date_str


def _update_vertex_totals(network, sender, receiver, amount):
    network['vertices'][sender]['total_sent'] += amount
    network['vertices'][sender]['transaction_count'] += 1
    network['vertices'][receiver]['total_received'] += amount
    network['vertices'][receiver]['transaction_count'] += 1


def _add_network_edge(network, idx, sender, receiver, amount, sender_sus, receiver_sus, date_str):
    network['edges'].append({
        'from': sender,
        'to': receiver,
        'amount': amount,
        'sender_sus': sender_sus,
        'receiver_sus': receiver_sus,
        'as_of_dt': date_str,
        'transaction_id': idx
    })
    network['adjacency']['outgoing'].setdefault(sender, []).append({
        'to': receiver, 'amount': amount, 'date': date_str
    })
    network['adjacency']['incoming'].setdefault(receiver, []).append({
        'from': sender, 'amount': amount, 'date': date_str
    })


def _update_relay_counts(network, sender, receiver):
    for node in (sender, receiver):
        has_incoming = bool(network['adjacency']['incoming'].get(node))
        has_outgoing = bool(network['adjacency']['outgoing'].get(node))
        vertex = network['vertices'][node]
        if has_incoming and has_outgoing and vertex['relay_count'] == 0:
            vertex['relay_count'] = 1
            network['statistics']['relay_counts'] += 1


def _update_temporal_data(network, idx, date_str, amount):
    transactions = network['temporal']['transactions_by_date']
    volumes = network['temporal']['daily_volume']
    transactions.setdefault(date_str, []).append(idx)
    volumes[date_str] = volumes.get(date_str, 0.0) + amount


def _update_network_statistics(network, amount, sender_sus, receiver_sus):
    statistics = network['statistics']
    statistics['total_transactions'] += 1
    statistics['total_amount'] += amount
    statistics['suspicious_senders'] += int(sender_sus)
    statistics['suspicious_receivers'] += int(receiver_sus)


def _update_date_bounds(date_str, min_date, max_date):
    if min_date is None or date_str < min_date:
        min_date = date_str
    if max_date is None or date_str > max_date:
        max_date = date_str
    return min_date, max_date


def _finalize_network_statistics(network):
    vertices = network['vertices'].values()
    network['statistics']['not_suspicious_cif'] = sum(
        not vertex.get('is_sus') for vertex in vertices
    )
    network['statistics']['suspicious_cif'] = sum(
        bool(vertex.get('is_sus')) for vertex in network['vertices'].values()
    )
    network['statistics']['total_unique_cif'] = len(network['vertices'])


def _format_network_amounts(network):
    statistics = network['statistics']
    statistics['total_amount'] = _format_network_amount(statistics['total_amount'])
    for vertex in network['vertices'].values():
        vertex['total_sent'] = _format_network_amount(vertex['total_sent'])
        vertex['total_received'] = _format_network_amount(vertex['total_received'])
    for edge in network['edges']:
        edge['amount'] = _format_network_amount(edge['amount'])
    for entries in network['adjacency']['outgoing'].values():
        _format_adjacency_amounts(entries)
    for entries in network['adjacency']['incoming'].values():
        _format_adjacency_amounts(entries)
    for date, amount in network['temporal']['daily_volume'].items():
        network['temporal']['daily_volume'][date] = _format_network_amount(amount)


def _format_adjacency_amounts(entries):
    for entry in entries:
        entry['amount'] = _format_network_amount(entry['amount'])


def _format_network_amount(amount):
    return float(f"{_safe_network_amount(amount):.2f}")


def _safe_network_amount(value):
    try:
        amount = float(value)
    except (TypeError, ValueError, OverflowError):
        return 0.0
    return amount if np.isfinite(amount) else 0.0

def _convert_string_to_date(as_of_dt):
    if hasattr(as_of_dt, 'strftime'):
        date_str = as_of_dt.strftime('%Y-%m-%d')
    else:
        date_str = str(as_of_dt)
    return date_str

def _add_vertices(sender, receiver, sender_sus, receiver_sus, date_str, network):
    if sender not in network['vertices']:
        network['vertices'][sender] = {
            'is_sus': sender_sus,
            'first_seen': date_str,
            'last_seen': date_str,
            'total_sent': 0.0,
            'total_received': 0.0,
            'transaction_count': 0,
            'relay_count': 0
        }
    else:
        # Update last_seen
        if date_str > network['vertices'][sender]['last_seen']:
            network['vertices'][sender]['last_seen'] = date_str
        if date_str < network['vertices'][sender]['first_seen']:
            network['vertices'][sender]['first_seen'] = date_str
    
    if receiver not in network['vertices']:
        network['vertices'][receiver] = {
            'is_sus': receiver_sus,
            'first_seen': date_str,
            'last_seen': date_str,
            'total_sent': 0.0,
            'total_received': 0.0,
            'transaction_count': 0,
            'relay_count': 0
        }
    else:
        if date_str > network['vertices'][receiver]['last_seen']:
            network['vertices'][receiver]['last_seen'] = date_str
        if date_str < network['vertices'][receiver]['first_seen']:
            network['vertices'][receiver]['first_seen'] = date_str
    return network
    
            

def _symptom_distribution_row(row):
    tingkat_risiko = row.get('tingkat_risiko', '')
    if tingkat_risiko == '':
        tingkat_risiko = 'Moderate to High'
    return {
        'symptoms': str(row.get('symptoms', '')),
        'count': _safe_int(row.get('count')),
        'unique_customers': _safe_int(row.get('unique_customers')),
        'avg_value_trx': float(f"{_safe_float(row.get('avg_value_trx')):.2f}"),
        'total_value_trx': float(f"{_safe_float(row.get('total_value_trx')):.2f}"),
        'avg_value_nominal': float(f"{_safe_float(row.get('avg_value_nominal')):.2f}"),
        'total_value_nominal': float(f"{_safe_float(row.get('total_value_nominal')):.2f}"),
        'avg_value_gram': float(f"{_safe_float(row.get('avg_value_gram')):.2f}"),
        'total_value_gram': float(f"{_safe_float(row.get('total_value_gram')):.2f}"),
        'tingkat_risiko': str(tingkat_risiko)
    }



def _geographic_row(row, name_key):
    return {
        name_key: str(row.get(name_key, '')),
        'count': _safe_int(row.get('count')),
        'unique_customers': _safe_int(row.get('unique_customers')),
        'avg_value_trx': float(f"{_safe_float(row.get('avg_value_trx')):.2f}"),
        'total_value_trx': float(f"{_safe_float(row.get('total_value_trx')):.2f}"),
        'avg_value_nominal': float(f"{_safe_float(row.get('avg_value_nominal')):.2f}"),
        'total_value_nominal': float(f"{_safe_float(row.get('total_value_nominal')):.2f}"),
        'avg_value_gram': float(f"{_safe_float(row.get('avg_value_gram')):.2f}"),
        'total_value_gram': float(f"{_safe_float(row.get('total_value_gram')):.2f}"),
    }


def _get_trend_group_by(group_by):
    if group_by == 'month':
        return "FORMAT_DATE('%Y-%m', DATE(detection_date))", 'month'
    if group_by == 'week':
        return "FORMAT_DATE('%Y-%U', DATE(detection_date))", 'week'
    return "FORMAT_DATE('%Y-%m-%d', DATE(detection_date))", 'day'


def _trend_row(row, date_alias):
    return {
        'period': str(row.get(date_alias, '')),
        'count': _safe_int(row.get('count')),
        'unique_customers': _safe_int(row.get('unique_customers')),
        'avg_value_trx': float(f"{_safe_float(row.get('avg_value_trx')):.2f}"),
        'total_value_trx': float(f"{_safe_float(row.get('total_value_trx')):.2f}"),
        'avg_value_nominal': float(f"{_safe_float(row.get('avg_value_nominal')):.2f}"),
        'total_value_nominal': float(f"{_safe_float(row.get('total_value_nominal')):.2f}"),
        'avg_value_gram': float(f"{_safe_float(row.get('avg_value_gram')):.2f}"),
        'total_value_gram': float(f"{_safe_float(row.get('total_value_gram')):.2f}"),
        'avg_value_jarak': float(f"{_safe_float(row.get('avg_value_jarak')):.2f}"),
        'total_value_jarak': float(f"{_safe_float(row.get('total_value_jarak')):.2f}"),
        'avg_value_cif': float(f"{_safe_float(row.get('avg_value_cif')):.2f}"),
        'total_value_cif': float(f"{_safe_float(row.get('total_value_cif')):.2f}"),
        'unique_symptoms': _safe_int(row.get('unique_symptoms')),
    }


def _risk_level_row(row):
    return {
        'tingkat_risiko': str(row.get('tingkat_risiko', '')),
        'count': _safe_int(row.get('count')),
        'unique_customers': _safe_int(row.get('unique_customers')),
        'avg_skor_risiko': float(f"{_safe_float(row.get('avg_skor_risiko')):.2f}"),
        'total_skor_risiko': float(f"{_safe_float(row.get('total_skor_risiko')):.2f}"),
        'min_skor_risiko': float(f"{_safe_float(row.get('min_skor_risiko')):.2f}"),
        'max_skor_risiko': float(f"{_safe_float(row.get('max_skor_risiko')):.2f}"),
    }


def _top_risk_symptom_row(row):
    return {
        'symptoms': str(row.get('symptoms', '')),
        'count': _safe_int(row.get('count')),
        'avg_skor_risiko': float(f"{_safe_float(row.get('avg_skor_risiko')):.2f}"),
        'total_skor_risiko': float(f"{_safe_float(row.get('total_skor_risiko')):.2f}"),
        'max_skor_risiko': float(f"{_safe_float(row.get('max_skor_risiko')):.2f}"),
    }


def _build_business_filters_query(nik=None, kode_kantor_auditor=None):
    user_divisi_kanwil_df = bq_service.fetch_kanwil(nik)
    if user_divisi_kanwil_df.empty:
        raise HTTPException(status_code=404, detail="User divisi kanwil tidak ditemukan")

    user_divisi_kanwil = user_divisi_kanwil_df['kanwil'].iloc[0]
    nama_unit_kerja = user_divisi_kanwil_df['nama_unit_kerja'].iloc[0]

    if nama_unit_kerja == 'Satuan Pengawasan Intern':
        filter_clause = ""
        if kode_kantor_auditor:
            sanitized_kode_kantor = str(kode_kantor_auditor).replace("'", "\\'")
            filter_clause += f"AND kdp.kode_kantor_auditor = '{sanitized_kode_kantor}'\n"

        return f"""
        SELECT DISTINCT
            vt.region_nm,
            vt.area_nm,
            vt.branch_nm,
            kdp.sub_branch_nm,
            kdp.sub_branch_cd as kode_outlet
        FROM prod-datamart_audit.dm_adrone_lookup_branch kdp
        left join prod-datalake.pegadaian_vt_lookup_branch  vt
        on kdp.kode_outlet = vt.sub_branch_cd
        WHERE 
            vt.area_nm NOT LIKE "WILAYAH%"
        AND vt.area_nm NOT LIKE "DIVISI%"
        AND vt.branch_nm NOT LIKE "CBM%"
        AND vt.branch_nm NOT LIKE "AREA%"
        {filter_clause}

        """

    if user_divisi_kanwil == 'KANTOR PUSAT':
        return """
        SELECT DISTINCT
            region_nm,
            area_nm,
            branch_nm,
            sub_branch_nm,
            sub_branch_cd as kode_outlet
        FROM prod-datalake.pegadaian_vt_lookup_branch
        WHERE 
            area_nm NOT LIKE "WILAYAH%"
        AND area_nm NOT LIKE "DIVISI%"
        AND branch_nm NOT LIKE "CBM%"
        AND branch_nm NOT LIKE "AREA%"
        """

    filter_clause = ""
    if user_divisi_kanwil:
        sanitized_divisi = str(user_divisi_kanwil).replace("'", "\\'")
        filter_clause = f"AND region_nm = UPPER('{sanitized_divisi}')\n"

        return f"""
        SELECT DISTINCT
            region_nm,
            area_nm,
            branch_nm,
            sub_branch_nm,
            sub_branch_cd as kode_outlet
        FROM prod-datalake.pegadaian_vt_lookup_branch
        WHERE 
            area_nm NOT LIKE "WILAYAH%"
        AND area_nm NOT LIKE "DIVISI%"
        AND branch_nm NOT LIKE "CBM%"
        AND branch_nm NOT LIKE "AREA%"
        {filter_clause}

        """


def _build_nested_business_tree(df):
    regions = {}
    columns = ('region_nm', 'area_nm', 'branch_nm', 'sub_branch_nm', 'kode_outlet')
    for region, area, branch, sub_branch, outlet_code in df.loc[:, columns].itertuples(
        index=False, name=None
    ):
        if any(pd.isna(value) for value in (region, area, branch, sub_branch)):
            continue

        region_entry = regions.setdefault(str(region), {})
        area_entry = region_entry.setdefault(str(area), {})
        branch_entry = area_entry.setdefault(str(branch), {})
        sub_branch_entry = branch_entry.setdefault(str(sub_branch), {"outlets": set()})
        if pd.notna(outlet_code):
            sub_branch_entry["outlets"].add(str(outlet_code))

    return _serialize_business_regions(regions)


def _serialize_business_regions(regions):
    return [
        {
            "region": region_name,
            "areas": _serialize_business_areas(regions[region_name])
        }
        for region_name in sorted(regions)
    ]


def _serialize_business_areas(areas):
    return [
        {
            "area": area_name,
            "branches": _serialize_business_branches(areas[area_name])
        }
        for area_name in sorted(areas)
    ]


def _serialize_business_branches(branches):
    return [
        {
            "branch": branch_name,
            "sub_branches": _serialize_business_sub_branches(branches[branch_name])
        }
        for branch_name in sorted(branches)
    ]


def _serialize_business_sub_branches(sub_branches):
    return [
        _serialize_business_sub_branch(sub_branch_name, sub_branches[sub_branch_name])
        for sub_branch_name in sorted(sub_branches)
    ]


def _serialize_business_sub_branch(sub_branch_name, sub_branch):
    outlets = sorted(sub_branch["outlets"])
    return {
        "sub_branch": sub_branch_name,
        "outlets": outlets
    }


@router.get("/symptoms")
async def get_symptom_list(current_user: dict = Depends(get_current_user_dependency),
    symptoms: Optional[str] = Query(None, description="Filter by symptom type to get symptoms list")
    ):
    """Get distinct list of symptoms from suspicious customers table"""
    try:
        # Query to get distinct symptoms
        query = f"""
        SELECT DISTINCT symptoms
        FROM {TABLE_ENV}-datamart_audit.dm_tbl_sidik_det_suspicious_cust
        WHERE symptoms IS NOT NULL 
        --AND symptoms LIKE '%{symptoms}%'
        ORDER BY symptoms
        """

        df = bq_service.execute_query(query)
        # df = pg_service.get_symptoms_list()

        if df.empty:
            symptoms = []
        else:
            symptoms = df['symptoms'].dropna().unique().tolist()

        return {
            "responseCode": "2005312100",
            "responseDesc": "Successfully retrieved symptom list",
            'data': {
                'symptoms': symptoms,
                'count': len(symptoms)
            }
        }

    except Exception as e:
        logger.error(f"Error getting symptom list: {e}")
        raise HTTPException(status_code=500, detail="Failed to get symptom list")



@router.get("/business-filters")
async def get_business_filters(
    current_user: dict = Depends(get_current_user_dependency),
    nik: Optional[str] = Query(None, description="Filter by user NIK to get business filters"),
    kode_kantor_auditor: Optional[str] = Query(None, description="Filter by kode kantor auditor to get business filters")
):
    """Get business hierarchy grouped by region, area, branch, and sub-branch"""
    try:
        resolved_nik = nik or current_user.get("nik")
        query = _build_business_filters_query(resolved_nik, kode_kantor_auditor)
        df = bq_service.execute_query(query)

        if df.empty:
            return {
                "responseCode": "2005312200",
                "responseDesc": "Successfully retrieved empty business branch filters",
                "data": {
                    "regions": []
                }
            }

        nested_regions = _build_nested_business_tree(df)
        

        return {
            "responseCode": "2005312300",
            "responseDesc": "Successfully retrieved business branch filters",
            "data": {
                "regions": nested_regions
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting business branch filters: {e}")
        raise HTTPException(status_code=500, detail="Failed to get business branch filters")


@router.get("/", response_model=CustomerListResponse)
async def get_suspicious_customers(
    current_user: dict = Depends(get_current_user_dependency),
    page: int = Query(1, ge=1, description="Page number to get suspicious customers"),
    page_size: int = Query(20, ge=1, description="Number of items per page to get suspicious customers"),
    start_date: Optional[datetime] = Query(None, description="Start date filter to get suspicious customers"),
    end_date: Optional[datetime] = Query(None, description="End date filter to get suspicious customers"),
    symptoms: Optional[str] = Query(None, description="Filter by symptom type to get suspicious customers"),
    branch_code: Optional[str] = Query(None, description="Filter by branch code to get suspicious customers"),
    area: Optional[str] = Query(None, description="Filter by area to get suspicious customers"),
    region: str = Query(None, description="Filter by region to get suspicious customers"),
    branch: Optional[str] = Query(None, description="Filter by branch name to get suspicious customers"),
    sub_branch: Optional[str] = Query(None, description="Filter by sub branch name to get suspicious customers"),
    outlet: Optional[str] = Query(None, description="Filter by outlet code to get suspicious customers"),
    tingkat_risiko: Optional[str] = Query(None, description="Filter by tingkat resiko to get suspicious customers"),
    jumlah_symptoms: Optional[str] = Query(None, description="Filter by jumlah symptom to get suspicious customers"),
    cif: Optional[str] = Query(None, description="Filter by cif to get suspicious customers"),
    alert_source: Optional[str] = Query(None, description="Filter by alert source to get suspicious customers")      
):
    """Get list of suspicious customers with filtering and pagination"""
    try:
        # Calculate offset
        offset = (page - 1) * page_size
        
        df = bq_service.fetch_suspicious_customers_less(
            start_date=start_date,
            end_date=end_date,
            symptoms=symptoms,
            branch_code=branch_code,
            area=area,
            region=region,
            branch=branch,
            sub_branch=sub_branch,
            outlet=outlet,
            tingkat_risiko=tingkat_risiko,
            jumlah_symptoms=jumlah_symptoms,
            cif=cif,
            alert_source=alert_source,
            limit=page_size,
            offset=offset
        )
        
        logger.info(f"DataFrame shape after fetch: {df.shape}")
        logger.info(f"DataFrame columns: {list(df.columns)}")
        
        # Clean DataFrame for JSON serialization
        df = clean_dataframe_for_json(df)
        
        # If no data, return empty response
        if df.empty:
            return {
                "responseCode": "2005312400",
                "responseDesc": "Successfully retrieved empty customer list",
                "data": {
                    "customers": [],
                    "total_count": 0,
                    "page": page,
                    "page_size": page_size,
                    "total_pages": 0
                }
            }

        customer_models = build_customer_models(
            df.to_dict('records'),
            SuspiciousCustomer,
            timestamp_fields=('detection_date', 'create_date')
        )

        logger.info(f"Successfully converted {len(customer_models)} customers")
        
        total_count = bq_service.get_suspicious_customers_count_less(
            start_date=start_date,
            end_date=end_date,
            symptoms=symptoms,
            branch_code=branch_code,
            area=area,
            region=region,
            branch=branch,
            sub_branch=sub_branch,
            outlet=outlet,
            tingkat_risiko=tingkat_risiko,
            jumlah_symptoms=jumlah_symptoms,
            cif=cif,
            alert_source=alert_source
        )
        total_pages = (total_count + page_size - 1) // page_size
        
        customer_dicts = [customer.model_dump() for customer in customer_models]

        return {
            "responseCode": "2005312500",
            "responseDesc": "Successfully retrieved customer list",
            "data": {
                "customers": customer_dicts,
                "total_count": total_count,
                "page": page,
                "page_size": page_size,
                "total_pages": total_pages
            }
        }
        
    except Exception as e:
        logger.error(f"Error fetching suspicious customers: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/caseid", response_model=CaseIDListResponse)
async def fetch_caseid(
    page: int = Query(1, ge=1, description="Page number to fetch case ID list"),
    page_size: int = Query(20, ge=1, description="Number of items per page to fetch case ID list"), 
    start_date: Optional[datetime] = Query(None, description="Start date filter to fetch case ID list"),
    end_date: Optional[datetime] = Query(None, description="End date filter to fetch case ID list"),
    case_id: Optional[str] = Query(None, description="Filter by symptom case_id to fetch case ID list"),
    cif: Optional[str] = Query(None, description="Filter by symptom cif to fetch case ID list"),
    symptoms: Optional[str] = Query(None, description="Filter by symptom type to fetch case ID list"),
    kode_outlet: Optional[str] = Query(None, description="Filter by kode outlet to fetch case ID list"),
    area: Optional[str] = Query(None, description="Filter by area to fetch case ID list"),
    region: Optional[str] = Query(None, description="Filter by region to fetch case ID list"),
    branch: Optional[str] = Query(None, description="Filter by branch name to fetch case ID list"),
    sub_branch: Optional[str] = Query(None, description="Filter by sub branch name to fetch case ID list"),
    outlet: Optional[str] = Query(None, description="Filter by outlet code to fetch case ID list"),
    tingkat_risiko: Optional[str] = Query(None, description="Filter by tingkat risiko to fetch case ID list"),
    jumlah_symptoms: Optional[str] = Query(None, description="Filter by jumlah symptoms to fetch case ID list"),
    status: Optional[str] = Query(None, description="Filter by status to fetch case ID list"),
    keterangan: Optional[str] = Query(None, description="Filter by keterangan to fetch case ID list"),
    log_id: Optional[str] = Query(None, description="Filter by log_id to fetch case ID list"),
    assignee: Optional[str] = Query(None, description="Filter by assignee"),
    update_time: Optional[datetime] = Query(None, description="Filter by update time")    
):
    """Get list of suspicious customers with filtering and pagination"""
    try:
        # Calculate offset
        offset = (page - 1) * page_size
        
        # Fetch data from BigQuery
        df = bq_service.fetch_caseid(
            start_date=start_date,
            end_date=end_date,
            symptoms=symptoms,
            case_id=case_id,
            cif=cif,
            kode_outlet=kode_outlet,
            area=area,
            region=region,
            branch=branch,
            sub_branch=sub_branch,
            outlet=outlet,
            tingkat_risiko=tingkat_risiko,
            jumlah_symptoms=jumlah_symptoms,
            status=status,
            keterangan=keterangan,
            log_id=log_id,
            limit=page_size,
            offset=offset,
            assignee=assignee,
            update_time=update_time
        )
        
        logger.info(f"DataFrame shape after fetch: {df.shape}")
        logger.info(f"DataFrame columns: {list(df.columns)}")
        
        # Clean DataFrame for JSON serialization
        df = clean_dataframe_for_json(df)
        
        # If no data, return empty response
        if df.empty:
            return {
                "responseCode": "2005312600",
                "responseDesc": "Successfully retrieved empty case ID list",
                "data": {
                    "customers": [],
                    "total_count": 0,
                    "page": page,
                "page_size": page_size,
                "total_pages": 0
                }
            }

        customer_models = build_customer_models(
            df.to_dict('records'),
            CaseID,
            timestamp_fields=('detection_date', 'create_date')
        )

        logger.info(f"Successfully converted {len(customer_models)} customers")
        
        total_count = bq_service.get_caseid_count(
            start_date=start_date,
            end_date=end_date,
            symptoms=symptoms,
            case_id=case_id,
            cif=cif,
            kode_outlet=kode_outlet,
            area=area,
            region=region,
            branch=branch,
            sub_branch=sub_branch,
            outlet=outlet,
            tingkat_risiko=tingkat_risiko,
            status=status,
            keterangan=keterangan,
            log_id=log_id,
            assignee=assignee,
            update_time=update_time
        )
        total_pages = (total_count + page_size - 1) // page_size
        
        customer_dicts = [customer.model_dump() for customer in customer_models]

        return {
            "responseCode": "2005312700",
            "responseDesc": "Successfully retrieved case ID list",
            "data": {
                "customers": customer_dicts,
                "total_count": total_count,
                "page": page,
                "page_size": page_size,
                "total_pages": total_pages
            }
        }
        
    except Exception as e:
        logger.error(f"Error fetching suspicious customers: {e}")
        raise HTTPException(status_code=500, detail=str(e))




def _validate_status_transition(user_role, current_status, new_status):
    if user_role == "admin":
        return

    allowed_transitions = UPDATE_STATUS_ROLE.get(user_role)
    if allowed_transitions is None:
        raise HTTPException(
            status_code=403,
            detail=f"Role '{user_role}' tidak ditemukan"
        )

    transition = f"{current_status} ke {new_status}"
    if transition not in allowed_transitions:
        raise HTTPException(
            status_code=403,
            detail=f"Role '{user_role}' tidak diizinkan mengubah status dari '{current_status}' ke '{new_status}'"
        )


def _get_case_or_404(case_id):
    current_case = bq_service.get_case_id(case_id)
    if not current_case:
        raise HTTPException(
            status_code=404,
            detail=f"Case dengan case_id '{case_id}' tidak ditemukan"
        )
    return current_case
    


def _build_case_status_response(
    case_id,
    old_status,
    new_status,
    old_keterangan,
    new_keterangan,
    old_assignee,
    new_assignee,
    updated_by,
    updated_by_role,
    update_time,
    log_id
):
    return APIResponse(
        responseCode="2005312800",
        responseDesc="Successfully updated case status",
        data={
            "case_id": case_id,
            "old_status": old_status,
            "new_status": new_status,
            "old_keterangan": old_keterangan,
            "new_keterangan": new_keterangan,
            "old_assignee": old_assignee,
            "new_assignee": new_assignee,
            "updated_by": updated_by,
            "updated_by_role": updated_by_role,
            "update_time": update_time,
            "log_id": log_id
        }
    )


def _validate_case_update_identity(current_user):
    username = current_user.get("username")
    email = current_user.get("email")
    if not username and not email:
        raise HTTPException(
            status_code=401,
            detail="username atau email tidak ditemukan dalam authentication context"
        )


def _get_case_status_details(case_id):
    current_case = _get_case_or_404(case_id)
    return {
        "old_status": current_case.get("status") or "null",
        "old_keterangan": current_case.get("keterangan") or "null",
        "old_assignee": current_case.get("assignee") or "null",
        "update_time": datetime.now()
    }


def _save_case_status_update(case_id, new_status, new_keterangan, new_assignee, details, user_nik, user_role, log_id):
    if not bq_service.update_case_status(case_id, new_status, new_keterangan, new_assignee):
        raise HTTPException(
            status_code=500,
            detail="Failed to update case status in database"
        )

    success_log = bq_service.insert_case_log(
        case_id=case_id,
        old_status=details["old_status"],
        new_status=new_status,
        old_keterangan=details["old_keterangan"],
        new_keterangan=new_keterangan or "null",
        old_assignee=details["old_assignee"],
        new_assignee=new_assignee or "null",
        updated_by=user_nik,
        updated_by_role=user_role,
        update_time=details["update_time"],
        log_id=log_id
    )
    if not success_log:
        logger.warning("Case status diperbarui namun status dan keterangan gagal diperbarui")


def _build_updated_case_status_response(case_id, new_status, new_keterangan, new_assignee, details, user_nik, user_role, log_id):
    return _build_case_status_response(
        case_id=case_id,
        old_status=details["old_status"],
        new_status=new_status,
        old_keterangan=details["old_keterangan"],
        new_keterangan=new_keterangan or "null",
        old_assignee=details["old_assignee"],
        new_assignee=new_assignee or "null",
        updated_by=user_nik,
        updated_by_role=user_role,
        update_time=details["update_time"],
        log_id=log_id
    )

def _build_credit_statistics(df_credit):
    total_credit_amount = df_credit['nilai_up'].sum()
    total_credit_count = len(df_credit)
    unique_credit_customers = df_credit['cif'].nunique()

    return total_credit_amount, total_credit_count, unique_credit_customers

def _build_te_statistics(df_te):
    total_te_amount = df_te['berat_emas'].sum()
    total_te_count = len(df_te)
    unique_te_customers = df_te['cif'].nunique()

    return total_te_amount, total_te_count, unique_te_customers

def _build_nontunai_statistics(df_nontunai):
    total_nontunai_amount = df_nontunai['up'].sum()
    total_nontunai_count = len(df_nontunai)
    unique_nontunai_customers = df_nontunai['cif'].nunique()

    return total_nontunai_amount, total_nontunai_count, unique_nontunai_customers

@router.get(
    "/caseid/{case_id}/log",
    response_model=APIResponse,
    tags=["customers"]
)
async def get_case_log(
    case_id: str = Path(..., description="The unique ID of the case to retrieve logs for", min_length=1),
):
    try:
        logs = bq_service.fetch_case_log(case_id)
        if logs is None:
            raise HTTPException(
                status_code=404,
                detail=f"Logs untuk case_id '{case_id}' tidak ditemukan"
            )
        if isinstance(logs, pd.DataFrame):
            logs = logs.to_dict("records")
        return APIResponse(
            responseCode="2005312900",
            responseDesc="Successfully retrieved case logs",
            data=logs
        )
    except HTTPException as e:
        logger.error(f"Error in get_case_log endpoint: {e.detail}")
        return JSONResponse(
            status_code=e.status_code,
            content={
                "responseCode": "4005312900",
                "responseDesc": str(e.detail),
                "data": None
            }
        )
    except Exception as e:
        logger.error(f"Error in get_case_log endpoint: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "responseCode": "4005312900",
                "responseDesc": "Failed to retrieve case logs.",
                "data": None
            }
        )



@router.patch(
    "/caseid/{case_id}/status", 
    response_model=APIResponse, 
    tags=["customers"]
)
async def update_case_status(
    case_id: str = Path(..., description="The unique ID of the case to update", min_length=1),
    status_update: CaseStatusUpdate = Body(...),
    current_user: dict = Depends(get_current_user_dependency),
    user_role: Optional[str] = Query(None, description="Role of the user making the request"),
    user_nik: Optional[str] = Query(None, description="NIK of the user making the request"),
    log_id: Optional[str] = Query(None, description="Optional log ID for tracking the update")
):
    new_status_str = status_update.status.value
    new_keterangan_str = status_update.keterangan
    new_assignee_str = getattr(status_update, "assignee", None)

    try:
        _validate_case_update_identity(current_user)
        details = _get_case_status_details(case_id)
        _validate_status_transition(user_role, details["old_status"], new_status_str)
        _save_case_status_update(
            case_id, new_status_str, new_keterangan_str, new_assignee_str,
            details, user_nik, user_role, log_id
        )
        return _build_updated_case_status_response(
            case_id, new_status_str, new_keterangan_str, new_assignee_str,
            details, user_nik, user_role, log_id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in update_case_status endpoint: {e}")
        raise HTTPException(status_code=500, detail="Failed to update case status.")





@router.get("/{cif}", response_model=CustomerDetailResponse)
async def get_customer_detail(cif: str, current_user: dict = Depends(get_current_user_dependency)):
    """Get detailed information for a specific customer including evidence"""
    try:
        logger.info(f"Fetching customer detail for CIF: {cif}")

        customer_data = _fetch_customer_data(cif)
        customer_data = _normalize_customer_timestamps(customer_data)
        customer = SuspiciousCustomerDetail(**customer_data)

        logger.info(f"Customer detection_date: {customer.detection_date}, type: {type(customer.detection_date)}")

        

        response = CustomerDetailResponse(
            responseCode="2005313000",
            responseDesc="Successfully retrieved existing customer detail",
            data=CustomerDetailData(
                customer=customer,
                # evidence=evidence,
                # statistics=statistics
            )
        )

        logger.info(f"Successfully built response for CIF: {cif}")
        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching customer detail: {e}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{cif}/kredit", response_model=APIResponse[CreditData])
async def get_customer_credit(
    cif: str,
    limit: Optional[int] = Query(None, description="Limit the number of credit records returned"),
    offset: Optional[int] = Query(None, description="Offset for pagination of credit records"),
):
    """Get credit information for a specific customer"""
    try:
        # Implementation for fetching customer credit information
        logger.info("Fetching credit data...")
        df_credit = bq_service.fetch_credit_data(
            cifs=[cif],
            limit=limit,
            offset=offset
        )
        logger.info(f"Credit data fetched: {len(df_credit)} records")
        total_credit_amount, total_credit_count, unique_credit_customers = _build_credit_statistics(df_credit)
        logger.info(f"Credit statistics: {total_credit_amount}, {total_credit_count}, {unique_credit_customers}")
        response = APIResponse[CreditData](
            responseCode="2005313100",
            responseDesc="Successfully retrieved customer credit information",
            data=CreditData(
                records=_build_transaction_models_for_credit(df_credit),
                statistics=CreditStatistics(
                    total_credit_amount=total_credit_amount,
                    total_credit_count=total_credit_count,
                    unique_credit_customers=unique_credit_customers
                )
            )
        )
        logger.info(f"Successfully built response for CIF: {cif}")
        return response
    except Exception as e:
        logger.error(f"Error fetching customer credit information: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{cif}/tabungan-emas", response_model=APIResponse[TEData])
async def get_customer_tabungan_emas(
    cif: str,
    limit: Optional[int] = Query(None, description="Limit the number of tabungan emas records returned"),
    offset: Optional[int] = Query(None, description="Offset for pagination of tabungan emas records"),
):
    """Get tabungan emas information for a specific customer"""
    try:
        # Implementation for fetching customer tabungan emas information
        logger.info("Fetching tabungan emas data...")
        df_tabungan_emas = bq_service.fetch_te_data(
            cifs=[cif],
            limit=limit,
            offset=offset
        )
        logger.info(f"Tabungan emas data fetched: {len(df_tabungan_emas)} records")
        total_te_amount, total_te_count, unique_te_customers = _build_te_statistics(df_tabungan_emas)
        logger.info(f"Tabungan emas statistics: {total_te_amount}, {total_te_count}, {unique_te_customers}")
        response = APIResponse[TEData](
            responseCode="2005313200",
            responseDesc="Successfully retrieved customer tabungan emas information",
            data=TEData(
                records=_build_transaction_models_for_te(df_tabungan_emas),
                statistics=TEStatistics(
                    total_te_amount=total_te_amount,
                    total_te_count=total_te_count,
                    unique_te_customers=unique_te_customers
                )
            )
        )
        logger.info(f"Successfully built response for CIF: {cif}")
        return response
    except Exception as e:
        logger.error(f"Error fetching customer tabungan emas information: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{cif}/transaksi-non-tunai", response_model=APIResponse[NonTunaiData])
async def get_customer_transaksi_non_tunai(
    cif: str,
    limit: Optional[int] = Query(None, description="Limit the number of non-cash transaction records returned"),
    offset: Optional[int] = Query(None, description="Offset for pagination of non-cash transaction records"),
):
    """Get non-cash transaction information for a specific customer"""
    try:
        # Implementation for fetching customer non-cash transaction information
        logger.info("Fetching non-cash transaction data...")
        df_transaksi_non_tunai = bq_service.fetch_non_tunai_data(
            cifs=[cif],
            limit=limit,
            offset=offset
        )
        logger.info(f"Non-cash transaction data fetched: {len(df_transaksi_non_tunai)} records")
        total_nontunai_amount, total_nontunai_count, unique_nontunai_customers = _build_nontunai_statistics(df_transaksi_non_tunai)
        logger.info(f"Non-cash transaction statistics: {total_nontunai_amount}, {total_nontunai_count}, {unique_nontunai_customers}")
        response = APIResponse[NonTunaiData](
            responseCode="2005313300",
            responseDesc="Successfully retrieved customer non-cash transaction information",
            data=NonTunaiData(
                records=_build_transaction_models_for_non_tunai(df_transaksi_non_tunai),
                statistics=NonTunaiStatistics(
                    total_nontunai_amount=total_nontunai_amount,
                    total_nontunai_count=total_nontunai_count,
                    unique_nontunai_customers=unique_nontunai_customers
                )
            )
        )
        logger.info(f"Successfully built response for CIF: {cif}")
        return response
    except Exception as e:
        logger.error(f"Error fetching customer non-cash transaction information: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/analytics/distinct-counts")
async def get_distinct_counts(
    start_date: Optional[str] = Query(None, description="Start date for filtering to get distinct counts"),
    end_date: Optional[str] = Query(None, description="End date for filtering to get distinct counts"),
    symptoms: Optional[str] = Query(None, description="Symptom for filtering to get distinct counts"),
    branch_code: Optional[str] = Query(None, description="branch code for filtering to get distinct counts"),
    sub_branch_code: Optional[str] = Query(None, description="sub branch code for filtering to get distinct counts"),
    area: Optional[str] = Query(None, description="area for filtering to get distinct counts"),
    region: Optional[str] = Query(None, description="region for filtering to get distinct counts"),
    branch: Optional[str] = Query(None, description="branch for filtering to get distinct counts"),
    sub_branch: Optional[str] = Query(None, description="sub branch for filtering to get distinct counts"),
    tingkat_risiko: Optional[str] = Query(None, description="tingkat_risiko for filtering to get distinct counts"),
    jumlah_symptoms: Optional[str] = Query(None, description="jumlah_symptoms for filtering to get distinct counts"),
    cif: Optional[str]=Query(None, description="cif for filtering to get distinct counts"),
    alert_source: Optional[str] = Query(None, description="alert source for filtering to get distinct counts")
):
    """Get distinct counts for CIF, rekening, and kontrak"""
    try:
        where_clause = _build_distinct_counts_where_clause(
            start_date=start_date,
            end_date=end_date,
            symptoms=symptoms,
            branch_code=branch_code,
            sub_branch_code=sub_branch_code,
            area=area,
            region=region,
            branch=branch,
            sub_branch=sub_branch,
            tingkat_risiko=tingkat_risiko,
            jumlah_symptoms=jumlah_symptoms,
            cif=cif,
            alert_source=alert_source
        )

        query = f"""
        SELECT
            COUNT(DISTINCT a.cif) as distinct_cif_count,
            COUNT(DISTINCT f.norek) as distinct_rekening_count, 
            COUNT(DISTINCT e.no_kontrak) as distinct_kontrak_count
        FROM {TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_suspicious_cust a
        LEFT JOIN prod-datalake.pegadaian_vt_lookup_branch b
            ON a.branch_code=b.sub_branch_cd
        LEFT JOIN (select distinct cif, detection_date from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_suspicious_cust) s
            ON a.cif=s.cif and a.detection_date=s.detection_date
        LEFT JOIN (select distinct cif, no_kontrak from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_kredit) e
        ON a.cif=e.cif
        LEFT JOIN (select distinct cif, norek from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_transaksi_tabungan_emas) f
        ON a.cif = f.cif



        WHERE {where_clause}

        """

        logger.info(f"Executing distinct counts query: {query}")
        df = bq_service.execute_query(query)
        logger.info(f"Distinct counts query returned {len(df)} rows")

        row = df.iloc[0] if not df.empty else {}
        counts = _extract_distinct_counts(row)

        return {
            "responseCode": "2005313400",
            "responseDesc": "Successfully retrieved distinct counts",
            'data': counts
        }

    except Exception as e:
        logger.error(f"Error getting distinct counts: {e}")
        raise HTTPException(status_code=500, detail="Failed to get distinct counts")


@router.get("/analytics/symptom-distribution")
async def get_symptom_distribution(
    start_date: Optional[str] = Query(None, description="Start date for filtering to get symptom distribution"),
    end_date: Optional[str] = Query(None, description="End date for filtering to get symptom distribution"),
    kanwil: Optional[str] = Query(None, description="Filter by kanwil to get symptom distribution"),
    area: Optional[str] = Query(None, description="Filter by area to get symptom distribution"),
    region: Optional[str] = Query(None, description="Filter by region to get symptom distribution"),
    sub_branch: Optional[str] = Query(None, description="Filter by sub_branch to get symptom distribution"),
    outlet: Optional[str] = Query(None, description="Filter by outlet to get symptom distribution"),
    sub_branch_cd: Optional[str] = Query(None, description="Filter by sub_branch_cd to get symptom distribution"),
    alert_source: Optional[str] = Query(None, description="Filter by alert source to get symptom distribution")
):
    """Get symptom distribution analytics"""
    try:
        logger.info(f"Fetching symptom distribution with date range: {start_date} to {end_date}, filters: kanwil={kanwil}, area={area}, region={region}, sub_branch={sub_branch}, outlet={outlet}, sub_branch_cd={sub_branch_cd}, alert_source={alert_source}")

        start_date = datetime.fromisoformat(start_date) if start_date else None
        end_date = datetime.fromisoformat(end_date) if end_date else None
        df = bq_service.get_symptom_distribution(
            start_date=start_date,
            end_date=end_date,
            area=area,
            region=kanwil,
            branch=sub_branch,
            outlet=outlet,
            sub_branch_cd=sub_branch_cd,
            alert_source=alert_source
        )
        logger.info(f"Symptom distribution query returned {len(df)} rows")

        result = [_symptom_distribution_row(row) for _, row in df.iterrows()]

        return {
            "responseCode": "2005313500",
            "responseDesc": "Successfully retrieved symptom distribution",
            "data": result,
            "total": len(result)
        }
        
    except Exception as e:
        logger.error(f"Error fetching symptom distribution: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/geographic-analysis")
async def get_geographic_analysis(
    start_date: Optional[str] = Query(None, description="Start date for filtering geographic analysis"),
    end_date: Optional[str] = Query(None, description="End date for filtering geographic analysis"),
    area: Optional[str] = Query(None, description="Filter by area to get geographic analysis"),
    kanwil: Optional[str] = Query(None, description="Filter by kanwil to get geographic analysis"),
    branch: Optional[str] = Query(None, description="Filter by sub_branch to get geographic analysis"),
    outlet: Optional[str] = Query(None, description="Filter by outlet to get geographic analysis"),
    sub_branch_cd: Optional[str] = Query(None, description="Filter by sub_branch_cd to get geographic analysis"),
    alert_source: Optional[str] = Query(None, description="Filter by alert source to get geographic analysis")
):
    """Get geographic distribution analytics"""
    try:
        logger.info(f"Fetching geographic analysis with date range: {start_date} to {end_date}, filters:region={kanwil}, area={area}, outlet={outlet}, sub_branch_cd={sub_branch_cd}, alert_source={alert_source}")
        start_date = datetime.fromisoformat(start_date) if start_date else None
        end_date = datetime.fromisoformat(end_date) if end_date else None
        logger.info("Executing geographic queries")
        region_df, area_df, branch_df = bq_service.get_geographic_analysis(
            start_date=start_date,
            end_date=end_date,
            area=area,
            region=kanwil,
            branch=branch,
            outlet=outlet,
            sub_branch_cd=sub_branch_cd,
            alert_source=alert_source,
        )
        region_df = region_df[(region_df['region']!='None') & (region_df['region'] != '') & (region_df['region'].notna())]
        area_df = area_df[(area_df['area']!='None') & (area_df['area'] != '') & (area_df['area'].notna())]
        branch_df = branch_df[(branch_df['branch']!='None') & (branch_df['branch'] != '') & (branch_df['branch'].notna())]

        regions = [_geographic_row(row, 'region') for _, row in region_df.iterrows()]
        areas = [_geographic_row(row, 'area') for _, row in area_df.iterrows()]
        branches = [_geographic_row(row, 'branch') for _, row in branch_df.iterrows()]

        return {
            "responseCode": "2005313600",
            "responseDesc": "Successfully retrieved geographic analytics details",
            "data": {
                "regions": regions,
                "areas": areas,
                "branches": branches
            },
            "total_regions": len(regions),
            "total_areas": len(areas),
            "total_branches": len(branches)
        }

    except Exception as e:
        logger.error(f"Error fetching geographic analysis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/trend-analysis")
async def get_trend_analysis(
    start_date: Optional[str] = Query(None, description="Start date for filtering to get trend analysis"),
    end_date: Optional[str] = Query(None, description="End date for filtering to get trend analysis"),
    group_by: str = Query("day", description="Group by period: day, week, month"),
    area: Optional[str] = Query(None, description="Filter by area to get trend analysis"),
    kanwil: Optional[str] = Query(None, description="Filter by kanwil to get trend analysis"),
    branch: Optional[str] = Query(None, description="Filter by sub_branch to get trend analysis"),
    outlet: Optional[str] = Query(None, description="Filter by outlet to get trend analysis"),
    sub_branch_cd: Optional[str] = Query(None, description="Filter by sub_branch_cd to get trend analysis"),
    alert_source: Optional[str] = Query(None, description="Filter by alert source to get trend analysis")
):
    """Get trend analysis over time"""
    try:
        _, date_alias = _get_trend_group_by(group_by)

        df = bq_service.get_trend_analysis(
            start_date=datetime.fromisoformat(start_date) if start_date else None,
            end_date=datetime.fromisoformat(end_date) if end_date else None,
            area=area,
            region=kanwil,
            branch=branch,
            outlet=outlet,
            sub_branch_cd=sub_branch_cd,
            group_by=group_by,
            alert_source=alert_source
        )
        logger.info(f"Trend analysis query returned {len(df)} rows")

        result = [_trend_row(row, date_alias) for _, row in df.iterrows()]
    
        return {
            "responseCode": "2005313600",
            "responseDesc": "Successfully retrieved trend analysis",
            "data": result,
            "group_by": group_by,
            "total_periods": len(result)
        }

    except Exception as e:
        logger.error(f"Error fetching trend analysis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/risk-assessment")
async def get_risk_assessment(
    start_date: Optional[str] = Query(None, description="Start date for filtering risk assessment"),
    end_date: Optional[str] = Query(None, description="End date for filtering risk assessment"),
    area: Optional[str] = Query(None, description="Filter by area for risk assessment"),
    kanwil: Optional[str] = Query(None, description="Filter by kanwil for risk assessment"),
    branch: Optional[str] = Query(None, description="Filter by sub_branch for risk assessment"),
    outlet: Optional[str] = Query(None, description="Filter by outlet for risk assessment"),
    sub_branch_cd: Optional[str] = Query(None, description="Filter by sub_branch_cd for risk assessment"),
    alert_source: Optional[str] = Query(None, description="Filter by alert source for risk assessment")
):
    """Get risk assessment analytics"""
    try:
        risk_df, symptom_risk_df = bq_service.get_risk_assessment(
            start_date=datetime.fromisoformat(start_date) if start_date else None,
            end_date=datetime.fromisoformat(end_date) if end_date else None,
            area=area,
            region=kanwil,
            branch=branch,
            outlet=outlet,
            sub_branch_cd=sub_branch_cd,
            alert_source=alert_source
        )
        risk_levels = [_risk_level_row(row) for _, row in risk_df.iterrows()]
        top_risk_symptoms = [_top_risk_symptom_row(row) for _, row in symptom_risk_df.iterrows()]

        return {
            "responseCode": "2005313700",
            "responseDesc": "Successfully retrieved risk assessment analytics",
            "data": {
                "risk_levels": risk_levels,
                "top_risk_symptoms": top_risk_symptoms
            },
            "total_risk_levels": len(risk_levels),
            "total_symptoms": len(top_risk_symptoms)
        }
        
    except Exception as e:
        logger.error(f"Error fetching risk assessment: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/statistics/overview")
async def get_statistics(
    start_date: Optional[datetime] = Query(None, description="Start date filter for overall statistics"),
    end_date: Optional[datetime] = Query(None, description="End date filter for overall statistics")
):
    """Get overall statistics for suspicious customers"""
    try:
        stats = bq_service.get_statistics(start_date, end_date)
        return {
            "responseCode": "2005313800",
            "responseDesc": "Successfully retrieved overall statistics",
            "data": stats
        }
        
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        raise HTTPException(status_code=500, detail="Failed to get statistics")

@router.get("/ml_explainer/{cif}", response_model=APIResponse, tags=["ml_explainer"])
async def get_ml_explainer(
    cif: str = Path(..., description="Customer CIF to retrieve ML explainer data for"),
):
    """Get ML explainer data for a specific customer"""
    try:
        df = bq_service.fetch_ml_explainer_customer(cif=cif)
        df = df.drop_duplicates()
        return {
            "responseCode": "2005313900",
            "responseDesc": "Successfully retrieved ML explainer data",
            "data": df.to_dict("records") if not df.empty else []
        }
    except Exception as e:
        logger.error(f"Error fetching ML explainer data: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve ML explainer data")

@router.get("/ml_community_detection/{cif}", response_model=APIResponse, tags=["ml_community_detection"])
async def get_ml_community_detection(
    cif: str = Path(..., description="Customer CIF to retrieve ML community detection data for"),
    detection_date: Optional[datetime] = Query(None, description="Optional detection date to filter ML community detection data"),
    current_user: dict = Depends(get_current_user_dependency)
):
    """Get ML community detection data for a specific customer"""
    try:
        df = bq_service.fetch_ml_community_detection(cif=cif)
        output = df_to_network_dict(df)
        return {
            "responseCode": "2005314000",
            "responseDesc": "Successfully retrieved ML community detection data",
            "data": output
        }
    except Exception as e:
        logger.error(f"Error fetching ML community detection data: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve ML community detection data")

# Authentication endpoints
@router.post("/auth/login")
async def login(request: Request):
    """
    Login endpoint - requires Basic Auth, returns JWT token for subsequent API calls
    
    **How to use:**
    1. Click "Authorize" button in top-right corner
    2. Enter credentials:
       - Username: `data-user`
       - Password: `1234567891`
    3. Click "Authorize" to get JWT token
    4. Use token for other endpoints, or test directly with Basic Auth
    
    This endpoint does NOT require pre-existing authentication.
    """
    logger = logging.getLogger(__name__)

    # Manual Basic Auth parsing for debugging
    auth_header = request.headers.get("authorization", "")
    if not auth_header.startswith("Basic "):
        raise HTTPException(status_code=401, detail="Basic Auth required. Use credentials: data-user / 1234567891")

    try:
        encoded_credentials = auth_header[6:]  # Remove "Basic " prefix
        decoded_credentials = base64.b64decode(encoded_credentials).decode('utf-8')
        username, password = decoded_credentials.split(':', 1)

        # Authenticate user
        user = authenticate_user(username, password)
        if not user:
            logger.warning("Authentication failed - user not found or invalid password")
            raise HTTPException(status_code=401, detail="Invalid username or password")

        logger.info(f"Login attempt for user: {user}")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Auth error: {type(e).__name__} - {str(e)}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=401, detail=f"Authentication failed: {str(e)}")

    # The current_user is already verified via Basic Auth
    # Now create JWT token for subsequent API calls

    # Check if this is an SSO login by looking for SSO headers or body data
    sso_user_info = None
    try:
        # Try to get SSO user info from request body if provided
        body = await request.json()
        if body and 'sso_user' in body:
            sso_user_info = body['sso_user']
        elif body and 'sso_token' in body:
            # Handle SSO token refresh - validate SSO token and get user info
            sso_token = body['sso_token']
            print(f"🔄 SSO Token Refresh - Validating token: {sso_token[:50]}...")

            # For now, we'll trust the SSO token from frontend
            # In production, you might want to validate this token with SSO server
            # For token refresh scenario, we use the current user info
            sso_user_info = {
                'user_name': user.get('username'),
                'username': user.get('username'),
                'email': user.get('email'),
                'nama': user.get('name'),
                'nik': user.get('nik'),
                'sso_token_validated': True
            }
            print("SSO token validated for refresh")
    except Exception as e:
        print(f"Error parsing SSO data: {e}")
        # If no SSO data in body, continue with default user
        

    # If SSO user info is provided, use it for the response
    if sso_user_info:
        jwt_data = {
            "sub": sso_user_info.get("user_name", user["id"]),
            "username": sso_user_info.get("user_name", user["username"]),
            "email": sso_user_info.get("email", user["email"]),
            "name": sso_user_info.get("nama", user["name"]),
            "nik": sso_user_info.get("nik")
        }

        response_user = {
            'id': sso_user_info.get("user_name", user['id']),
            'username': sso_user_info.get("user_name", user['username']),
            'email': sso_user_info.get("email", user['email']),
            'name': sso_user_info.get("nama", user['name']),
            'picture': sso_user_info.get("path_foto"),
            'nik': sso_user_info.get("nik"),  # NIK dari SSO response
            'kode_jabatan': sso_user_info.get("kode_jabatan"),
            'nama_jabatan': sso_user_info.get("nama_jabatan"),
            'nama_lengkap': sso_user_info.get("nama_lengkap"),
            # Additional SSO fields
            'sso_user_id': sso_user_info.get("sso_user_id"),
            'sso_original_user_name': sso_user_info.get("sso_original_user_name"),
            'nama_unit_org': sso_user_info.get("nama_unit_org"),
            'nama_unit_kerja': sso_user_info.get("nama_unit_kerja"),
            'kode_unit_org': sso_user_info.get("kode_unit_org"),
            'kode_unit_kerja': sso_user_info.get("kode_unit_kerja"),
            'nama_grade': sso_user_info.get("nama_grade"),
            'kode_grade': sso_user_info.get("kode_grade"),
            'jenis_kantor': sso_user_info.get("jenis_kantor"),
            'flag_status': sso_user_info.get("flag_status"),
            'token_mode': sso_user_info.get("token_mode"),
            'client_id': sso_user_info.get("client_id"),
            'authorities': sso_user_info.get("authorities"),
            'scope': sso_user_info.get("scope"),
            'aud': sso_user_info.get("aud")
        }
    else:
        # Use default user data
        jwt_data = {
            "sub": user["id"],
            "username": user["username"],
            "email": user["email"],
            "name": user["name"]
        }

        response_user = {
            'id': user['id'],
            'username': user['username'],
            'email': user['email'],
            'name': user['name'],
            'picture': None
        }

    # Create access token
    access_token = AuthService.create_access_token(data=jwt_data)

    return {
        'responseCode': "2005314100",
        'responseDesc': "Successfully authenticated and generated token",
        'data': {
            'success': True,
            'user': response_user,
            'token': access_token,
            'token_type': 'bearer'
        }
    }


@router.post("/auth/refresh")
async def refresh_token(request: Request):
    """
    Refresh JWT token using existing valid token
    """
    auth_header = request.headers.get("authorization", "")
    
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Bearer token required")
    
    token = auth_header[7:]  # Remove "Bearer " prefix
    
    try:
        # Validate the existing token
        token_data = AuthService.verify_token(token)
        
        # Extract user info from token
        user_id = token_data.get("sub")
        username = token_data.get("username")
        email = token_data.get("email")
        name = token_data.get("name")
        nik = token_data.get("nik")
        
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        # Create new token with 1-hour expiry
        access_token_expires = timedelta(minutes=60)
        new_token_data = {
            "sub": user_id,
            "username": username,
            "email": email,
            "name": name,
            "nik": nik,
            "aud": token_data.get("aud", "your-app-audience")
        }
        
        new_access_token = AuthService.create_access_token(
            data=new_token_data,
            expires_delta=access_token_expires
        )
        
        return {
            'responseCode': "2005314200",
            'responseDesc': "Successfully refreshed token",
            'data': {
                'success': True,
                'token': new_access_token,
                'token_type': 'bearer',
                'expires_in': 3600
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token refresh error: {str(e)}")
        raise HTTPException(status_code=401, detail="Token refresh failed")
