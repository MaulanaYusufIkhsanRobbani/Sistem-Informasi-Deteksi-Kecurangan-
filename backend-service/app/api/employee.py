"""Employee API endpoints"""
import logging
import os
import pandas as pd
import numpy as np
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query, Depends, Request, Body, Path

from ..models import (
    APIResponse,
    CaseStatusUpdate,
    SuspiciousEmployee,
    EmployeeListResponse,
    EmployeeCaseID,
    EmployeeCaseIDListResponse
)
from ..services.bigquery_service import BigQueryService
from ..services.bigquery_service import clean_dataframe_for_json
from ..services.auth_service import get_current_user_dependency
from ..models import UserMngt, UserUpdateRequest
# from ..services.pg_service import PostgreSQLService
from ..services.auth_service import authenticate_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/employees", tags=["employees"])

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

# Handling timestamp datatype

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

def _build_geographic_query(field, alias, where_clause):
    return f"""
        SELECT
            {field} as {alias},
            COUNT(*) as count,
            COUNT(DISTINCT a.nik_pendek) as unique_employees
            --tingkat_risiko
        FROM {TABLE_ENV}-datamart_audit.dm_tbl_sidik_det_suspicious_emp a
        LEFT JOIN {TABLE_ENV}-datamart_audit.dm_det_vt_lookup_branch b
        ON a.sub_branch_cd=b.sub_branch_cd
        {where_clause}
        GROUP BY {field}
        --, tingkat_risiko
        ORDER BY count DESC
        """


def _geographic_row(row, name_key):
    return {
        name_key: str(row.get(name_key, '')),
        'count': _safe_int(row.get('count')),
        'unique_employees': _safe_int(row.get('unique_employees')),
        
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
        'unique_employees': _safe_int(row.get('unique_employees')),
        'unique_symptoms': _safe_int(row.get('unique_symptoms')),
    }


def _risk_level_row(row):
    return {
        'tingkat_risiko': str(row.get('tingkat_risiko', '')),
        'count': _safe_int(row.get('count')),
        'unique_employees': _safe_int(row.get('unique_employees')),
        'avg_skor_risiko': _safe_float(row.get('avg_skor_risiko')),
        'total_skor_risiko': _safe_float(row.get('total_skor_risiko')),
        'min_skor_risiko': _safe_float(row.get('min_skor_risiko')),
        'max_skor_risiko': _safe_float(row.get('max_skor_risiko')),
    }


def _top_risk_symptom_row(row):
    return {
        'symptoms': str(row.get('symptoms', '')),
        'count': _safe_int(row.get('count')),
        'avg_skor_risiko': _safe_float(row.get('avg_skor_risiko')),
        'total_skor_risiko': _safe_float(row.get('total_skor_risiko')),
        'max_skor_risiko': _safe_float(row.get('max_skor_risiko')),
    }



@router.get("/symptoms")
async def get_symptom_list():
    """Get distinct list of symptoms from suspicious employees table"""
    try:
        # Query to get distinct symptoms from bigquery
        query = f"""
        SELECT DISTINCT symptoms
        FROM {TABLE_ENV}-datamart_audit.dm_tbl_sidik_det_suspicious_emp
        WHERE symptoms IS NOT NULL 
        ORDER BY symptoms
        """

        df = bq_service.execute_query(query)
        # df = pg_service.get_symptoms_list_employees()

        if df.empty:
            symptoms_list = []
        else:
            symptoms_list = df['symptoms'].dropna().unique().tolist()

        return {
            "responseCode": "2005312101",
            "responseDesc": "Successfully retrieved symptom list",
            'data': {
                'symptoms': symptoms_list,
                'count': len(symptoms_list)
            }
        }

    except Exception as e:
        logger.error(f"Error getting symptom list: {e}")
        raise HTTPException(status_code=500, detail="Failed to get symptom list")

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




@router.get("/", response_model=EmployeeListResponse)
async def get_suspicious_employees(
    page: int = Query(1, ge=1, description="Page number to get suspicious employees"),
    page_size: int = Query(20, ge=1, description="Number of items per page to get suspicious employees"),
    start_date: Optional[datetime] = Query(None, description="Start date filter to get suspicious employees"),
    end_date: Optional[datetime] = Query(None, description="End date filter to get suspicious employees"),
    symptoms: Optional[str] = Query(None, description="Filter by symptom type to get suspicious employees"),
    sub_branch_cd: Optional[str] = Query(None, description="Filter by sub branch cd to get suspicious employees"),
    branch_code: Optional[str] = Query(None, description="Filter by sub branch cd to get suspicious employees"),
    area: Optional[str] = Query(None, description="Filter by area to get suspicious employees"),
    region: Optional[str] = Query(None, description="Filter by region to get suspicious employees"),
    branch: Optional[str] = Query(None, description="Filter by branch name to get suspicious employees"),
    sub_branch: Optional[str] = Query(None, description="Filter by sub branch name to get suspicious employees"),
    tingkat_risiko: Optional[str] = Query(None, description="Filter by tingkat risiko to get suspicious employees"),
    alert_source: Optional[str] = Query(None, description="Filter by alert source to get suspicious employees"),
    nik_pendek: Optional[str] = Query(None, description="Filter by search term (case-insensitive) to get suspicious employees")
):
    """Get list of suspicious employees with filtering and pagination"""
    try:
        # Calculate offset
        offset = (page - 1) * page_size
        
        # Fetch data from BigQuery
        df = bq_service.fetch_suspicious_employees(
            start_date=start_date,
            end_date=end_date,
            symptoms=symptoms,
            sub_branch_cd=branch_code or sub_branch_cd,
            area_nm=area,
            region_nm=region,
            branch_nm=branch,
            sub_branch_nm=sub_branch,
            alert_source=alert_source,
            nik_pendek=nik_pendek,
            tingkat_risiko=tingkat_risiko,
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
                "responseCode": "2005312201",
                "responseDesc": "Successfully retrieved empty employee list",
                "data": {
                    "employees": [],
                    "total_count": 0,
                    "page": page,
                    "page_size": page_size,
                    "total_pages": 0
                }
            }

        # Convert to SuspiciousEmployee models
        employee_models = []
        for _, row in df.iterrows():
            record = normalize_numpy(row.to_dict())
            record = sanitize_record_values(record)
            try:
                employee_models.append(SuspiciousEmployee(**record))
            except Exception as e:
                logger.warning(f"Failed to convert employee record: {e}")
                continue
        
        logger.info(f"Successfully retrieved {len(employee_models)} employees")
        
        total_count = bq_service.fetch_suspicious_employees_count(
            start_date=start_date,
            end_date=end_date,
            symptoms=symptoms,
            sub_branch_cd=sub_branch_cd,
            area_nm=area,
            region_nm=region,
            branch_nm=branch,
            sub_branch_nm=sub_branch,
            tingkat_risiko=tingkat_risiko,
            alert_source=alert_source,
            nik_pendek=nik_pendek,
        )
        total_pages = (total_count + page_size - 1) // page_size
        employee_dicts = [emp.model_dump() for emp in employee_models]

        return {
            "responseCode": "2005312301",
            "responseDesc": "Successfully retrieved employee list",
            "data": {
                "employees": employee_dicts,
                "total_count": total_count,
                "page": page,
                "page_size": page_size,
                "total_pages": total_pages
            }
        }
        
    except Exception as e:
        logger.error(f"Error fetching suspicious employees: {e}")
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
    current_case = bq_service.get_case_id_employees(case_id) #penyebab kenapa spi nda bisa ubah eskalasi krn pake bq_service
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
        responseCode="2005312401",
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

@router.get("/caseid", response_model=EmployeeCaseIDListResponse)
async def fetch_caseid_employees(
    current_user: dict = Depends(get_current_user_dependency),
    page: int = Query(1, ge=1, description="Page number to fetch case ID list"),
    page_size: int = Query(20, ge=1, description="Number of items per page to fetch case ID list"), 
    start_date: Optional[datetime] = Query(None, description="Start date filter to fetch case ID list"),
    end_date: Optional[datetime] = Query(None, description="End date filter to fetch case ID list"),
    case_id: Optional[str] = Query(None, description="Filter by case_id to fetch case ID list"),
    nik_pendek: Optional[str] = Query(None, description="Filter by nik_pendek to fetch case ID list"),
    symptoms: Optional[str] = Query(None, description="Filter by symptom type to fetch case ID list"),
    kode_outlet: Optional[str] = Query(None, description="Filter by kode outlet to fetch case ID list"),
    area_nm: Optional[str] = Query(None, description="Filter by area to fetch case ID list"),
    region_nm: Optional[str] = Query(None, description="Filter by region to fetch case ID list"),
    branch_nm: Optional[str] = Query(None, description="Filter by branch name to fetch case ID list"),
    sub_branch_nm: Optional[str] = Query(None, description="Filter by sub branch name to fetch case ID list"),
    sub_branch_cd: Optional[str] = Query(None, description="Filter by sub branch code to fetch case ID list"),
    tingkat_risiko: Optional[str] = Query(None, description="Filter by tingkat risiko to fetch case ID list"),
    jumlah_symptoms: Optional[str] = Query(None, description="Filter by jumlah symptoms to fetch case ID list"),
    status: Optional[str] = Query(None, description="Filter by status to fetch case ID list"),
    assignee: Optional[str] = Query(None, description="Filter by assignee to fetch case ID list"),
    log_id: Optional[str] = Query(None, description="Filter by log ID to fetch case ID list"),
    keterangan: Optional[str] = Query(None, description="Filter by keterangan to fetch case ID list"),
    update_time: Optional[datetime] = Query(None, description="Filter by update time to fetch case ID list")
):
    """Get list of suspicious employees case IDs with filtering and pagination"""
    try:
        # Calculate offset
        offset = (page - 1) * page_size
        
        # Fetch data from BigQuery
        df = bq_service.fetch_caseid_employees(
            start_date=start_date,
            end_date=end_date,
            symptoms=symptoms,
            nik_pendek=nik_pendek,
            case_id=case_id,
            kode_outlet=kode_outlet,
            area_nm=area_nm,
            region_nm=region_nm,
            branch_nm=branch_nm,
            sub_branch_nm=sub_branch_nm,
            sub_branch_cd=sub_branch_cd,
            tingkat_risiko=tingkat_risiko,
            jumlah_symptoms=jumlah_symptoms,
            status=status,
            assignee=assignee,
            log_id=log_id,
            update_time=update_time,
            keterangan=keterangan,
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
                "responseCode": "2005312501",
                "responseDesc": "Successfully retrieved empty case ID list",
                "data": {
                    "employees": [],
                    "total_count": 0,
                    "page": page,
                    "page_size": page_size,
                    "total_pages": 0
                }
            }

        # Convert to EmployeeCaseID models
        case_models = []
        for _, row in df.iterrows():
            record = normalize_numpy(row.to_dict())
            record = sanitize_record_values(record)
            try:
                case_models.append(EmployeeCaseID(**record))
            except Exception as e:
                logger.warning(f"Failed to convert case record: {e}")
                continue

        logger.info(f"Successfully converted {len(case_models)} employees")
        
        total_count = bq_service.get_caseid_count_employees(
            start_date=start_date,
            end_date=end_date,
            symptoms=symptoms,
            nik_pendek=nik_pendek,
            case_id=case_id,
            kode_outlet=kode_outlet,
            area_nm=area_nm,
            region_nm=region_nm,
            branch_nm=branch_nm,
            sub_branch_nm=sub_branch_nm,
            sub_branch_cd=sub_branch_cd,
            tingkat_risiko=tingkat_risiko,
            jumlah_symptoms=jumlah_symptoms,
            status=status,
            assignee=assignee,
            update_time=update_time,
            keterangan=keterangan
        )
        total_pages = (total_count + page_size - 1) // page_size
        employee_dicts = [case.model_dump() for case in case_models]

        return {
            "responseCode": "2005312601",
            "responseDesc": "Successfully retrieved case ID list",
            "data": {
                "employees": employee_dicts,
                "total_count": total_count,
                "page": page,
                "page_size": page_size,
                "total_pages": total_pages
            }
        }
        
    except Exception as e:
        logger.error(f"Error fetching suspicious employees: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/caseid/{case_id}/log",
    response_model=APIResponse,
    tags=["employees"]
)
async def get_case_log(
    case_id: str = Path(..., description="The unique ID of the case to retrieve logs for", min_length=1),
    current_user: dict = Depends(get_current_user_dependency)
):
    try:
        logs = bq_service.fetch_case_log_employees(case_id)
        if logs is None:
            raise HTTPException(
                status_code=404,
                detail=f"Logs untuk case_id '{case_id}' tidak ditemukan"
            )
        if isinstance(logs, pd.DataFrame):
            logs = logs.to_dict("records")
        return APIResponse(
            responseCode="2005312701",
            responseDesc="Successfully retrieved case logs",
            data=logs
        )
    except HTTPException as e:
        logger.error(f"Error in get_case_log endpoint: {e.detail}")
        return APIResponse(
            responseCode="4005312701",
            responseDesc=str(e.detail),
            data=None
            
        )
    except Exception as e:
        logger.error(f"Error in get_case_log endpoint: {e}")
        return APIResponse(
            responseCode="4005312701",
            responseDesc="Failed to retrieve case logs.",
            data=None
            
        )


@router.patch(
    "/caseid/{case_id}/status",
    response_model=APIResponse,
    tags=["employees"]
)
async def update_case_status_endpoint(
    case_id: str = Path(..., description="The unique ID of the case to update", min_length=1),
    status_update: CaseStatusUpdate = Body(...),
    current_user: dict = Depends(get_current_user_dependency),
    user_role: Optional[str] = Query(None, description="Role of the user making the request"),
    user_nik: Optional[str] = Query(None, description="NIK of the user making the request"),
    log_id: Optional[str] = Query(None, description="Optional log ID for the update operation")
):
    """Update case status for employees"""
    new_status_str = status_update.status.value
    new_keterangan_str = status_update.keterangan
    new_assignee_str = getattr(status_update, 'assignee', None)

    try:
        _validate_employee_update_identity(current_user)
        details = _get_employee_case_status_details(case_id)
        _validate_status_transition(user_role, details["old_status"], new_status_str)
        _save_employee_case_status(
            case_id, new_status_str, new_keterangan_str, new_assignee_str,
            details, user_nik, user_role, log_id
        )
        return _build_employee_status_response(
            case_id, new_status_str, new_keterangan_str, new_assignee_str,
            details, user_nik, user_role, log_id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in update_case_status endpoint: {e}")
        raise HTTPException(status_code=500, detail="Failed to update case status.")


def _validate_employee_update_identity(current_user):
    username = current_user.get("username")
    email = current_user.get("email")
    if not username and not email:
        raise HTTPException(
            status_code=401,
            detail="username atau email tidak ditemukan dalam authentication context"
        )


def _get_employee_case_status_details(case_id):
    current_case = _get_case_or_404(case_id)
    return {
        "old_status": current_case.get("status") or "null",
        "old_keterangan": current_case.get("keterangan") or "null",
        "old_assignee": current_case.get("assignee") or "null",
        "update_time": datetime.now()
    }


def _save_employee_case_status(case_id, new_status, new_keterangan, new_assignee, details, user_nik, user_role, log_id):
    updated = bq_service.update_case_status_employees(
        case_id=case_id,
        new_status=new_status,
        new_keterangan=new_keterangan,
        new_assignee=new_assignee
    )
    if not updated:
        raise HTTPException(
            status_code=500,
            detail="Failed to update case status in database"
        )

    logged = bq_service.insert_case_log_employees(
        case_id=case_id,
        old_status=details["old_status"],
        new_status=new_status,
        old_keterangan=details["old_keterangan"],
        new_keterangan=new_keterangan,
        old_assignee=details["old_assignee"],
        new_assignee=new_assignee or "null",
        updated_by=user_nik,
        updated_by_role=user_role,
        update_time=details["update_time"],
        log_id=log_id
    )
    if not logged:
        raise HTTPException(status_code=500, detail="Failed to insert case log")


def _build_employee_status_response(case_id, new_status, new_keterangan, new_assignee, details, user_nik, user_role, log_id):
    return _build_case_status_response(
        case_id=case_id,
        old_status=details["old_status"],
        new_status=new_status,
        old_keterangan=details["old_keterangan"],
        new_keterangan=new_keterangan,
        old_assignee=details["old_assignee"],
        new_assignee=new_assignee or "null",
        updated_by=user_nik,
        updated_by_role=user_role,
        update_time=details["update_time"],
        log_id=log_id
    )

@router.get("/details/table/{nik_pendek}")
async def get_employee_details_table(
    current_user: dict = Depends(get_current_user_dependency),
    nik_pendek: str = Path(..., description="NIK pendek to fetch details for employee")
):
    """Get detailed information for a specific employee based on nik_pendek"""
    try:
        details = bq_service.fetch_employees_details_table(
            nik_pendek=nik_pendek
            )
        if details is None or details.empty:
            raise HTTPException(status_code=404, detail=f"Employee details not found for NIK pendek '{nik_pendek}'")

        return {
            "responseCode": "2005312801",
            "responseDesc": "Successfully retrieved employee details",
            "data": details.to_dict(orient='records')
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error fetching employee details for NIK pendek %s ", e)
        raise HTTPException(status_code=500, detail="Failed to fetch employee details")



@router.get("/details/{nik_pendek}")
async def get_employee_details(
    current_user: dict = Depends(get_current_user_dependency),
    nik_pendek: str = Path(..., description="NIK pendek to fetch details for employee")
):
    """Get detailed information for a specific employee based on nik_pendek"""
    try:
        details = bq_service.fetch_suspicious_employees(
            nik_pendek=nik_pendek
            )
        if details is None or details.empty:
            raise HTTPException(status_code=404, detail=f"Employee details not found for NIK pendek '{nik_pendek}'")

        return {
            "responseCode": "2005312901",
            "responseDesc": "Successfully retrieved employee details",
            "data": details.to_dict(orient='records')
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error fetching employee details for NIK pendek %s ", e)
        raise HTTPException(status_code=500, detail="Failed to fetch employee details")


@router.get("/up_kontrak/{terkahir_proses}")
async def get_up_kontrak(
    current_user: dict = Depends(get_current_user_dependency),
    terkahir_proses: str = Path(..., description="Terakhir proses to fetch UP kontrak for employee")
):
    """Get UP kontrak for a specific employee based on terkahir_proses"""
    try:
        up_kontrak = bq_service.fetch_employees_details_up_kontrak(terkahir_proses=terkahir_proses)
        if up_kontrak is None:
            return {
            "responseCode": "2005313001",
            "responseDesc": "Successfully retrieved empty UP kontrak",
            "data": {
                "harian": [],
                "mingguan": [],
                "bulanan": []
            }
        }
        
        up_kontrak['terakhir_date'] = pd.to_datetime(up_kontrak['terakhir_date'], errors='coerce')
        up_kontrak = up_kontrak.dropna(subset=['terakhir_date'])
        up_kontrak = up_kontrak.set_index(pd.DatetimeIndex(up_kontrak['terakhir_date']))
        up_kontrak = up_kontrak.drop('terakhir_date', axis=1)
        up_kontrak_weekly = up_kontrak[['jumlah_kontrak', 'total_up']].resample('W').sum()
        up_kontrak_monthly = up_kontrak[['jumlah_kontrak', 'total_up']].resample('M').sum()
        up_kontrak = up_kontrak.reset_index().to_dict(orient='records')
        up_kontrak_weekly = up_kontrak_weekly.reset_index().to_dict(orient='records')
        up_kontrak_monthly = up_kontrak_monthly.reset_index().to_dict(orient='records')         
        return {
            "responseCode": "2005313001",
            "responseDesc": "Successfully retrieved UP kontrak",
            "data": {
                "harian": up_kontrak,
                "mingguan": up_kontrak_weekly,
                "bulanan": up_kontrak_monthly
            }
        }
    except HTTPException:
        logger.error("UP kontrak not found for nik pendek ")
        raise HTTPException(status_code=404, detail=f"UP kontrak not found for nik pendek '{terkahir_proses}'")
    except Exception as e:
        logger.error(f"Error fetching UP kontrak for nik pendek: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch UP kontrak")

@router.get("/bj/{terkahir_proses}")
async def get_bj(
    current_user: dict = Depends(get_current_user_dependency),
    terkahir_proses: str = Path(..., description="Terakhir proses to fetch barang jaminan for employee")
):
    """Get barang jaminan for a specific employee based on terkahir_proses"""
    try:
        barang_jaminan = bq_service.fetch_employees_details_bj(terkahir_proses=terkahir_proses)
        if barang_jaminan is None:
            return {
            "responseCode": "2005313101",
            "responseDesc": "Successfully retrieved empty barang jaminan",
            "data": {
                "harian": [],
                "mingguan": [],
                "bulanan": []
            }
        }
        
        barang_jaminan['terakhir_date'] = pd.to_datetime(barang_jaminan['terakhir_date'], errors='coerce')
        barang_jaminan = barang_jaminan.dropna(subset=['terakhir_date'])
        barang_jaminan = barang_jaminan.set_index(pd.DatetimeIndex(barang_jaminan['terakhir_date']))
        barang_jaminan = barang_jaminan.drop('terakhir_date', axis=1)
        barang_jaminan_weekly = barang_jaminan[['tot_bj']].resample('W').sum()
        barang_jaminan_monthly = barang_jaminan[['tot_bj']].resample('M').sum()
        barang_jaminan = barang_jaminan.reset_index().to_dict(orient='records')
        barang_jaminan_weekly = barang_jaminan_weekly.reset_index().to_dict(orient='records')
        barang_jaminan_monthly = barang_jaminan_monthly.reset_index().to_dict(orient='records')         
        
    
        return {
            "responseCode": "2005313101",
            "responseDesc": "Successfully retrieved barang jaminan",
            "data": {
                "harian": barang_jaminan,
                "mingguan": barang_jaminan_weekly,
                "bulanan": barang_jaminan_monthly
            }
        }
    except HTTPException:
        logger.error("Barang jaminan not found for Terakhir Proses")
        raise HTTPException(status_code=404, detail=f"Barang jaminan not found for Terakhir Proses '{terkahir_proses}'")
    except Exception as e:
        logger.error(f"Error fetching barang jaminan for Terakhir Proses {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch barang jaminan")

@router.get("/credit-data/{nik_pendek}")
async def fetch_credit_data(
    current_user: dict = Depends(get_current_user_dependency),
    nik_pendek: str = Path(..., description="NIK pendek to fetch credit data for employee"),
    start_date: Optional[datetime] = Query(None, description="Start date filter to fetch credit data for employee"),
    end_date: Optional[datetime] = Query(None, description="End date filter to fetch credit data for employee")
):
    """Fetch credit data for given CIFs from both sources"""

    if not nik_pendek:
        return {
            "responseCode": "2005313201",
            "responseDesc": "No nik_pendek provided",
            "data": []
        }

    # Date filter
    date_filter = ""
    if start_date and end_date:
        date_filter = f"""
            AND tgl_transaksi >= TIMESTAMP('{start_date.isoformat()}')
            AND tgl_transaksi <= TIMESTAMP('{end_date.isoformat()}')
        """
    elif start_date:
        date_filter = f"AND tgl_transaksi >= TIMESTAMP('{start_date.isoformat()}')"
    elif end_date:
        date_filter = f"AND tgl_transaksi <= TIMESTAMP('{end_date.isoformat()}')"


    # Historical credit data from PGD
    historical_query = f"""
    select distinct *
    from {TABLE_ENV}-datamart_audit.dm_tbl_emp_detail
        where create_by = '{nik_pendek}' or update_by = '{nik_pendek}'
        {date_filter.replace('tgl_transaksi', 'CAST(tgl_transaksi AS TIMESTAMP)')}
        

    """

    try:
        # Fetch from PGD using BigQueryService client
        pgd_client = bq_service.get_client('pgd')

        df_historical = pgd_client.query(historical_query).to_dataframe()


        # Handle BigQuery data type conversion issues for credit data
        credit_numeric_fields = ['nilai_up']
        for field in credit_numeric_fields:
            if field in df_historical.columns:
                df_historical[field] = pd.to_numeric(df_historical[field], errors='coerce')

        df_historical = clean_dataframe_for_json(df_historical)

        logger.info(f"Fetched {len(df_historical)} credit records")
        response = {
            "responseCode": "2005313301",
            "responseDesc": "Successfully retrieved credit data",
            "data": df_historical.to_dict(orient='records')
        }
        return response

    except Exception as e:
        logger.error(f"Error fetching credit data: {e}")
        return {
            "responseCode": "4005313301",
            "responseDesc": "Error fetching credit data",
            "data": []
        }

@router.get("/credit-data-nasabah/{cif}")
async def fetch_credit_data(
    current_user: dict = Depends(get_current_user_dependency),
    cif: str = Path(..., description="CIF to fetch credit data for"),
    start_date: Optional[datetime] = Query(None, description="Start date filter to fetch credit data for employee"),
    end_date: Optional[datetime] = Query(None, description="End date filter to fetch credit data for employee")
):
    """Fetch credit data for given CIFs from both sources"""

    if not cif:
        return {
            "responseCode": "2005313401",
            "responseDesc": "No CIF provided",
            "data": []
        }

    # Date filter
    date_filter = ""
    if start_date and end_date:
        date_filter = f"""
            AND tgl_transaksi >= TIMESTAMP('{start_date.isoformat()}')
            AND tgl_transaksi <= TIMESTAMP('{end_date.isoformat()}')
        """
    elif start_date:
        date_filter = f"AND tgl_transaksi >= TIMESTAMP('{start_date.isoformat()}')"
    elif end_date:
        date_filter = f"AND tgl_transaksi <= TIMESTAMP('{end_date.isoformat()}')"


    # Historical credit data from PGD
    historical_query = f"""
    SELECT DISTINCT
            cif,
            up AS nilai_up,
            tgl_transaksi,
            no_kontrak, 
            sub_branch_cd as kode_outlet,
            sub_branch_nm as nama_outlet,
            branch_nm,
            area_nm,
            region_nm,
            'historical' as source_type,
            case
                when status_rek = '4' then 'Aktif'
                when status_rek = '0' then 'Tidak Aktif'
                when status_rek = '1' then 'Dalam Proses'
                when status_rek = '2' then 'Dalam Proses'
                when status_rek = '3' then 'Dibatalkan'
                when status_rek = '7' then 'Konfirmasi'
                when status_rek = '8' then 'Hapus Buku'
                else ''
            end as status_rek,
            --status_rek,
            tgl_lunas,
            symptoms
        FROM
            {TABLE_ENV}-datamart_audit.dm_tbl_sidik_kredit
        WHERE
            cif = '{cif}'
            AND cif IS NOT NULL
            AND no_kontrak IS NOT NULL
            AND up IS NOT NULL
            AND up != 0
            AND tgl_transaksi IS NOT NULL
                {date_filter.replace('tgl_transaksi', 'CAST(tgl_transaksi AS TIMESTAMP)')}
        

    """

    try:
        # Fetch from PGD using BigQueryService client
        pgd_client = bq_service.get_client('pgd')

        df_historical = pgd_client.query(historical_query).to_dataframe()

        

        # Handle BigQuery data type conversion issues for credit data
        credit_numeric_fields = ['nilai_up']
        for field in credit_numeric_fields:
            if field in df_historical.columns:
                df_historical[field] = pd.to_numeric(df_historical[field], errors='coerce')

        df_historical = clean_dataframe_for_json(df_historical)

        logger.info(f"Fetched {len(df_historical)} credit records")
        response = {
            "responseCode": "2005313401",
            "responseDesc": "Successfully retrieved credit data",
            "data": df_historical.to_dict(orient='records')
        }
        return response

    except Exception as e:
        logger.error(f"Error fetching credit data: {e}")
        return {
            "responseCode": "4005313401",
            "responseDesc": "Error fetching credit data",
            "data": []
        }

@router.get("/ml_explainer/{nik_pendek}")
async def get_ml_explainer(
    current_user: dict = Depends(get_current_user_dependency),
    nik_pendek: str = Path(..., description="NIK pendek to fetch ML explainer for employee")
):
    """Get ML explainer information for a specific employee based on nik_pendek"""
    try:
        explainer = bq_service.fetch_ml_explainer(nik_pendek=nik_pendek)
        if explainer is None:
            raise HTTPException(status_code=404, detail=f"ML explainer not found for NIK pendek '{nik_pendek}'")

        return {
            "responseCode": "2005313501",
            "responseDesc": "Successfully retrieved ML explainer",
            "data": explainer
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error fetching ML explainer for NIK pendek %s ", e)
        raise HTTPException(status_code=500, detail="Failed to fetch ML explainer")

@router.get("/analytics/symptoms-distribution")
async def get_symptom_distribution(
    current_user: dict = Depends(get_current_user_dependency),
    start_date: Optional[datetime] = Query(None, description="Start date filter for symptoms distribution"),
    end_date: Optional[datetime] = Query(None, description="End date filter for symptoms distribution"),
    kanwil: Optional[str] = Query(None, description="Filter by kanwil for symptoms distribution"),
    area: Optional[str] = Query(None, description="Filter by area for symptoms distribution"),
    region: Optional[str] = Query(None, description="Filter by region for symptoms distribution"),
    sub_branch: Optional[str] = Query(None, description="Filter by sub_branch for symptoms distribution"),
    outlet: Optional[str] = Query(None, description="Filter by outlet for symptoms distribution"),
    sub_branch_cd: Optional[str] = Query(None, description="Filter by sub_branch_cd for symptoms distribution"),
    alert_source: Optional[str] = Query(None, description="Filter by alert source for symptoms distribution")
):
    """Get distribution of symptoms among suspicious employees"""
    try:
        logger.info(f"Fetching symptoms distribution with date range: {start_date} to {end_date}, filters: kanwil={kanwil}, area={area}, region={region}, sub_branch={sub_branch}, outlet={outlet}, sub_branch_cd={sub_branch_cd}, alert_source={alert_source}")
        distribution = bq_service.get_symptom_distribution_employees(
            start_date=start_date,
            end_date=end_date,
            area=area,
            region=kanwil,
            branch=sub_branch,
            outlet=outlet,
            sub_branch_cd=sub_branch_cd,
            alert_source=alert_source
        )
        distribution[['count']] = distribution[['count']].astype(object)
        distribution[['unique_employees']] = distribution[['unique_employees']].astype(object)

        return {
            "responseCode": "2005313601",
            "responseDesc": "Successfully retrieved symptoms distribution",
            "data": distribution
        }

    except Exception as e:
        logger.error(f"Error getting symptoms distribution: {e}")
        raise HTTPException(status_code=500, detail="Failed to get symptoms distribution")

@router.get("/analytics/geographic-analysis")
async def get_geographic_analysis(
    current_user: dict = Depends(get_current_user_dependency),
    start_date: Optional[datetime] = Query(None, description="Start date filter for geographic analysis"),
    end_date: Optional[datetime] = Query(None, description="End date filter for geographic analysis"),
    area: Optional[str] = Query(None, description="Filter by area for geographic analysis"),
    kanwil: Optional[str] = Query(None, description="Filter by kanwil for geographic analysis"),
    region: Optional[str] = Query(None, description="Filter by region for geographic analysis"),
    sub_branch: Optional[str] = Query(None, description="Filter by sub_branch for geographic analysis"),
    outlet: Optional[str] = Query(None, description="Filter by outlet for geographic analysis"),
    sub_branch_cd: Optional[str] = Query(None, description="Filter by sub_branch_cd for geographic analysis"),
    alert_source: Optional[str] = Query(None, description="Filter by alert source for geographic analysis")
):
    """Get geographic analysis of suspicious employees"""
    try:
        logger.info("Executing geographic queries")
        region_df, area_df, branch_df = bq_service.get_geographic_analysis_employees(
            start_date=start_date,
            end_date=end_date,
            area=area,
            region=kanwil,
            branch=sub_branch,
            outlet=outlet,
            sub_branch_cd=sub_branch_cd,
            alert_source=alert_source
        )
        regions = [_geographic_row(row, 'region') for _, row in region_df.iterrows()]
        areas = [_geographic_row(row, 'area') for _, row in area_df.iterrows()]
        branches = [_geographic_row(row, 'branch') for _, row in branch_df.iterrows()]

        return {
            "responseCode": "2005313701",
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
        logger.error(f"Error getting geographic analysis: {e}")
        raise HTTPException(status_code=500, detail="Failed to get geographic analysis")

@router.get("/analytics/trend-analysis")
async def get_trend_analysis(
    current_user: dict = Depends(get_current_user_dependency),
    start_date: Optional[datetime] = Query(None, description="Start date filter for trend analysis"),
    end_date: Optional[datetime] = Query(None, description="End date filter for trend analysis"),
    group_by: Optional[str] = Query('day', description="Group by period for trend analysis (day, week, month)"),
    kanwil: Optional[str] = Query(None, description="Filter by kanwil for trend analysis"),
    area: Optional[str] = Query(None, description="Filter by area for trend analysis"),
    region: Optional[str] = Query(None, description="Filter by region for trend analysis"),
    sub_branch: Optional[str] = Query(None, description="Filter by sub_branch for trend analysis"),
    outlet: Optional[str] = Query(None, description="Filter by outlet for trend analysis"),
    sub_branch_cd: Optional[str] = Query(None, description="Filter by sub_branch_cd for trend analysis"),
    alert_source: Optional[str] = Query(None, description="Filter by alert source for trend analysis")
):
    """Get trend analysis of suspicious employees over time"""
    try:
        logger.info(f"Fetching trend analysis with date range: {start_date} to {end_date}, group_by: {group_by}, filters: kanwil={kanwil}, area={area}, region={region}, sub_branch={sub_branch}, outlet={outlet}, sub_branch_cd={sub_branch_cd}, alert_source={alert_source}")
        _, date_alias = _get_trend_group_by(group_by)
        trend_data = bq_service.get_trend_analysis_employees(
            start_date=start_date,
            end_date=end_date,
            group_by=group_by,
            area=area,
            region=kanwil,
            branch=sub_branch,
            outlet=outlet,
            sub_branch_cd=sub_branch_cd,
            alert_source=alert_source
        )
        
        trends = [_trend_row(row, date_alias) for _, row in trend_data.iterrows()]

        return {
            "responseCode": "2005313801",
            "responseDesc": "Successfully retrieved trend analysis",
            "data": trends,
            "total_periods": len(trends)
        }

    except Exception as e:
        logger.error(f"Error getting trend analysis: {e}")
        raise HTTPException(status_code=500, detail="Failed to get trend analysis")

@router.get("/analytics/risk-assessment")
async def get_risk_assessment(
    current_user: dict = Depends(get_current_user_dependency),
    start_date: Optional[datetime] = Query(None, description="Start date filter for risk assessment"),
    end_date: Optional[datetime] = Query(None, description="End date filter for risk assessment"),
    kanwil: Optional[str] = Query(None, description="Filter by kanwil for trend analysis"),
    area: Optional[str] = Query(None, description="Filter by area for trend analysis"),
    region: Optional[str] = Query(None, description="Filter by region for trend analysis"),
    sub_branch: Optional[str] = Query(None, description="Filter by sub_branch for trend analysis"),
    outlet: Optional[str] = Query(None, description="Filter by outlet for trend analysis"),
    sub_branch_cd: Optional[str] = Query(None, description="Filter by sub_branch_cd for trend analysis"),
    alert_source: Optional[str] = Query(None, description="Filter by alert source for risk assessment")
):
    """Get risk assessment for suspicious employees"""
    try:
        # Implementation for risk assessment logic
        logger.info(f"Fetching risk assessment with date range: {start_date} to {end_date}, filters: kanwil={kanwil}, area={area}, region={region}, sub_branch={sub_branch}, outlet={outlet}, sub_branch_cd={sub_branch_cd}, alert_source={alert_source}")

        risk_df, symptom_risk_df = bq_service.get_risk_assessment_employees(
            start_date=start_date,
            end_date=end_date,
            area=area,
            region=kanwil,
            branch=sub_branch,
            outlet=outlet,
            sub_branch_cd=sub_branch_cd,
            alert_source=alert_source
        )

        risk_levels = [_risk_level_row(row) for _, row in risk_df.iterrows()]
        top_risk_symptoms = [_top_risk_symptom_row(row) for _, row in symptom_risk_df.iterrows()]

        return {
            "responseCode": "2005313901",
            "responseDesc": "Successfully retrieved risk assessment analytics",
            "data": {
                "risk_levels": risk_levels,
                "top_risk_symptoms": top_risk_symptoms
            },
            "total_risk_levels": len(risk_levels),
            "total_symptoms": len(top_risk_symptoms)
        }

    except Exception as e:
        logger.error(f"Error getting risk assessment: {e}")
        raise HTTPException(status_code=500, detail="Failed to get risk assessment")



@router.get("/analytics/distinct-counts")
async def get_distinct_counts(
    current_user: dict = Depends(get_current_user_dependency),
    start_date: Optional[str] = Query(None, description="Start date for filtering to get distinct counts"),
    end_date: Optional[str] = Query(None, description="End date for filtering to get distinct counts"),
    symptoms: Optional[str] = Query(None, description="Symptom for filtering to get distinct counts"),
    branch_code: Optional[str] = Query(None, description="branch code for filtering to get distinct counts"),
    area: Optional[str] = Query(None, description="area for filtering to get distinct counts"),
    region: Optional[str] = Query(None, description="region for filtering to get distinct counts"),
    branch: Optional[str] = Query(None, description="branch for filtering to get distinct counts"),
    sub_branch: Optional[str] = Query(None, description="sub branch for filtering to get distinct counts"),
    outlet: Optional[str] = Query(None, description="outlet for filtering to get distinct counts"),
    tingkat_risiko: Optional[str] = Query(None, description="tingkat_risiko for filtering to get distinct counts"),
    alert_source: Optional[str] = Query(None, description="alert source for filtering to get distinct counts")
):
    """Get distinct counts for employees"""
    try:
        # Convert string dates to datetime if provided
        start_dt = datetime.fromisoformat(start_date) if start_date else None
        end_dt = datetime.fromisoformat(end_date) if end_date else None
        
        counts = bq_service.get_distinct_counts_employees(
            start_date=start_dt,
            end_date=end_dt,
            symptoms=symptoms,
            branch_code=branch_code,
            area_nm=area,
            region_nm=region,
            branch_nm=branch,
            sub_branch_nm=sub_branch,
            sub_branch_cd=outlet,
            tingkat_risiko=tingkat_risiko,
            alert_source=alert_source
        )
        
        return {
            "responseCode": "2005314001",
            "responseDesc": "Successfully retrieved distinct counts",
            "data": counts
        }

    except Exception as e:
        logger.error(f"Error getting distinct counts: {e}")
        raise HTTPException(status_code=500, detail="Failed to get distinct counts")
