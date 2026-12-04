"""PostgreSQL service for user management operations"""
import logging
import re
from unittest import result
import psycopg2
import pandas as pd
from psycopg2.extras import RealDictCursor
from typing import Any, List, Optional
from contextlib import contextmanager
from datetime import datetime, timedelta
import numpy as np
from datetime import datetime


from ..config import get_postgres_config
from ..models import UserMngt, UserUpdateRequest, GraphKoneksi, GraphTrx

logger = logging.getLogger(__name__)

and_joiner = " AND " # used for repeatable query to defy an annoying sonarcube sast
or_joiner = " OR " # used for repeatable query to defy an annoying sonarcube sast

machine_learning = 'Machine Learning'
rule_based = 'Rule-Based'
where = "WHERE "

def _safe_isna(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, (list, tuple, set, np.ndarray, pd.Series, dict)):
        return False
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _normalize_scalar(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (list, tuple, set)):
        return [_normalize_scalar(v) for v in value]
    if isinstance(value, np.ndarray):
        return [_normalize_scalar(v) for v in value.tolist()]
    if isinstance(value, pd.Series):
        return [_normalize_scalar(v) for v in value.tolist()]
    if isinstance(value, dict):
        return {k: _normalize_scalar(v) for k, v in value.items()}
    if _safe_isna(value):
        return None
    if isinstance(value, (np.integer, np.int64, np.int32, np.int16, np.int8)):
        return int(value)
    if isinstance(value, (np.floating, np.float64, np.float32, np.float16)):
        return float(value) if np.isfinite(value) else None
    if isinstance(value, datetime):
        return value.strftime('%Y-%m-%d %H:%M:%S')
    if isinstance(value, np.datetime64):
        try:
            return pd.to_datetime(value).strftime('%Y-%m-%d %H:%M:%S')
        except Exception:
            return None
    if hasattr(value, 'strftime'):
        try:
            return value.strftime('%Y-%m-%d %H:%M:%S')
        except Exception:
            pass
    return value

def _clean_required_string(series: pd.Series) -> pd.Series:
    return series.apply(lambda x: '' if _safe_isna(x) or isinstance(x, (list, tuple, set, np.ndarray, pd.Series, dict)) or str(x).strip().lower() in ['nat', 'nan', 'none', 'null', 'inf', '-inf'] else str(x))


def _clean_optional_string(series: pd.Series) -> pd.Series:
    return series.apply(lambda x: None if _safe_isna(x) or isinstance(x, (list, tuple, set, np.ndarray, pd.Series, dict)) or str(x).strip().lower() in ['nat', 'nan', 'none', 'null', 'inf', '-inf'] else str(x))


def _normalize_datetime_string(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    return re.sub(r'([+-]\d{2})$', r'\1:00', value)


def _coerce_numeric_fields(df: pd.DataFrame, numeric_fields: List[str]) -> pd.DataFrame:
    for field in numeric_fields:
        if field in df.columns:
            df[field] = pd.to_numeric(df[field], errors='coerce')
    return df



def clean_dataframe_for_json(df: pd.DataFrame) -> pd.DataFrame:
    """Clean DataFrame to make it JSON serializable"""
    if df.empty:
        return df

    df_clean = df.copy()
    if df_clean.columns.duplicated().any():
        df_clean = df_clean.loc[:, ~df_clean.columns.duplicated()]

    df_clean = df_clean.replace([np.inf, -np.inf], np.nan)

    value_fields = ['value_trx', 'value_nominal', 'value_gram', 'skor_risiko']
    df_clean = _coerce_numeric_fields(df_clean, value_fields)
    if any(field in df_clean.columns for field in value_fields):
        logger.info(f"Coerced numeric value fields: {[f for f in value_fields if f in df_clean.columns]}")

    df_clean = df_clean.map(_normalize_scalar)

    datetime_fields = ['detection_date', 'create_date', 'update_time', 'update_time_log']
    for field in datetime_fields:
        if field in df_clean.columns:
            df_clean[field] = df_clean[field].map(_normalize_datetime_string)

    required_string_fields = ['kode_outlet', 'cif', 'symptoms', 'tingkat_risiko', 'branch_nm', 'area_nm', 'region_nm', 'nama_outlet']
    for field in required_string_fields:
        if field in df_clean.columns:
            df_clean[field] = _clean_required_string(df_clean[field])

    for col in df_clean.columns:
        if pd.api.types.is_object_dtype(df_clean[col]):
            df_clean[col] = _clean_optional_string(df_clean[col])

    df_clean = df_clean.replace({np.nan: None})
    logger.info(f"Final dtypes after cleaning: {df_clean.dtypes.to_dict()}")
    return df_clean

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


def _get_trend_group_by(group_by):
    group_by = (group_by or 'day').lower()
    if group_by == 'month':
        return "to_char(a.detection_date::date, 'YYYY-MM')", 'month'
    if group_by == 'week':
        return "to_char(date_trunc('week', a.detection_date)::date, 'YYYY-MM-DD')", 'week'
    return "to_char(a.detection_date::date, 'YYYY-MM-DD')", 'day'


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



class PostgreSQLService:
    """Service for PostgreSQL database operations"""

    def __init__(self):
        self.config = get_postgres_config()
        self._connection = None

    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = None
        try:
            conn = psycopg2.connect(
                host=self.config["host"],
                port=self.config["port"],
                database=self.config["database"],
                user=self.config["user"],
                password=self.config["password"]
            )
            yield conn
        except Exception as e:
            logger.error(f"Database connection error: {e}")
            raise
        finally:
            if conn:
                conn.close()

    def execute_query(self, query: str) -> pd.DataFrame:
        """Run a raw PostgreSQL query and return the result as a DataFrame."""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query)
                    rows = cursor.fetchall()
                    columns = [desc[0] for desc in cursor.description] if cursor.description else []
                    if not rows:
                        return pd.DataFrame(columns=columns)
                    return pd.DataFrame(rows, columns=columns)
        except Exception as e:
            logger.error(f"Error executing query: {e}")
            logger.error(f"Query was: {query}")
            return pd.DataFrame()

    def get_user_by_nik(self, nik: str) -> Optional[UserMngt]:
        """Get user by NIK"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute(
                        "SELECT nik, nama, role_code, description, unit_kerja FROM user_mngt WHERE nik = %s",
                        (nik,)
                    )
                    result = cursor.fetchone()

                    if result:
                        return UserMngt(**result)
                    return None
        except Exception as e:
            logger.error(f"Error getting user by NIK: {e}")
            raise

    def get_user_by_email(self, email: str) -> Optional[UserMngt]:
        """Get user by email"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute(
                        "SELECT nik, nama, role_code, description, unit_kerja FROM user_mngt WHERE email = %s",
                        (email,)
                    )
                    result = cursor.fetchone()

                    if result:
                        return UserMngt(**result)
                    return None
        except Exception as e:
            logger.error(f"Error getting user by email: {e}")
            raise

    def get_user_by_nama(self, nama: str) -> Optional[UserMngt]:
        """Get user by nama (name)"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute(
                        "SELECT nik, nama, role_code, description, unit_kerja FROM user_mngt WHERE nama = %s",
                        (nama,)
                    )
                    result = cursor.fetchone()

                    if result:
                        return UserMngt(**result)
                    return None
        except Exception as e:
            logger.error(f"Error getting user by nama: {e}")
            raise
    def get_all_users(self) -> List[UserMngt]:
        """Get all users"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute(
                        "SELECT nik, nama, role_code, description, unit_kerja FROM user_mngt ORDER BY nik"
                    )
                    results = cursor.fetchall()

                    return [UserMngt(**row) for row in results]
        except Exception as e:
            logger.error(f"Error getting all users: {e}")
            raise

    def update_user(self, nik: str, update_data: UserUpdateRequest) -> bool:
        """Update user data"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # Build dynamic update query
                    update_fields = []
                    values = []

                    if update_data.nama is not None:
                        update_fields.append("nama = %s")
                        values.append(update_data.nama)

                    if update_data.role_code is not None:
                        update_fields.append("role_code = %s")
                        values.append(update_data.role_code)

                    if update_data.description is not None:
                        update_fields.append("description = %s")
                        values.append(update_data.description)

                    if update_data.unit_kerja is not None:
                        update_fields.append("unit_kerja = %s")
                        values.append(update_data.unit_kerja)

                    if not update_fields:
                        return False  # Nothing to update

                    # Add nik to values for WHERE clause
                    values.append(nik)

                    query = f"UPDATE user_mngt SET {', '.join(update_fields)} WHERE nik = %s"
                    cursor.execute(query, values)

                    conn.commit()
                    return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error updating user NIK: {e}")
            raise

    def create_user(self, user: UserMngt) -> bool:
        """Create new user"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "INSERT INTO user_mngt (nik, nama, role_code, description, unit_kerja) VALUES (%s, %s, %s, %s, %s)",
                        (user.nik, user.nama, user.role_code, user.description, user.unit_kerja)
                    )
                    conn.commit()
                    return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error creating user {user.nik}: {e}")
            raise

    def delete_user(self, nik: str) -> bool:
        """Delete user by NIK"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("DELETE FROM user_mngt WHERE nik = %s", (nik,))
                    conn.commit()
                    return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error deleting user NIK: {e}")
            raise

    def test_connection(self) -> bool:
        """Test database connection"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    return True
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return False
    def get_fds_evidence_graph_koneksi(self)-> Optional[GraphKoneksi]:
        """Get graph koneksi table to display graph visualisation"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute(
                        "SELECT * FROM fds_evidence_graph_koneksi"
                    )
                    result = cursor.fetchone()

                    if result:
                        return GraphKoneksi(**result)
                    return None
        except Exception as e:
            logger.error(f"Error getting graph koneksi table: {e}")
            raise 
    def get_fds_evidence_graph_trx(self)-> Optional[GraphTrx]:
        """Get graph transaction table to display graph visualisation"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute(
                        "SELECT * FROM fds_evidence_graph_trx"
                    )
                    result = cursor.fetchone()

                    if result:
                        return GraphTrx(**result)
                    return None
        except Exception as e:
            logger.error(f"Error getting graph transaction table: {e}")
            raise

    def get_symptoms_list(self) -> pd.DataFrame:
        """Fetch symptoms list from PostgreSQL"""
        try:
            query = """
            SELECT DISTINCT symptoms
            FROM sidik_mv_list_symptoms
            WHERE symptoms IS NOT NULL 
            ORDER BY symptoms
            """

            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query)
                    rows = cursor.fetchall()
                    columns = [desc[0] for desc in cursor.description]
                    df = pd.DataFrame(rows, columns=columns)
                    logger.info(f"Query executed successfully, got {len(df)} rows")
                    return df
        except Exception as e:
            logger.error(f"Error fetching symptoms list: {e}")
            logger.error(f"Query was: {query}")
            return pd.DataFrame(columns=['symptoms'])
    
    def fetch_suspicious_customers(
            self, 
            start_date: Optional[datetime] = None, 
            end_date: Optional[datetime] = None,
            symptoms: Optional[str] = None,
            cif: Optional[str] = None,
            case_id: Optional[str] = None,
            kode_outlet: Optional[str] = None,
            area: Optional[str] = None,
            region: Optional[str] = None,
            branch: Optional[str] = None,
            sub_branch: Optional[str] = None,
            tingkat_risiko: Optional[str] = None,
            jumlah_symptoms: Optional[str] = None,
            status: Optional[str] = None,
            keterangan: Optional[str] = None,
            assignee: Optional[str] = None,
            update_time: Optional[datetime] = None,
            updated_by: Optional[str] = None,
            offset: int = 0
    ) -> pd.DataFrame:
        """Fetch suspicious customers data using PostgreSQL"""

        # Build WHERE conditions
        where_conditions = []

        if start_date:
            where_conditions.append(f"CAST(s.detection_date AS TIMESTAMP) >= CAST('{start_date.strftime('%Y-%m-%d %H:%M:%S')}' AS TIMESTAMP)")
        if end_date:
            where_conditions.append(f"CAST(s.detection_date AS TIMESTAMP) <= CAST('{end_date.strftime('%Y-%m-%d %H:%M:%S')}' AS TIMESTAMP)")
        if cif:
            where_conditions.append(f"s.cif LIKE '%{cif}%'")
        if case_id:
            where_conditions.append(f"s.case_id = '{case_id}'")
        if kode_outlet:
            where_conditions.append(f"s.branch_code = '{kode_outlet}'")
        if area:
            where_conditions.append(f"s.area_nm = '{area}'")
        if region:
            where_conditions.append(f"s.region_nm = '{region}'")
        if branch:
            where_conditions.append(f"s.branch_nm = '{branch}'")
        if sub_branch:
            where_conditions.append(f"s.nama_outlet = '{sub_branch}'")
        if tingkat_risiko:
            where_conditions.append(f"s.tingkat_risiko = '{tingkat_risiko}'")
        if jumlah_symptoms:
            where_conditions.append(f"s.jumlah_symptoms = '{jumlah_symptoms}'")
        if status:
            where_conditions.append(f"ca.status = '{status}'")
        if keterangan:
            where_conditions.append(f"ca.keterangan = '{keterangan}'")
        if assignee:
            where_conditions.append(f"ca.assignee = '{assignee}'")
        if update_time:
            where_conditions.append(f"ca.update_time = TIMESTAMP('{update_time.strftime('%Y-%m-%d %H:%M:%S')}')")
        if symptoms:
            where_conditions.append(f"s.symptoms ILIKE '%{symptoms}%'")
        if updated_by:
            where_conditions.append(f"ca.updated_by = '{updated_by}'")

        where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
        query = f"""
                with ca as (
                select updated_by, update_time, cif, new_status, new_keterangan from dm_tbl_sidik_log_case_id order by update_time desc
                )
                select 
                        s.cif,
                        s.symptoms,
                        --jumlah_symptoms,
                        s.violation_value_trx,
                        s.value_trx,
                        s.violation_value_nominal,
                        s.value_nominal,
                        s.violation_value_gram,
                        s.value_gram,
                        s.violation_value_jarak,
                        s.violation_value_cif,
                        s.branch_code,
                        s.branch_nm,
                        s.nama_outlet,
                        s.region_nm,
                        s.area_nm,
                        s.detection_date,
                        s.tingkat_risiko,
                        s.alert_source,
                        --c.hp,
                        --c.ktp,
                        --CASE -- biar gk nampilin nik pendek yg ke hashing bq berjumlah 44 karakter
                        --WHEN LENGTH(s.nik_karyawan) < 16 THEN
                        --    MAX(case when (LENGTH(s.nik_karyawan) < 16) then s.nik_karyawan else NULL end) OVER(PARTITION BY s.cif)
                        --ELSE s.nik_karyawan 
                        --END AS nik_karyawan,
                        s.nik_karyawan, --di tabel nda ditemukan hasil hashing
                        ca.updated_by,
                        ca.update_time,
                        ca.new_status as status,
                        ca.new_keterangan as keterangan
                        from dm_tbl_sidik_fetch_suspicious_cust as s
                        left join ca
                        --dm_tbl_sidik_log_case_id as ca
                        on s.cif = ca.cif
                        where {where_clause} and s.branch_nm is not null and s.area_nm is not null and s.region_nm is not null
                        ORDER BY s.detection_date DESC, ca.update_time DESC
                        LIMIT 1
                        OFFSET {offset}
                        
                        """
        try:
            logger.info(f"Executing query: {query}")
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query)
                    rows = cursor.fetchall()
                    columns = [desc[0] for desc in cursor.description]
                    df = pd.DataFrame(rows, columns=columns)
            logger.info(f"Query executed successfully, got {len(df)} rows")
            logger.info(f"DataFrame dtypes before cleaning: {df.dtypes.to_dict()}")
            logger.info(f"Sample data: {df.head().to_dict(orient='records')}")
            # Handle BigQuery data type conversion issues
            # Sometimes numeric fields are returned as strings even with correct schema
            numeric_fields = ['jumlah_symptoms', 'skor_risiko', 'value_nominal','value_trx', 'value_gram']
                    
            for field in numeric_fields:
                if field in df.columns:
                    # Convert string representations of numbers to actual numbers
                    df[field] = pd.to_numeric(df[field], errors='coerce')

            logger.info(f"DataFrame dtypes after numeric conversion: {df.dtypes.to_dict()}")

            df = clean_dataframe_for_json(df)
            logger.info(f"DataFrame dtypes after cleaning: {df.dtypes.to_dict()}")
            logger.info(f"Fetched {len(df)} suspicious customers")

            # Normalize numpy types after cleaning
            for col in df.columns:
                df[col] = df[col].apply(
                    lambda x: x.item() if isinstance(x, np.generic) else x
                )

            # Log sample values for timestamp columns
            if 'detection_date' in df.columns:
                sample_val = df['detection_date'].iloc[0] if len(df) > 0 else None
                logger.info(f"Sample detection_date value: {sample_val} (type: {type(sample_val)})")
            if 'create_date' in df.columns:
                sample_val = df['create_date'].iloc[0] if len(df) > 0 else None
                logger.info(f"Sample create_date value: {sample_val} (type: {type(sample_val)})")
            df = df.rename(columns={'sub_branch_nm':'nama_outlet'})
            return df
                    
        except Exception as e:
            logger.error(f"Error fetching suspicious customers: {e}")
            logger.error(f"Query was: {query}")
            return pd.DataFrame(columns=[
                'cif', 'symptoms', 'violation_value_trx', 'value_trx',
                'violation_value_nominal', 'value_nominal', 'violation_value_gram',
                'value_gram', 'violation_value_jarak', 'violation_value_cif',
                'branch_code', 'branch_nm', 'nama_outlet', 'region_nm',
                'area_nm', 'detection_date', 'tingkat_risiko', 'alert_source',
                'nik_karyawan', 'updated_by', 'update_time', 'status', 'keterangan'
            ])

    def fetch_suspicious_customers_less(
            self,
            start_date: Optional[datetime] = None,
            end_date: Optional[datetime] = None,
            symptoms: Optional[str] = None,
            branch_code: Optional[str] = None,
            area: Optional[str] = None,
            region: str = None,
            branch: Optional[str] = None,
            sub_branch: Optional[str] = None,
            outlet: Optional[str] = None,
            kode_outlet: Optional[str] = None,
            tingkat_risiko: Optional[str] = None,
            jumlah_symptoms: Optional[str] = None,
            cif: Optional[str] = None,
            alert_source: Optional[str] = None,
            limit: int = 1000,
            offset: int = 0
    ) -> pd.DataFrame:
        """Fetch suspicious customers data using PostgreSQL with fewer columns
        """

        # Build WHERE conditions
        where_conditions = []

        if start_date:
            # Use more precise timestamp format for better filtering
            start_timestamp = start_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"CAST(s.detection_date AS TIMESTAMP) >= CAST('{start_timestamp}' AS TIMESTAMP)")

        if end_date:
            # Use more precise timestamp format for better filtering
            end_timestamp = end_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"CAST(s.detection_date AS TIMESTAMP) <= CAST('{end_timestamp}' AS TIMESTAMP)")
        
        if symptoms:
            where_conditions.append(f"s.symptoms LIKE '%{symptoms}%'")
        
        if branch_code:
            where_conditions.append(f"s.branch_code = '{branch_code}'")
        
        if area:
            where_conditions.append(f"s.area_nm = '{area}'")
        
        if region:
            where_conditions.append(f"s.region_nm = '{region}'")

        if branch:
            where_conditions.append(f"s.branch_nm = '{branch}'")

        if sub_branch:
            where_conditions.append(f"s.nama_outlet = '{sub_branch}'")

        if outlet:
            where_conditions.append(f"s.nama_outlet = '{outlet}'")

        if kode_outlet:
            where_conditions.append(f"s.kode_outlet = '{kode_outlet}'")
        
        if tingkat_risiko:
            where_conditions.append(f"s.tingkat_risiko = '{tingkat_risiko}'")

        if jumlah_symptoms:
            where_conditions.append(f"s.jumlah_symptoms = {jumlah_symptoms}")

        if cif:
            where_conditions.append(f"s.cif LIKE '%{cif}%'")
        if alert_source == machine_learning:
            where_conditions.append("s.alert_source IN ('Machine Learning')")
        if alert_source == rule_based:
            where_conditions.append("s.alert_source IN ('Rule-Based')")

        where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
        query=f"""
                                with ca as (
                                select updated_by, update_time, cif, new_status, new_keterangan, new_assignee from dm_tbl_sidik_log_case_id order by update_time desc
                                )
                                SELECT 
                                    s.cif,
                                    s.symptoms,
                                    s.detection_date,
                                    s.tingkat_risiko,
                                    s.branch_nm,
                                    s.area_nm,
                                    s.region_nm,
                                    s.nama_outlet,
                                    s.branch_code,
                                    s.alert_source,
                                    ca.updated_by,
                                    ca.update_time,
                                    ca.new_status as status,
                                    ca.new_keterangan as keterangan
                                FROM dm_tbl_sidik_fetch_suspicious_cust s
                                left join ca
                                on s.cif = ca.cif and s.region_nm = UPPER(ca.new_assignee)
                                where {where_clause} and s.branch_nm is not null and s.area_nm is not null and s.region_nm is not null
                                ORDER BY s.detection_date DESC
                                LIMIT {limit}
                                OFFSET {offset}
                                """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        query
                    )
                    rows = cursor.fetchall()
                    columns = [desc[0] for desc in cursor.description]
                    df = pd.DataFrame(rows, columns=columns)
                    logger.info(f"Query executed successfully, got {len(df)} rows")
                    logger.info(f"DataFrame dtypes before cleaning: {df.dtypes.to_dict()}")
        
                    # Handle BigQuery data type conversion issues
                    # Sometimes numeric fields are returned as strings even with correct schema
                    numeric_fields = ['jumlah_symptoms', 'skor_risiko', 'value_nominal','value_trx', 'value_gram']
        
                    for field in numeric_fields:
                        if field in df.columns:
                            # Convert string representations of numbers to actual numbers
                            df[field] = pd.to_numeric(df[field], errors='coerce')
        
                    logger.info(f"DataFrame dtypes after numeric conversion: {df.dtypes.to_dict()}")
        
                    df = clean_dataframe_for_json(df)
                    logger.info(f"DataFrame dtypes after cleaning: {df.dtypes.to_dict()}")
                    logger.info(f"Fetched {len(df)} suspicious customers")
        
                    # Normalize numpy types after cleaning
                    for col in df.columns:
                        df[col] = df[col].apply(
                            lambda x: x.item() if isinstance(x, np.generic) else x
                        )
        
                    # Log sample values for timestamp columns
                    if 'detection_date' in df.columns:
                        sample_val = df['detection_date'].iloc[0] if len(df) > 0 else None
                        logger.info(f"Sample detection_date value: {sample_val} (type: {type(sample_val)})")
                    if 'create_date' in df.columns:
                        sample_val = df['create_date'].iloc[0] if len(df) > 0 else None
                        logger.info(f"Sample create_date value: {sample_val} (type: {type(sample_val)})")
        
                    return df
        except Exception as e:
            logger.error(f"Error fetching suspicious customers (less columns): {e}")
            logger.error(f"Query was: {query}")
            return pd.DataFrame(columns=[
                'cif', 'symptoms', 'detection_date', 'tingkat_risiko',
                'branch_nm', 'area_nm', 'region_nm', 'nama_outlet',
                'branch_code', 'alert_source', 'updated_by', 'update_time',
                'status', 'keterangan'
            ])
                        
    def get_suspicious_customers_count_less(
            self,
            start_date: Optional[datetime] = None,
            end_date: Optional[datetime] = None,
            symptoms: Optional[str] = None,
            branch_code: Optional[str] = None,
            area: Optional[str] = None,
            region: Optional[str] = None,
            branch: Optional[str] = None,
            sub_branch: Optional[str] = None,
            outlet: Optional[str] = None,
            tingkat_risiko: Optional[str] = None,
            jumlah_symptoms: Optional[str] = None,
            cif: Optional[str] = None,
            alert_source: Optional[str] = None
        ) -> int:
            """Get total count of suspicious customers with minimal columns for pagination"""
            
            # Build WHERE conditions (same as fetch_suspicious_customers)
            where_conditions = []
            
            if start_date:
                start_timestamp = start_date.strftime('%Y-%m-%d %H:%M:%S')
                where_conditions.append(f"CAST(s.detection_date AS TIMESTAMP) >= CAST('{start_timestamp}' AS TIMESTAMP)")
    
            if end_date:
                end_timestamp = end_date.strftime('%Y-%m-%d %H:%M:%S')
                where_conditions.append(f"CAST(s.detection_date AS TIMESTAMP) <= CAST('{end_timestamp}' AS TIMESTAMP)")
            
            if symptoms:
                where_conditions.append(f"s.symptoms LIKE '%{symptoms}%'")
            
            if branch_code:
                where_conditions.append(f"s.branch_code = '{branch_code}'")
            
            if area:
                where_conditions.append(f"s.area_nm = '{area}'")
            
            if region:
                where_conditions.append(f"s.region_nm = '{region}'")
    
            if branch:
                where_conditions.append(f"s.branch_nm = '{branch}'")
    
            if sub_branch:
                where_conditions.append(f"s.nama_outlet = '{sub_branch}'")
    
            if outlet:
                where_conditions.append(f"s.nama_outlet = '{outlet}'")
    
            if tingkat_risiko:
                where_conditions.append(f"s.tingkat_risiko = '{tingkat_risiko}'")
    
            if jumlah_symptoms:
                where_conditions.append(f"s.jumlah_symptoms = {jumlah_symptoms}")
            
            if cif:
                where_conditions.append(f"s.cif LIKE '%{cif}%'")
    
            if alert_source == machine_learning:
                where_conditions.append("s.alert_source IN ('Machine Learning')")
    
            if alert_source == rule_based:
                where_conditions.append("s.alert_source IN ('Rule-Based')")
    
            where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
            
            query = f"""
            SELECT COUNT(*) as total_count
            FROM (SELECT DISTINCT
                s.cif,
                s.symptoms,
                s.detection_date,
                s.tingkat_risiko,
                s.branch_nm,
                s.nama_outlet,
                s.alert_source,
                ca.updated_by,
                ca.update_time,
                ca.new_status as status,
                ca.new_keterangan as keterangan
            FROM dm_tbl_sidik_fetch_suspicious_cust s
            left join (select updated_by, update_time, cif, new_status, new_keterangan, new_assignee from dm_tbl_sidik_log_case_id order by update_time desc) as ca
            on s.cif = ca.cif and s.region_nm = UPPER(ca.new_assignee)
            where {where_clause}
            ) as s   
         """
            
            try:
                with self.get_connection() as conn:
                    with conn.cursor() as cursor:
                        cursor.execute(query)
                        total_count = cursor.fetchone()[0]    
                logger.info(f"Total count: {total_count}")
                return total_count
                
            except Exception as e:
                logger.error(f"Error getting suspicious customers count: {e}")
                return 0
            
    def get_suspicious_customers_count(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        symptoms: Optional[str] = None,
        branch_code: Optional[str] = None,
        area: Optional[str] = None,
        region: Optional[str] = None,
        branch: Optional[str] = None,
        sub_branch: Optional[str] = None,
        outlet: Optional[str] = None,
        nomor_rekening_tab_emas: Optional[str] = None,
        cif: Optional[str] = None,
        tingkat_risiko: Optional[str] = None,
        jumlah_symptoms: Optional[str] = None,
        alert_source: Optional[str] = None,
        status: Optional[str] = None,
        case_id: Optional[str] = None,
        keterangan: Optional[str] = None,
        update_time: Optional[datetime] = None,
        updated_by: Optional[str] = None,

    ) -> int:
        """Get total count of suspicious customers with complete columns for customer detail"""
        
        # Build WHERE conditions (same as fetch_suspicious_customers)
        where_conditions = []
        
        if start_date:
            start_timestamp = start_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"s.detection_date >= TIMESTAMP('{start_timestamp}')")

        if end_date:
            end_timestamp = end_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"s.detection_date <= TIMESTAMP('{end_timestamp}')")
        
        if symptoms:
            where_conditions.append(f"s.symptoms LIKE '%{symptoms}%'")
        
        if branch_code:
            where_conditions.append(f"s.branch_code = '{branch_code}'")
        
        if area:
            where_conditions.append(f"s.area_nm = '{area}'")
        
        if region:
            where_conditions.append(f"s.region_nm = '{region}'")

        if branch:
            where_conditions.append(f"s.branch_nm = '{branch}'")

        if sub_branch:
            where_conditions.append(f"s.nama_outlet = '{sub_branch}'")

        if outlet:
            where_conditions.append(f"s.nama_outlet = '{outlet}'")

        if tingkat_risiko:
            where_conditions.append(f"s.tingkat_risiko = '{tingkat_risiko}'")

        if jumlah_symptoms:
            where_conditions.append(f"s.jumlah_symptoms = {jumlah_symptoms}")
        
        if nomor_rekening_tab_emas:
            where_conditions.append(f"s.norek = '{nomor_rekening_tab_emas}'")

        if cif:
            where_conditions.append(f"s.cif LIKE '%{cif}%'")
        if alert_source == machine_learning:
            where_conditions.append("s.alert_source IN ('Machine Learning')")
        if alert_source == rule_based:
            where_conditions.append("s.alert_source IN ('Rule-Based')")
        if status:
            where_conditions.append(f"ca.status = '{status}'") 
        if case_id:
            where_conditions.append(f"ca.case_id = '{case_id}'")
        if keterangan:
            where_conditions.append(f"ca.keterangan LIKE '%{keterangan}%'")
        if update_time:
            update_timestamp = update_time.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"ca.update_time >= CAST('{update_timestamp}' AS TIMESTAMP)")
        if updated_by:
            where_conditions.append(f"ca.updated_by = '{updated_by}'")

        where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
        
        query = f"""
        SELECT COUNT(*) as total_count
        FROM (
        select distinct
        s.cif,
        s.symptoms,
        --jumlah_symptoms,
        s.violation_value_trx,
        s.value_trx,
        s.violation_value_nominal,
        s.value_nominal,
        s.violation_value_gram,
        s.value_gram,
        s.violation_value_jarak,
        s.violation_value_cif,
        s.branch_code,
        s.branch_nm,
        s.nama_outlet,
        s.region_nm,
        s.area_nm,
        s.detection_date,
        s.tingkat_risiko,
        s.alert_source,
        --c.hp,
        --c.ktp,
        ca.updated_by,
        ca.update_time,
        ca.new_status as status,
        ca.new_keterangan as keterangan,
        from dm_tbl_sidik_fetch_suspicious_cust as s
        left join dm_tbl_sidik_customer as c
        on s.cif = c.cif
        left join 
        (select updated_by, update_time, cif, new_status, new_keterangan from dm_tbl_sidik_log_case_id order by update_time desc) as ca
        --dm_tbl_sidik_log_case_id as ca
        on s.cif = ca.cif
        where {where_clause}
        ) as s   
        """
        
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query)
                    result = cursor.fetchone()
            total_count = int(result[0])
            logger.info(f"Total count: {total_count}")
            return total_count
            
        except Exception as e:
            logger.error(f"Error getting suspicious customers count: {e}")
            return 0
      
    def get_cif_distinct(self, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None) -> pd.DataFrame:
        """Fetch distinct CIF values from PostgreSQL"""
        try:
            # Build WHERE clause
            where_conditions = []
            if start_date:
                where_conditions.append(f"a.detection_date >= TIMESTAMP('{start_date.strftime('%Y-%m-%d %H:%M:%S')}')")
            if end_date:
                where_conditions.append(f"a.detection_date <= TIMESTAMP('{end_date.strftime('%Y-%m-%d %H:%M:%S')}')")

            where_clause =  and_joiner.join(where_conditions) if where_conditions else "WHERE detection_date >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 30 DAY)"

            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        f"""
                        SELECT
                            COUNT(DISTINCT a.cif) as distinct_cif_count,
                            --COUNT(DISTINCT f.norek) as distinct_rekening_count, --no rek & no kontrak not displayed (?)
                            --COUNT(DISTINCT e.no_kontrak) as distinct_kontrak_count
                        FROM dm_tbl_sidik_sum_suspicious_cust a
                        LEFT JOIN vt_lookup_branch b
                            ON a.kode_outlet=b.sub_branch_cd
                        LEFT JOIN dm_tbl_sidik_det_suspicious_cust s
                          ON a.cif=s.cif and a.detection_date=s.detection_date
                        WHERE {where_clause}
                """
                    )
                    results = cursor.fetchall()
                    return pd.DataFrame([row[0] for row in results if row[0] is not None], columns=['cif'])
        except Exception as e:
            logger.error(f"Error fetching distinct CIF values: {e}")
            return None
    
    def get_nik_distinct(self, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None) -> pd.DataFrame:
        """Fetch distinct nik_pendek values from PostgreSQL"""
        try:
            # Build WHERE clause
            where_conditions = []
            if start_date:
                where_conditions.append(f"a.detection_date >= TIMESTAMP('{start_date.strftime('%Y-%m-%d %H:%M:%S')}')")
            if end_date:
                where_conditions.append(f"a.detection_date <= TIMESTAMP('{end_date.strftime('%Y-%m-%d %H:%M:%S')}')")

            where_clause = where + and_joiner.join(where_conditions) if where_conditions else "WHERE detection_date >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 30 DAY)"

            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        f"""
                        SELECT
                            COUNT(DISTINCT a.nik_pendek) as distinct_nik_pendek_count,
                            --COUNT(DISTINCT f.norek) as distinct_rekening_count, --no rek & no kontrak not displayed (?)
                            --COUNT(DISTINCT e.no_kontrak) as distinct_kontrak_count
                        FROM dm_tbl_sidik_sum_suspicious_cust a
                        LEFT JOIN vt_lookup_branch b
                            ON a.kode_outlet=b.sub_branch_cd
                        LEFT JOIN dm_tbl_sidik_det_suspicious_emp s
                          ON a.nik_pendek=s.nik_pendek and a.detection_date=s.detection_date
                        WHERE {where_clause}
                """
                    )
                    results = cursor.fetchall()
                    return pd.DataFrame([row[0] for row in results if row[0] is not None], columns=['nik_pendek'])
        except Exception as e:
            logger.error(f"Error fetching distinct nik_pendek values: {e}")
            return None

    def get_case_id(
            self,
            case_id: Optional[str] = None
        ) -> Optional[dict]:
            """fetch case_id data"""
            
            # Build WHERE conditions with parameters
            where_conditions = []
            
            if case_id:
                where_conditions.append(f"a.case_id = '{case_id}'")
            
            where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
            
            # query = f"""
            # SELECT
            #     case_id,
            #     status,
            #     keterangan,
            #     assignee,
            #     update_time,
            # FROM dm_tbl_sidik_case_suspicious_cust 
            # WHERE {where_clause}
            # ORDER BY detection_date DESC, tingkat_risiko DESC
            # """
            query = f"""
            SELECT DISTINCT
                a.case_id,
                a.status,
                a.keterangan,
                a.assignee,
                a.update_time,
                a.detection_date,
                a.tingkat_risiko,
                b.log_id, 
                b.update_time as update_time_log
            FROM dm_tbl_sidik_fetch_caseid_cust a
            LEFT JOIN (
                SELECT case_id, 
                    log_id, 
                    update_time,
                    ROW_NUMBER() OVER (PARTITION BY case_id ORDER BY update_time DESC) as rn
                FROM dm_tbl_sidik_log_case_id
            ) as b ON a.case_id = b.case_id AND b.rn = 1
            WHERE {where_clause}
            ORDER BY b.update_time DESC, a.detection_date DESC, a.tingkat_risiko DESC
            
            """
    
    
            try:
                logger.info(f"Executing query: {query}")
                with self.get_connection() as conn:
                    with conn.cursor() as cursor:
                        cursor.execute(query)
                        df = cursor.fetchall()
                        columns = [desc[0] for desc in cursor.description]
                        df = pd.DataFrame(df, columns=columns)
                logger.info(f"Query executed successfully, got {len(df)} rows")
                logger.info(f"DataFrame dtypes before cleaning: {df.dtypes.to_dict()}")
    
                if df.empty:
                    return None
                
                result = df.iloc[0].to_dict()
                return result
            
            except Exception as e:
                logger.error(f"Error fetching get_case_id: {e}")
                logger.error(f"Query was: {query}")
                return None
    
    def fetch_caseid(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        symptoms: Optional[str] = None,
        cif: Optional[str] = None,
        case_id: Optional[str] = None,
        kode_outlet: Optional[str] = None,
        area: Optional[str] = None,
        region: Optional[str] = None,
        branch: Optional[str] = None,
        sub_branch: Optional[str] = None,
        outlet: Optional[str] = None,
        tingkat_risiko: Optional[str] = None,
        jumlah_symptoms: Optional[str] = None,
        status: Optional[str] = None,
        keterangan: Optional[str] =None,
        log_id: Optional[str] = None,
        assignee: Optional[str] = None,
        update_time: Optional[datetime] = None,
        limit: int = 1000,
        offset: int = 0
    ) -> pd.DataFrame:
        """fetch case_id data"""
        
        # Build WHERE conditions with parameters
        where_conditions = []
        where_conditions_case_id = []
        
        if start_date:
            start_date = start_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"CAST(a.detection_date AS TIMESTAMP) >= CAST('{start_date}' AS TIMESTAMP)")

        if end_date:
            end_date = end_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"CAST(a.detection_date AS TIMESTAMP) <= CAST('{end_date}' AS TIMESTAMP)")
        
        if symptoms:
            where_conditions.append(f"a.symptoms LIKE '%{symptoms}%'")
        
        if kode_outlet:
            where_conditions.append(f"a.kode_outlet = '{kode_outlet}'")
        
        if area:
            where_conditions.append(f"a.area_nm = '{area}'")
        
        if region:
            where_conditions.append(f"(a.region_nm = '{region}' or a.assignee = LOWER('{region}'))")

        if branch:
            where_conditions.append(f"a.branch_nm = '{branch}'")

        if sub_branch:
            where_conditions.append(f"a.sub_branch_nm = '{sub_branch}'")

        if outlet:
            where_conditions.append(f"a.sub_branch_cd = '{outlet}'")

        if tingkat_risiko:
            where_conditions.append(f"a.tingkat_risiko = '{tingkat_risiko}'")

        if jumlah_symptoms:
            where_conditions.append(f"a.jumlah_symptoms = {jumlah_symptoms}")

        if status is not None:
            empty_status = "a.status IS NULL"
            if status.lower() == 'null':
                where_conditions.append(empty_status)
            elif status.lower() == 'none':
                where_conditions.append(empty_status)
            else:
                where_conditions.append(f"a.status = '{status}'")
        
        if case_id:
            where_conditions.append(f"a.case_id = '{case_id}'")
            
        if cif:
            where_conditions.append(f"a.cif LIKE '%{cif}%'")

        if keterangan:
            where_conditions.append(f"a.keterangan LIKE '%{keterangan}%'")

        if log_id:
            where_conditions.append(f"b.log_id = '{log_id}'")

        if assignee:
            where_conditions.append(f"a.assignee = '{assignee}'")

        if update_time:
            update_time_str = update_time.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"a.update_time >= TIMESTAMP('{update_time_str}')")


        where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
        
        query = f"""
        SELECT DISTINCT a.*,
            b.log_id, 
            b.update_time as update_time_log
        FROM dm_tbl_sidik_fetch_caseid_cust a
        LEFT JOIN (
            SELECT case_id, 
                log_id, 
                update_time,
                ROW_NUMBER() OVER (PARTITION BY case_id ORDER BY update_time DESC) as rn
            FROM dm_tbl_sidik_log_case_id
        ) as b ON a.case_id = b.case_id AND b.rn = 1
        WHERE {where_clause}
        ORDER BY b.update_time DESC, a.detection_date, a.tingkat_risiko DESC
        LIMIT {limit}
        OFFSET {offset}
        """
        
        try:
            logger.info(f"Executing query: {query}")
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query)
                    rows = cursor.fetchall()
                    columns = [desc[0] for desc in cursor.description]
                    df = pd.DataFrame(rows, columns=columns)
            logger.info(f"Query executed successfully, got {len(df)} rows")
            logger.info(f"DataFrame dtypes before cleaning: {df.dtypes.to_dict()}")

            # Handle BigQuery data type conversion issues
            # Sometimes numeric fields are returned as strings even with correct schema
            numeric_fields = ['jumlah_symptoms', 'skor_risiko'] # Without 'value_nominal','value_trx', 'value_gram'

            for field in numeric_fields:
                if field in df.columns:
                    # Convert string representations of numbers to actual numbers
                    df[field] = pd.to_numeric(df[field], errors='coerce')

            logger.info(f"DataFrame dtypes after numeric conversion: {df.dtypes.to_dict()}")

            df = clean_dataframe_for_json(df)
            logger.info(f"DataFrame dtypes after cleaning: {df.dtypes.to_dict()}")
            logger.info(f"Fetched {len(df)} suspicious customers")

            # Normalize numpy types after cleaning
            for col in df.columns:
                df[col] = df[col].apply(
                    lambda x: x.item() if isinstance(x, np.generic) else x
                )

            # Log sample values for timestamp columns
            if 'detection_date' in df.columns:
                sample_val = df['detection_date'].iloc[0] if len(df) > 0 else None
                logger.info(f"Sample detection_date value: {sample_val} (type: {type(sample_val)})")
            if 'create_date' in df.columns:
                sample_val = df['create_date'].iloc[0] if len(df) > 0 else None
                logger.info(f"Sample create_date value: {sample_val} (type: {type(sample_val)})")
            df = df.rename(columns={'sub_branch_nm':'nama_outlet', 'branch_nm':'kantor_cabang', 'region_nm':'kantor_wilayah'})
            return df
        
        except Exception as e:
            logger.error(f"Error fetching suspicious customers: {e}")
            logger.error(f"Query was: {query}")
            return pd.DataFrame(columns=[
                'case_id', 'cif', 'detection_date', 'symptoms', 
                'tingkat_risiko', 'nama_outlet', 'kantor_cabang', 
                'kantor_wilayah', 'status', 'keterangan'
            ])

    def get_caseid_count(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        symptoms: Optional[str] = None,
        case_id: Optional[str] = None,
        cif: Optional[str] = None,
        kode_outlet: Optional[str] = None,
        area: Optional[str] = None,
        region: Optional[str] = None,
        branch: Optional[str] = None,
        sub_branch: Optional[str] = None,
        outlet: Optional[str] = None,
        tingkat_risiko: Optional[str] = None,
        jumlah_symptoms: Optional[str] = None,
        status: Optional[str] = None,
        keterangan: Optional[str] = None,
        log_id: Optional[str] = None,
        assignee: Optional[str] = None,
        update_time: Optional[datetime] = None
    ) -> int:
        """Get total count of suspicious customers for pagination"""
        
        # Build WHERE conditions with parameters (same logic as fetch_caseid)
        where_conditions = []
        
        if start_date:
            start_date = start_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"CAST(a.detection_date AS TIMESTAMP) >= CAST('{start_date}' AS TIMESTAMP)")

        if end_date:
            end_date = end_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"CAST(a.detection_date AS TIMESTAMP) <= CAST('{end_date}' AS TIMESTAMP)")
        
        if symptoms:
            where_conditions.append(f"a.symptoms LIKE '%{symptoms}%'")
        
        if kode_outlet:
            where_conditions.append(f"a.kode_outlet = '{kode_outlet}'")
        
        if area:
            where_conditions.append(f"a.area_nm = '{area}'")
        
        if region:
            where_conditions.append(f"(a.region_nm = '{region}' or a.assignee = LOWER('{region}'))")

        if branch:
            where_conditions.append(f"a.branch_nm = '{branch}'")

        if sub_branch:
            where_conditions.append(f"a.sub_branch_nm = '{sub_branch}'")

        if outlet:
            where_conditions.append(f"a.sub_branch_cd = '{outlet}'")

        if tingkat_risiko:
            where_conditions.append(f"a.tingkat_risiko = '{tingkat_risiko}'")

        if jumlah_symptoms:
            where_conditions.append(f"a.jumlah_symptoms = {jumlah_symptoms}")

        if status is not None:
            if status.lower() == 'null':
                where_conditions.append("a.status IS NULL")
            elif status.lower() == 'none':
                where_conditions.append("a.status IS NULL")
            else:
                where_conditions.append(f"a.status = '{status}'")
        
        if case_id:
            where_conditions.append(f"a.case_id = '{case_id}'")

        if cif:
            where_conditions.append(f"a.cif LIKE '%{cif}%'")

        if log_id:
            where_conditions.append(f"a.log_id = '{log_id}'")

        if assignee:
            where_conditions.append(f"a.assignee = '{assignee}'")

        if update_time:
            update_time_str = update_time.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"a.update_time >= TIMESTAMP('{update_time_str}')")
        
        where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
        
        query = f"""
        SELECT COUNT(*) as total_count
        FROM (SELECT DISTINCT a.*,
                    b.log_id, 
                    b.update_time as update_time_log
                FROM dm_tbl_sidik_fetch_caseid_cust a
                LEFT JOIN (
                    SELECT case_id, 
                        log_id, 
                        update_time,
                        ROW_NUMBER() OVER (PARTITION BY case_id ORDER BY update_time DESC) as rn
                    FROM dm_tbl_sidik_log_case_id
                ) as b ON a.case_id = b.case_id AND b.rn = 1
        WHERE {where_clause}
        ) as tab
        
        """
        
        try:
            logger.info(f"Executing count query: {query}")
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query)
                    result = cursor.fetchall()
            total_count = int(result[0][0])
            logger.info(f"Total count: {total_count}")
            return total_count
            
        except Exception as e:
            logger.error(f"Error getting case_id count: {e}")
            return 0
        
    def update_case_status(
            self, 
            case_id: str, 
            new_status: str,
            new_keterangan: Optional[str] = None,
            new_assignee: Optional[str] = None,
            # new_update_time: Optional[datetime] = None
        ) -> bool:
        """update status berdasarkan case_id"""
        try:
            # Use parameterized query to prevent SQL injection
            query = """
            UPDATE dm_tbl_sidik_fetch_caseid_cust
            SET status = %s, keterangan = %s, assignee = %s, update_time = CURRENT_TIMESTAMP
            WHERE case_id = %s
            """
            
                
            logger.info(f"Executing status update for case_id: {case_id} to status: {new_status}, keterangan:{new_keterangan}")
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, (new_status, new_keterangan, new_assignee, case_id))
                    conn.commit()
                    return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error updating status for case_id {case_id}: {e}")
            return False # Return False on any exception


    def fetch_case_log(
        self,
        case_id: str,
    ) -> list:
        "Fetch case status & keterangan log from biquery"
        try:
            query = """
            SELECT *
            FROM dm_tbl_sidik_log_case_id
            WHERE case_id = %s
            ORDER BY update_time DESC
            """
            
            logger.info(f"Fetching audit log for case_id: {case_id}")
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, (case_id,))
                    rows = cursor.fetchall()
                    columns = [desc[0] for desc in cursor.description]
                    df = pd.DataFrame(rows, columns=columns)
                    records = df.to_dict(orient='records')
            logger.info(f"Success fetching status & keterangan log for case_id: {case_id}, got {len(records)} rows")
            return records

        except Exception as e:
            logger.error(f"Error fetching status & keterangan log for case_id {case_id}: {e}")
            return []

    def insert_case_log(
        self,
        case_id: str,
        old_status: str,
        new_status: str,
        old_keterangan: str,
        new_keterangan: str,
        old_assignee: str,
        new_assignee: str,
        updated_by: str,
        updated_by_role: str,
        update_time: datetime,
        log_id: str
    ) -> bool:
        "Insert case status & keterangan log to biquery"
        try:
            query = """
            INSERT INTO dm_tbl_sidik_log_case_id
            (case_id, old_status, new_status, old_keterangan, new_keterangan, old_assignee, new_assignee, updated_by, updated_by_role, update_time, log_id, cif)
            VALUES
            (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            logger.info(f"Inserting audit log for case_id: {case_id}")
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, (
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
                        log_id,
                        case_id[:-11]  # Assuming the first 10 characters of case_id represent the cif
                    ))
                    conn.commit()
            logger.info(f"Success insert status & keterangan log for case_id: {case_id}")
            

            query = """
            INSERT INTO dm_tbl_sidik_batch_email
            (case_id, assignee, is_sent, id, sent_at)
            VALUES
            (%s, %s, %s, %s, %s)
            """
            
            logger.info(f"kirim ke batch email: {case_id}")
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, (
                        case_id, 
                        new_assignee,
                        False,
                        None,
                        None
                    ))
                conn.commit()
            
            logger.info(f"Success insert batch kirim email untuk: {case_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error insert status & keterangan log for case_id {case_id}: {e}")
            return False
        
    def get_symptom_distribution(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        area: Optional[str] = None,
        region: Optional[str] = None,
        branch: Optional[str] = None,
        outlet: Optional[str] = None,
        sub_branch_cd: Optional[str] = None,
        alert_source: Optional[str] = None,
    ) -> pd.DataFrame:
        """Get symptom distribution for suspicious customers."""

        where_conditions = []

        if start_date:
            start_timestamp = start_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"CAST(a.detection_date AS TIMESTAMP) >= CAST('{start_timestamp}' AS TIMESTAMP)")

        if end_date:
            end_timestamp = end_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"CAST(a.detection_date AS TIMESTAMP) <= CAST('{end_timestamp}' AS TIMESTAMP)")

        if area:
            where_conditions.append(f"b.area_nm = '{area}'")
        if region:
            where_conditions.append(f"b.region_nm = '{region}'")
        if branch:
            where_conditions.append(f"b.branch_nm = '{branch}'")
        if outlet:
            where_conditions.append(f"b.sub_branch_nm = '{outlet}'")
        if sub_branch_cd:
            where_conditions.append(f"b.sub_branch_cd = '{sub_branch_cd}'")
        if alert_source:
            where_conditions.append(f"a.alert_source = '{alert_source}'")
        
        where_clause = and_joiner.join(where_conditions)
        where_sql = f"WHERE {where_clause}" if where_conditions else ""

        query = f"""
                        SELECT
                            a.symptoms,
                            COUNT(*) as count,
                            COUNT(DISTINCT a.cif) as unique_customers,
                            AVG(a.value_trx) as avg_value_trx,
                            SUM(a.value_trx) as total_value_trx,
                            AVG(a.value_nominal) as avg_value_nominal,
                            SUM(a.value_nominal) as total_value_nominal,
                            AVG(a.value_gram) as avg_value_gram,
                            SUM(a.value_gram) as total_value_gram,
                            a.tingkat_risiko
                        FROM dm_tbl_sidik_det_suspicious_cust a
                        LEFT JOIN vt_lookup_branch b
                        ON a.branch_code=b.sub_branch_cd
                        {where_sql}
                        GROUP BY a.symptoms
                        , a.tingkat_risiko
                        ORDER BY count DESC
                        """

        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query)
                    rows = cursor.fetchall()
                    columns = [desc[0] for desc in cursor.description]
                    df = pd.DataFrame(rows, columns=columns)
            logger.info(f"Fetched symptom distribution, got {len(df)} rows")
            return df

        except Exception as e:
            logger.error(f"Error fetching symptom distribution: {e}")
            logger.error(f"Query was: {query}")
            return pd.DataFrame(columns=[
                'symptoms', 'count', 'unique_customers',
                'avg_value_trx', 'total_value_trx',
                'avg_value_nominal', 'total_value_nominal',
                'avg_value_gram', 'total_value_gram',
                'tingkat_risiko'
            ])

    def get_geographic_analysis(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        area: Optional[str] = None,
        region: Optional[str] = None,
        branch: Optional[str] = None,
        outlet: Optional[str] = None,
        sub_branch_cd: Optional[str] = None,
        alert_source: Optional[str] = None,
    ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """Get geographic analysis for suspicious customers."""
        try:
            where_conditions = []

            if start_date:
                start_timestamp = start_date.strftime('%Y-%m-%d %H:%M:%S')
                where_conditions.append(f"CAST(a.detection_date AS TIMESTAMP) >= CAST('{start_timestamp}' AS TIMESTAMP)")

            if end_date:
                end_timestamp = end_date.strftime('%Y-%m-%d %H:%M:%S')
                where_conditions.append(f"CAST(a.detection_date AS TIMESTAMP) <= CAST('{end_timestamp}' AS TIMESTAMP)")

            if area:
                where_conditions.append(f"b.area_nm = '{area}'")
            if region:
                where_conditions.append(f"b.region_nm = '{region}'")
            if branch:
                where_conditions.append(f"b.branch_nm = '{branch}'")
            if outlet:
                where_conditions.append(f"b.sub_branch_nm = '{outlet}'")
            if sub_branch_cd:
                where_conditions.append(f"b.sub_branch_cd = '{sub_branch_cd}'")
            if alert_source:
                where_conditions.append(f"a.alert_source = '{alert_source}'")

            where_clause = and_joiner.join(where_conditions)
            where_sql = f"WHERE {where_clause}" if where_conditions else ""

            region_query = f"""
                SELECT
                    b.region_nm as region,
                    COUNT(*) as count,
                    COUNT(DISTINCT a.cif) as unique_customers,
                    AVG(a.value_trx) as avg_value_trx,
                    SUM(a.value_trx) as total_value_trx,
                    AVG(a.value_nominal) as avg_value_nominal,
                    SUM(a.value_nominal) as total_value_nominal,
                    AVG(a.value_gram) as avg_value_gram,
                    SUM(a.value_gram) as total_value_gram
                FROM dm_tbl_sidik_det_suspicious_cust a
                LEFT JOIN vt_lookup_branch b
                ON a.branch_code = b.sub_branch_cd
                {where_sql}
                GROUP BY b.region_nm
                ORDER BY count DESC
            """

            area_query = f"""
                SELECT
                    b.area_nm as area,
                    COUNT(*) as count,
                    COUNT(DISTINCT a.cif) as unique_customers,
                    AVG(a.value_trx) as avg_value_trx,
                    SUM(a.value_trx) as total_value_trx,
                    AVG(a.value_nominal) as avg_value_nominal,
                    SUM(a.value_nominal) as total_value_nominal,
                    AVG(a.value_gram) as avg_value_gram,
                    SUM(a.value_gram) as total_value_gram
                FROM dm_tbl_sidik_det_suspicious_cust a
                LEFT JOIN vt_lookup_branch b
                ON a.branch_code = b.sub_branch_cd
                {where_sql}
                GROUP BY b.area_nm
                ORDER BY count DESC
            """

            branch_query = f"""
                SELECT
                    b.branch_nm as branch,
                    COUNT(*) as count,
                    COUNT(DISTINCT a.cif) as unique_customers,
                    AVG(a.value_trx) as avg_value_trx,
                    SUM(a.value_trx) as total_value_trx,
                    AVG(a.value_nominal) as avg_value_nominal,
                    SUM(a.value_nominal) as total_value_nominal,
                    AVG(a.value_gram) as avg_value_gram,
                    SUM(a.value_gram) as total_value_gram
                FROM dm_tbl_sidik_det_suspicious_cust a
                LEFT JOIN vt_lookup_branch b
                ON a.branch_code = b.sub_branch_cd
                {where_sql}
                GROUP BY b.branch_nm
                ORDER BY count DESC
            """

            logger.info(f"Executing geographic region query: {region_query}")
            logger.info(f"Executing geographic area query: {area_query}")
            logger.info(f"Executing geographic branch query: {branch_query}")

            region_df = self.execute_query(region_query)
            area_df = self.execute_query(area_query)
            branch_df = self.execute_query(branch_query)
            return region_df, area_df, branch_df

        except Exception as e:
            logger.error(f"Error fetching geographic analysis: {e}")
            return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()
    def get_trend_analysis(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        area: Optional[str] = None,
        region: Optional[str] = None,
        branch: Optional[str] = None,
        outlet: Optional[str] = None,
        sub_branch_cd: Optional[str] = None,
        group_by: Optional[str] = None,
        alert_source: Optional[str] = None
    ) -> pd.DataFrame:
        """Get trend analysis for suspicious customers."""
        try:
            logger.info(f"Fetching trend analysis with parameters: start_date={start_date}, end_date={end_date}, area={area}, region={region}, outlet={outlet}, sub_branch_cd={sub_branch_cd}, alert_source={alert_source}")

            if isinstance(start_date, str):
                start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            if isinstance(end_date, str):
                end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00'))

            where_conditions = []
            if start_date:
                start_timestamp = start_date.strftime('%Y-%m-%d %H:%M:%S')
                where_conditions.append(f"CAST(a.detection_date AS TIMESTAMP) >= CAST('{start_timestamp}' AS TIMESTAMP)")

            if end_date:
                end_timestamp = end_date.strftime('%Y-%m-%d %H:%M:%S')
                where_conditions.append(f"CAST(a.detection_date AS TIMESTAMP) <= CAST('{end_timestamp}' AS TIMESTAMP)")

            if area:
                where_conditions.append(f"b.area_nm = '{area}'")
            if region:
                where_conditions.append(f"b.region_nm = '{region}'")
            if branch:
                where_conditions.append(f"b.branch_nm = '{branch}'")
            if outlet:
                where_conditions.append(f"b.sub_branch_nm = '{outlet}'")
            if sub_branch_cd:
                where_conditions.append(f"b.sub_branch_cd = '{sub_branch_cd}'")
            if alert_source:
                where_conditions.append(f"a.alert_source = '{alert_source}'")

            where_clause = and_joiner.join(where_conditions)
            where_sql = f"WHERE {where_clause}" if where_conditions else ""
            date_format, date_alias = _get_trend_group_by(group_by)

            query = f"""
                    SELECT
                        {date_format} as {date_alias},
                        COUNT(*) as count,
                        COUNT(DISTINCT a.cif) as unique_customers,
                        AVG(a.value_trx) as avg_value_trx,
                        SUM(a.value_trx) as total_value_trx,
                        AVG(a.value_nominal) as avg_value_nominal,
                        SUM(a.value_nominal) as total_value_nominal,
                        AVG(a.value_gram) as avg_value_gram,
                        SUM(a.value_gram) as total_value_gram,
                        COUNT(DISTINCT a.symptoms) as unique_symptoms
                    FROM dm_tbl_sidik_det_suspicious_cust a
                    LEFT JOIN vt_lookup_branch b
                    ON a.branch_code=b.sub_branch_cd
                    {where_sql}
                    GROUP BY {date_format}
                    ORDER BY {date_alias}
                    """
            logger.info(f"Trend query: {query}")
            df = self.execute_query(query)
            return df
        except Exception as e:
            logger.error(f"Error fetching trend analysis: {e}")
            return pd.DataFrame()
    def get_risk_assesment(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        area: Optional[str] = None,
        region: Optional[str] = None,
        branch: Optional[str] = None,
        outlet: Optional[str] = None,
        sub_branch_cd: Optional[str] = None,
        alert_source: Optional[str] = None    
    ):
        """Get risk assesment analutics"""
        try:
            logger.info(f"Fetching risk assessment with date range: {start_date} to {end_date}, filters: area={area}, region={region}, outlet={outlet}, sub_branch_cd={sub_branch_cd}, alert_source={alert_source}")
    
            where_clause = _build_date_where_clause(start_date, end_date, alias='a', cast_timestamp=True)
            location_filters = []
            if area:
                location_filters.append(f"b.area_nm = '{area}'")
            if region:
                location_filters.append(f"b.region_nm = '{region}'")
            if branch:
                location_filters.append(f"b.branch_nm = '{branch}'")
            if outlet:
                location_filters.append(f"b.sub_branch_nm = '{outlet}'")
            if sub_branch_cd:
                location_filters.append(f"b.sub_branch_cd = '{sub_branch_cd}'")
            if alert_source:
                location_filters.append(f"a.alert_source = '{alert_source}'")
    
            if location_filters:
                where_clause = f"{where_clause} AND {' AND '.join(location_filters)}" if where_clause else f"WHERE {' AND '.join(location_filters)}"
    
            risk_query = f"""
            SELECT
                a.tingkat_risiko,
                COUNT(*) as count,
                COUNT(DISTINCT a.cif) as unique_customers,
                AVG(a.skor_risiko) as avg_skor_risiko,
                SUM(a.skor_risiko) as total_skor_risiko,
                MIN(a.skor_risiko) as min_skor_risiko,
                MAX(a.skor_risiko) as max_skor_risiko
            FROM dm_tbl_sidik_det_suspicious_cust a
            LEFT JOIN vt_lookup_branch b
            ON a.branch_code=b.sub_branch_cd
            {where_clause}
            GROUP BY
                a.tingkat_risiko
            ORDER BY
                a.tingkat_risiko
                
            """
    
            symptom_risk_query = f"""
            SELECT
                a.symptoms,
                COUNT(*) as count,
                AVG(a.skor_risiko) as avg_skor_risiko,
                SUM(a.skor_risiko) as total_skor_risiko,
                MAX(a.skor_risiko) as max_skor_risiko
            FROM dm_tbl_sidik_det_suspicious_cust a
            LEFT JOIN vt_lookup_branch b
            ON a.branch_code=b.sub_branch_cd
            {where_clause}
            GROUP BY a.symptoms
            ORDER BY avg_skor_risiko DESC
            LIMIT 10
            """
    
            logger.info("Executing risk assessment queries")
            risk_df = self.execute_query(risk_query)
            symptom_risk_df = self.execute_query(symptom_risk_query)

            return risk_df, symptom_risk_df
        except Exception as e:
            logger.error(f"Error fetching trend analysis: {e}")
            return pd.DataFrame(), pd.DataFrame()

    # start employee employee api
    def get_symptoms_list_employees(self) -> pd.DataFrame:
            """Fetch symptoms list from PostgreSQL"""
            try:
                query = f"""
                SELECT DISTINCT symptoms
                FROM dm_tbl_sidik_det_suspicious_emp
                WHERE symptoms IS NOT NULL 
                ORDER BY symptoms
                """
    
                with self.get_connection() as conn:
                    with conn.cursor() as cursor:
                        cursor.execute(query)
                        rows = cursor.fetchall()
                        columns = [desc[0] for desc in cursor.description]
                        df = pd.DataFrame(rows, columns=columns)
                        logger.info(f"Query executed successfully, got {len(df)} rows")
                        return df
            except Exception as e:
                logger.error(f"Error fetching symptoms list: {e}")
                logger.error(f"Query was: {query}")
                return pd.DataFrame(columns=['symptoms'])
    def fetch_suspicious_employees(
            self,
            start_date: Optional[datetime] = None,
            end_date: Optional[datetime] = None,
            cif: Optional[str] = None,
            symptoms: Optional[str] = None,
            area_nm: Optional[str] = None,
            region_nm: Optional[str] = None,
            branch_nm: Optional[str] = None,
            sub_branch_nm: Optional[str] = None,
            sub_branch_cd: Optional[str] = None,
            alert_source: Optional[str] = None,
            nik_pendek: Optional[str] = None,
            tingkat_risiko: Optional[str] = None,
            status: Optional[str] = None,
            keterangan: Optional[str] = None,
            updated_by: Optional[str] = None,
            update_time: Optional[datetime] = None,
            limit: int = 1000,
            offset: int = 0
        ) -> pd.DataFrame:
            """Fetch suspicious employees from postgres for employee detail"""
            
            # Build WHERE conditions
            where_conditions = []
            
            if start_date:
                # Use more precise timestamp format for better filtering
                start_timestamp = start_date.strftime('%Y-%m-%d %H:%M:%S')
                where_conditions.append(f"emp.detection_date >= CAST('{start_timestamp}' AS TIMESTAMP)")
    
            if end_date:
                # Use more precise timestamp format for better filtering
                end_timestamp = end_date.strftime('%Y-%m-%d %H:%M:%S')
                where_conditions.append(f"emp.detection_date <= CAST('{end_timestamp}' AS TIMESTAMP)")
            
            if symptoms:
                where_conditions.append(f"emp.symptoms LIKE '%{symptoms}%'")
            
            if area_nm:
                where_conditions.append(f"emp.area_nm = '{area_nm}'")
            
            if region_nm:
                where_conditions.append(f"emp.region_nm = '{region_nm}'")
    
            if branch_nm:
                where_conditions.append(f"emp.branch_nm = '{branch_nm}'")
    
            if sub_branch_nm:
                where_conditions.append(f"emp.sub_branch_nm = '{sub_branch_nm}'")
    
            if sub_branch_cd:
                where_conditions.append(f"emp.sub_branch_cd = '{sub_branch_cd}'")
            
            if alert_source == machine_learning:
                where_conditions.append(f"emp.symptoms LIKE '%{machine_learning}%'")
            if alert_source == rule_based:
                where_conditions.append(f"emp.symptoms NOT LIKE '%{machine_learning}%'")
            if tingkat_risiko:
                where_conditions.append(f"emp.tingkat_risiko = '{tingkat_risiko}'")
            if cif:
                where_conditions.append(f"emp.cif LIKE '%{cif}%'") 
            
            if nik_pendek:
                where_conditions.append(f"emp.nik_pendek = '{nik_pendek}'")
            
            where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
            
            query = f"""
            select distinct emp.*,
            ca.updated_by,
            ca.update_time,
            ca.new_status as status,
            ca.new_keterangan as keterangan
            from dm_tbl_sidik_fetch_suspicious_emp emp
            left join (select updated_by, update_time, nik_pendek, new_status, new_keterangan, new_assignee from dm_tbl_sidik_log_case_id_employees order by update_time desc) as ca
            on emp.nik_pendek = ca.nik_pendek and emp.region_nm = ca.new_assignee
            where {where_clause} 
            ORDER BY emp.detection_date DESC
            LIMIT {limit}
            OFFSET {offset}
            """
            
            try:
                logger.info(f"Executing query: {query}")
                df = self.execute_query(query)
                logger.info(f"Query executed successfully, got {len(df)} rows")
                logger.info(f"DataFrame dtypes before cleaning: {df.dtypes.to_dict()}")
    
                # Handle BigQuery data type conversion issues
                # Sometimes numeric fields are returned as strings even with correct schema
                numeric_fields = ['jumlah_symptoms', 'skor_risiko']
    
                for field in numeric_fields:
                    if field in df.columns:
                        # Convert string representations of numbers to actual numbers
                        df[field] = pd.to_numeric(df[field], errors='coerce')
    
                logger.info(f"DataFrame dtypes after numeric conversion: {df.dtypes.to_dict()}")
    
                df = clean_dataframe_for_json(df)
                logger.info(f"DataFrame dtypes after cleaning: {df.dtypes.to_dict()}")
                logger.info(f"Fetched {len(df)} suspicious employees")
    
                # Normalize numpy types after cleaning
                for col in df.columns:
                    df[col] = df[col].apply(
                        lambda x: x.item() if isinstance(x, np.generic) else x
                    )
    
                # Log sample values for timestamp columns
                if 'detection_date' in df.columns:
                    sample_val = df['detection_date'].iloc[0] if len(df) > 0 else None
                    logger.info(f"Sample detection_date value: {sample_val} (type: {type(sample_val)})")
                
                return df
            except Exception as e:
                logger.error(f"Error fetching suspicious employees: {e}")
                logger.error(f"Query was: {query}")
                return pd.DataFrame()
    
    def fetch_suspicious_employees_count(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        symptoms: Optional[str] = None,
        area_nm: Optional[str] = None,
        region_nm: Optional[str] = None,
        branch_nm: Optional[str] = None,
        sub_branch_nm: Optional[str] = None,
        sub_branch_cd: Optional[str] = None,
        outlet: Optional[str] = None,
        jumlah_symptoms: Optional[str] = None,
        tingkat_risiko: Optional[str] = None,
        nik_pendek: Optional[str] = None,
        alert_source: Optional[str] = None,
        cif: Optional[str] = None
    ) -> int:
        """Get total count of suspicious employees with minimal columns for pagination"""
        
        # Build WHERE conditions
        where_conditions = []
        
        if start_date:
            # Use more precise timestamp format for better filtering
            start_timestamp = start_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"emp.detection_date >= CAST('{start_timestamp}' AS TIMESTAMP)")

        if end_date:
            # Use more precise timestamp format for better filtering
            end_timestamp = end_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"emp.detection_date <= CAST('{end_timestamp}' AS TIMESTAMP)")
        
        if symptoms:
            where_conditions.append(f"emp.symptoms LIKE '%{symptoms}%'")
        
        if area_nm:
            where_conditions.append(f"emp.area_nm = '{area_nm}'")
        
        if region_nm:
            where_conditions.append(f"emp.region_nm = '{region_nm}'")

        if branch_nm:
            where_conditions.append(f"emp.branch_nm = '{branch_nm}'")

        if sub_branch_nm:
            where_conditions.append(f"emp.sub_branch_nm = '{sub_branch_nm}'")

        if sub_branch_cd:
            where_conditions.append(f"emp.sub_branch_cd = '{sub_branch_cd}'")

        if tingkat_risiko:
            where_conditions.append(f"emp.tingkat_risiko = '{tingkat_risiko}'")
        if alert_source:
            where_conditions.append(f"emp.alert_source LIKE '%{alert_source}%'")
        
        if cif:
            where_conditions.append(f"emp.cif LIKE '%{cif}%'") 
        
        if nik_pendek:
            where_conditions.append(f"emp.nik_pendek = '{nik_pendek}'")

        where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
        

        query = f"""
        SELECT COUNT(*) as total_count
        FROM (select distinct emp.*,
        ca.updated_by,
        ca.update_time,
        ca.new_status as status,
        ca.new_keterangan as keterangan
        from dm_tbl_sidik_fetch_suspicious_emp emp
        left join (select updated_by, update_time, nik_pendek, new_status, new_keterangan, new_assignee from dm_tbl_sidik_log_case_id_employees order by update_time desc) as ca
        on emp.nik_pendek = ca.nik_pendek and emp.region_nm = ca.new_assignee
        where {where_clause}
        ) as s   
        """
        
        try:
            logger.info(f"Executing count query: {query}")
            result = self.execute_query(query)
            total_count = int(result['total_count'].iloc[0])
            logger.info(f"Total count: {total_count}")
            return total_count
            
        except Exception as e:
            logger.error(f"Error getting suspicious customers count: {e}")
            return 0

    def get_case_id_employees(
            self,
            case_id: Optional[str] = None
        ) -> Optional[dict]:
            """fetch case_id data"""
            
            # Build WHERE conditions with parameters
            where_conditions = []
            
            if case_id:
                where_conditions.append(f"a.case_id = '{case_id}'")
            
            where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
            
            query = f"""
            SELECT distinct
                a.case_id,
                a.status,
                a.keterangan,
                a.assignee,
                a.update_time,
                a.detection_date,
                a.tingkat_risiko,
                b.log_id, 
                b.update_time as update_time_log
            FROM dm_tbl_sidik_fetch_caseid_emp a
            LEFT JOIN (
                SELECT case_id, 
                    log_id, 
                    update_time,
                    ROW_NUMBER() OVER (PARTITION BY case_id ORDER BY update_time DESC) as rn
                FROM dm_tbl_sidik_log_case_id_employees
            ) b ON a.case_id = b.case_id AND b.rn = 1
            WHERE {where_clause}
            ORDER BY b.update_time DESC, a.detection_date desc, a.tingkat_risiko DESC
            """
            
            try:
                logger.info(f"Executing query: {query}")
                df = self.execute_query(query)
                logger.info(f"Query executed successfully, got {len(df)} rows")
                logger.info(f"DataFrame dtypes before cleaning: {df.dtypes.to_dict()}")
    
                if df.empty:
                    return None
                
                result = df.iloc[0].to_dict()
                return result
            
            except Exception as e:
                logger.error(f"Error fetching get_case_id: {e}")
                logger.error(f"Query was: {query}")
                return None
    
        
    def fetch_caseid_employees(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        symptoms: Optional[str] = None,
        nik_pendek: Optional[str] = None,
        case_id: Optional[str] = None,
        kode_outlet: Optional[str] = None,
        area_nm: Optional[str] = None,
        region_nm: Optional[str] = None,
        branch_nm: Optional[str] = None,
        sub_branch_nm: Optional[str] = None,
        sub_branch_cd: Optional[str] = None,
        tingkat_risiko: Optional[str] = None,
        jumlah_symptoms: Optional[int] = None,
        alert_source: Optional[str] = None,
        status: Optional[str] = None,
        assignee: Optional[str] = None,
        keterangan: Optional[str] =None,
        log_id: Optional[str] = None,
        update_time: Optional[datetime] = None,
        limit: int = 1000,
        offset: int = 0
    ) -> pd.DataFrame:
        """fetch case_id data"""
        
        # Build WHERE conditions with parameters
        where_conditions = []
        
        if start_date:
            start_date = start_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"a.detection_date >= CAST('{start_date}' AS TIMESTAMP)")

        if end_date:
            end_date = end_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"a.detection_date <= CAST('{end_date}' AS TIMESTAMP)")
        
        if symptoms:
            where_conditions.append(f"a.symptoms LIKE '%{symptoms}%'")
        
        if area_nm:
            where_conditions.append(f"a.area_nm = '{area_nm}'")
        
        if region_nm:
            where_conditions.append(f"(a.region_nm = '{region_nm}' or a.assignee = LOWER('{region_nm}'))")
    
        if branch_nm:
            where_conditions.append(f"a.branch_nm = '{branch_nm}'")

        if sub_branch_nm:
            where_conditions.append(f"a.sub_branch_nm = '{sub_branch_nm}'")

        if sub_branch_cd:
            where_conditions.append(f"a.sub_branch_cd = '{sub_branch_cd}'")

        if kode_outlet:
            where_conditions.append(f"a.sub_branch_cd = '{kode_outlet}'")
            
        if jumlah_symptoms:
            where_conditions.append(f"a.jumlah_symptoms = {jumlah_symptoms}")

        if alert_source:
            where_conditions.append(f"alert_source LIKE '%{alert_source}%'")

        if status is not None:
            empty_status = "a.status IS NULL"
            if status.lower() == 'null':
                where_conditions.append(empty_status)
            elif status.lower() == 'none':
                where_conditions.append(empty_status)
            else:
                where_conditions.append(f"a.status = '{status}'")
        
        if case_id:
            where_conditions.append(f"a.case_id = '{case_id}'")

        if nik_pendek:
            where_conditions.append(f"a.nik_pendek = '{nik_pendek}'")

        if keterangan:
            where_conditions.append(f"a.keterangan LIKE '%{keterangan}%'")

        if log_id:
            where_conditions.append(f"a.log_id = '{log_id}'")

        if assignee:
            where_conditions.append(f"a.assignee = '{assignee}'")

        if update_time:
            update_time_str = update_time.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"a.update_time >= TIMESTAMP('{update_time_str}')")
        if tingkat_risiko:
            where_conditions.append(f"a.tingkat_risiko = '{tingkat_risiko}'")
        where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
        
        query = f"""
        select distinct
            * 
        from (
        SELECT DISTINCT
        a.case_id,
        a.nik_pendek,
        a.detection_date,
        a.symptoms,
        a.tingkat_risiko,
        a.status,
        a.keterangan,
        a.area_nm,
        a.region_nm,
        a.branch_nm,
        a.sub_branch_nm,
        a.sub_branch_cd,
        a.assignee,
        a.update_time,
        case
            when a.symptoms like '%Machine Learning' then 'Machine Learning'
            else 'Rule-Based'
        end as alert_source,
        b.log_id,
        b.update_time as update_time_log
        from dm_tbl_sidik_fetch_caseid_emp a
            LEFT JOIN (
                SELECT case_id, 
                    log_id, 
                    update_time,
                    ROW_NUMBER() OVER (PARTITION BY case_id ORDER BY update_time DESC) as rn
                FROM dm_tbl_sidik_log_case_id_employees
            ) as b ON a.case_id = b.case_id AND b.rn = 1
        WHERE {where_clause}
        ORDER BY b.update_time, a.detection_date, a.tingkat_risiko DESC
        ) as emp
        LIMIT {limit}
        OFFSET {offset}
        """
        
        try:
            logger.info(f"Executing query: {query}")
            df = self.execute_query(query)
            logger.info(f"Query executed successfully, got {len(df)} rows")
            logger.info(f"DataFrame dtypes before cleaning: {df.dtypes.to_dict()}")

            # Handle BigQuery data type conversion issues
            # Sometimes numeric fields are returned as strings even with correct schema
            numeric_fields = ['jumlah_symptoms', 'skor_risiko'] # Without 'value_nominal','value_trx', 'value_gram'

            for field in numeric_fields:
                if field in df.columns:
                    # Convert string representations of numbers to actual numbers
                    df[field] = pd.to_numeric(df[field], errors='coerce')

            logger.info(f"DataFrame dtypes after numeric conversion: {df.dtypes.to_dict()}")

            df = clean_dataframe_for_json(df)
            logger.info(f"DataFrame dtypes after cleaning: {df.dtypes.to_dict()}")
            logger.info(f"Fetched {len(df)} suspicious employees")

            # Normalize numpy types after cleaning
            for col in df.columns:
                df[col] = df[col].apply(
                    lambda x: x.item() if isinstance(x, np.generic) else x
                )

            # Log sample values for timestamp columns
            if 'detection_date' in df.columns:
                sample_val = df['detection_date'].iloc[0] if len(df) > 0 else None
                logger.info(f"Sample detection_date value: {sample_val} (type: {type(sample_val)})")
            
            return df
        
        except Exception as e:
            logger.error(f"Error fetching suspicious employees: {e}")
            logger.error(f"Query was: {query}")
            return pd.DataFrame(columns=[
                'case_id', 'nik_pendek', 'detection_date', 'symptoms', 
                'alert_source', 'status', 'keterangan', 'area_nm', 'region_nm', 'branch_nm', 'sub_branch_nm', 'jumlah_symptoms', 'tingkat_risiko', 'assignee', 'update_time'
            ])

    def get_caseid_count_employees(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        symptoms: Optional[str] = None,
        case_id: Optional[str] = None,
        nik_pendek: Optional[str] = None,
        area_nm: Optional[str] = None,
        region_nm: Optional[str] = None,
        branch_nm: Optional[str] = None,
        sub_branch_nm: Optional[str] = None,
        sub_branch_cd: Optional[str] = None,
        kode_outlet: Optional[str] = None,
        tingkat_risiko: Optional[str] = None,
        jumlah_symptoms: Optional[str] = None,
        status: Optional[str] = None,
        assignee: Optional[str] = None,
        update_time: Optional[datetime] = None,
        keterangan: Optional[str] = None,
        alert_source: Optional[str] = None
    ) -> int:
        """Get total count of suspicious employees for pagination"""
        
        # Build WHERE conditions with parameters (same logic as fetch_caseid)
        where_conditions = []
        
        if start_date:
            start_date = start_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"a.detection_date >= CAST('{start_date}' AS TIMESTAMP)")

        if end_date:
            end_date = end_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"a.detection_date <= CAST('{end_date}' AS TIMESTAMP)")
        
        if symptoms:
            where_conditions.append(f"a.symptoms LIKE '%{symptoms}%'")
        
        if area_nm:
            where_conditions.append(f"a.area_nm = '{area_nm}'")
        
        if region_nm:
            where_conditions.append(f"a.region_nm = '{region_nm}'")

        if branch_nm:
            where_conditions.append(f"(a.region_nm = '{region_nm}' or a.assignee = LOWER('{region_nm}'))")

        if sub_branch_nm:
            where_conditions.append(f"a.sub_branch_nm = '{sub_branch_nm}'")

        if sub_branch_cd:
            where_conditions.append(f"a.sub_branch_cd = '{sub_branch_cd}'")

        if kode_outlet:
            where_conditions.append(f"a.sub_branch_cd = '{kode_outlet}'")

        if jumlah_symptoms:
            where_conditions.append(f"a.jumlah_symptoms = {jumlah_symptoms}")

        if alert_source:
            where_conditions.append(f"alert_source LIKE '%{alert_source}%'")
            
        if status is not None:
            empty_status = "a.status IS NULL"
            if status.lower() == 'null':
                where_conditions.append(empty_status)
            elif status.lower() == 'none':
                where_conditions.append(empty_status)
            else:
                where_conditions.append(f"a.status = '{status}'")
        
        if case_id:
            where_conditions.append(f"a.case_id = '{case_id}'")

        if nik_pendek:
            where_conditions.append(f"a.nik_pendek = '{nik_pendek}'")
        
        if assignee:
            where_conditions.append(f"a.assignee = '{assignee}'")

        if update_time:
            update_time_str = update_time.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"a.update_time >= TIMESTAMP('{update_time_str}')")

        if keterangan:
            where_conditions.append(f"a.keterangan LIKE '%{keterangan}%'")
        if tingkat_risiko:
            where_conditions.append(f"a.tingkat_risiko = '{tingkat_risiko}'")
        where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
        
        query = f"""
        SELECT COUNT(*) as total_count
        FROM (
        select distinct
                    * 
                from (
                SELECT DISTINCT
                a.case_id,
                a.nik_pendek,
                a.detection_date,
                a.symptoms,
                a.tingkat_risiko,
                a.status,
                a.keterangan,
                a.area_nm,
                a.region_nm,
                a.branch_nm,
                a.sub_branch_nm,
                a.sub_branch_cd,
                a.assignee,
                a.update_time,
                case
                    when a.symptoms like '%Machine Learning' then 'Machine Learning'
                    else 'Rule-Based'
                end as alert_source,
                b.log_id,
                b.update_time as update_time_log
                from dm_tbl_sidik_fetch_caseid_emp a
                LEFT JOIN (
                    SELECT case_id, 
                        log_id, 
                        update_time,
                        ROW_NUMBER() OVER (PARTITION BY case_id ORDER BY update_time DESC) as rn
                    FROM dm_tbl_sidik_log_case_id_employees
                ) as b ON a.case_id = b.case_id AND b.rn = 1
                WHERE {where_clause}
                ) as tab) as emp
        
        """
        
        try:
            logger.info(f"Executing count query: {query}")
            result = self.execute_query(query)
            total_count = int(result['total_count'].iloc[0])
            logger.info(f"Total count: {total_count}")
            return total_count
            
        except Exception as e:
            logger.error(f"Error getting case_id count: {e}")
            return 0
        
    def update_case_status_employees(
            self, 
            case_id: str, 
            new_status: str,
            new_keterangan: Optional[str] = None,
            new_assignee: Optional[str] = None
        ) -> bool:
        """update status berdasarkan case_id"""
        try:
            
            # Use parameterized query to prevent SQL injection
            query = """
            UPDATE dm_tbl_sidik_fetch_caseid_emp 
            SET status = %s, keterangan = %s, assignee = %s, update_time = CURRENT_TIMESTAMP
            WHERE case_id = %s
            """
            
            logger.info(f"Executing status update for case_id: {case_id} to status: {new_status}, keterangan:{new_keterangan}")
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, (new_status, new_keterangan, new_assignee, case_id))
                    affected_rows = cursor.rowcount
                conn.commit()
            
            # Check if any rows were actually updated
            if affected_rows > 0:
                logger.info(f"Successfully updated status for case_id: {case_id}")
                return True
            else:
                logger.warning("No case found. No rows updated.")
                return False
                
        except Exception as e:
            logger.error(f"Error updating status for case_id {case_id}: {e}")
            return False # Return False on any exception

    def fetch_case_log_employees(
        self,
        case_id: str,
        # log_id: Optional[str] = None,
    ) -> list:
        "Fetch case status & keterangan log from PostgreSQL"
        try:
            
            query = """
            SELECT *
            FROM dm_tbl_sidik_log_case_id_employees
            WHERE case_id = %s
            ORDER BY update_time DESC
            """
            
            logger.info(f"Fetching audit log for case_id: {case_id}")
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, (case_id,))
                    rows = cursor.fetchall()
                    columns = [desc[0] for desc in cursor.description]
                    df_log = pd.DataFrame(rows, columns=columns)
            
            df_log = clean_dataframe_for_json(df_log)
            records = df_log.to_dict("records") if not df_log.empty else []
            
            logger.info(f"Success fetching status & keterangan log for case_id: {case_id}, got {len(records)} rows")
            return records
        except Exception as e:
            logger.error(f"Error fetching status & keterangan employeeslog for case_id {case_id}: {e}")
            return []

    def insert_case_log_employees(
        self,
        case_id: str,
        old_status: str,
        new_status: str,
        old_keterangan: str,
        new_keterangan: str,
        old_assignee: str,
        new_assignee: str,
        updated_by: str,
        updated_by_role: str,
        update_time: datetime,
        log_id: str
    ) -> bool:
        "Insert case status & keterangan log to PostgreSQL"
        try:
            
            query = """
            INSERT INTO dm_tbl_sidik_log_case_id_employees
            (case_id, old_status, new_status, old_keterangan, new_keterangan, old_assignee, new_assignee, updated_by, updated_by_role, update_time, log_id, nik_pendek)
            VALUES
            (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            logger.info(f"Inserting audit log for case_id: {case_id}")
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, (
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
                        log_id, 
                        case_id[:-11]))
                conn.commit()
            
            logger.info(f"Success insert status & keterangan log for case_id: {case_id}")

            query = """
            INSERT INTO dm_tbl_sidik_batch_email
            (case_id, assignee, is_sent, id, sent_at)
            VALUES
            (%s, %s, %s, %s, %s)
            """
            
            logger.info(f"kirim ke batch email: {case_id}")
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, (
                        case_id, 
                        new_assignee,
                        False,
                        None,
                        None
                    ))
                conn.commit()
            
            logger.info(f"Success insert batch kirim email untuk: {case_id}")
            return True

        except Exception as e:
            logger.error(f"Error insert status & keterangan log for case_id {case_id}: {e}")
            return False
    def get_symptom_distribution_emp(
            self,
            start_date: Optional[datetime] = None,
            end_date: Optional[datetime] = None,
            area: Optional[str] = None,
            region: Optional[str] = None,
            branch: Optional[str] = None,
            outlet: Optional[str] = None,
            sub_branch_cd: Optional[str] = None,
            alert_source: Optional[str] = None,
        ) -> pd.DataFrame:
            """Get symptom distribution for suspicious customers."""
    
            where_conditions = []
    
            if start_date:
                start_timestamp = start_date.strftime('%Y-%m-%d %H:%M:%S')
                where_conditions.append(f"CAST(a.detection_date AS TIMESTAMP) >= CAST('{start_timestamp}' AS TIMESTAMP)")
    
            if end_date:
                end_timestamp = end_date.strftime('%Y-%m-%d %H:%M:%S')
                where_conditions.append(f"CAST(a.detection_date AS TIMESTAMP) <= CAST('{end_timestamp}' AS TIMESTAMP)")
    
            if area:
                where_conditions.append(f"b.area_nm = '{area}'")
            if region:
                where_conditions.append(f"b.region_nm = '{region}'")
            if branch:
                where_conditions.append(f"b.branch_nm = '{branch}'")
            if outlet:
                where_conditions.append(f"b.sub_branch_nm = '{outlet}'")
            if sub_branch_cd:
                where_conditions.append(f"b.sub_branch_cd = '{sub_branch_cd}'")
            if alert_source:
                where_conditions.append(f"a.alert_source = '{alert_source}'")
            
            where_clause = and_joiner.join(where_conditions)
            where_sql = f"WHERE {where_clause}" if where_conditions else ""
    
            query = f"""
                            SELECT
                                 a.symptoms,
                                 COUNT(*) as count,
                                 COUNT(DISTINCT a.nik_pendek) as unique_employees,
                                 a.tingkat_risiko
                             FROM dm_tbl_sidik_det_suspicious_emp a
                             LEFT JOIN vt_lookup_branch b
                             ON a.sub_branch_cd=b.sub_branch_cd
                             where {where_clause}
                             GROUP BY symptoms
                             , tingkat_risiko
                             ORDER BY count DESC
                             
                            """
    
            try:
                with self.get_connection() as conn:
                    with conn.cursor() as cursor:
                        cursor.execute(query)
                        rows = cursor.fetchall()
                        columns = [desc[0] for desc in cursor.description]
                        df = pd.DataFrame(rows, columns=columns)
                logger.info(f"Fetched symptom distribution, got {len(df)} rows")
                return df
    
            except Exception as e:
                logger.error(f"Error fetching symptom distribution: {e}")
                logger.error(f"Query was: {query}")
                return pd.DataFrame(columns=[
                    'symptoms', 'count', 'unique_employees',
                    'tingkat_risiko'
                ])
    
    def get_geographic_analysis_emp(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        area: Optional[str] = None,
        region: Optional[str] = None,
        branch: Optional[str] = None,
        outlet: Optional[str] = None,
        sub_branch_cd: Optional[str] = None,
        alert_source: Optional[str] = None,
    ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """Get geographic analysis for suspicious customers."""
        try:
            where_conditions = []

            if start_date:
                start_timestamp = start_date.strftime('%Y-%m-%d %H:%M:%S')
                where_conditions.append(f"CAST(a.detection_date AS TIMESTAMP) >= CAST('{start_timestamp}' AS TIMESTAMP)")

            if end_date:
                end_timestamp = end_date.strftime('%Y-%m-%d %H:%M:%S')
                where_conditions.append(f"CAST(a.detection_date AS TIMESTAMP) <= CAST('{end_timestamp}' AS TIMESTAMP)")

            if area:
                where_conditions.append(f"b.area_nm = '{area}'")
            if region:
                where_conditions.append(f"b.region_nm = '{region}'")
            if branch:
                where_conditions.append(f"b.branch_nm = '{branch}'")
            if outlet:
                where_conditions.append(f"b.sub_branch_nm = '{outlet}'")
            if sub_branch_cd:
                where_conditions.append(f"b.sub_branch_cd = '{sub_branch_cd}'")
            if alert_source:
                where_conditions.append(f"a.alert_source = '{alert_source}'")

            where_clause = and_joiner.join(where_conditions)
            where_sql = f"WHERE {where_clause}" if where_conditions else ""

            region_query = f"""
                SELECT
                    b.region_nm as region,
                    COUNT(*) as count,
                    COUNT(DISTINCT a.nik_pendek) as unique_employees
                FROM dm_tbl_sidik_det_suspicious_emp a
                LEFT JOIN vt_lookup_branch b
                ON a.sub_branch_cd = b.sub_branch_cd
                {where_sql}
                GROUP BY b.region_nm
                ORDER BY count DESC
            """

            area_query = f"""
                SELECT
                    b.area_nm as area,
                    COUNT(*) as count,
                    COUNT(DISTINCT a.nik_pendek) as unique_employees
                FROM dm_tbl_sidik_det_suspicious_emp a
                LEFT JOIN vt_lookup_branch b
                ON a.sub_branch_cd = b.sub_branch_cd
                {where_sql}
                GROUP BY b.area_nm
                ORDER BY count DESC
            """

            branch_query = f"""
                SELECT
                    b.branch_nm as branch,
                    COUNT(*) as count,
                    COUNT(DISTINCT a.nik_pendek) as unique_employees
                FROM dm_tbl_sidik_det_suspicious_emp a
                LEFT JOIN vt_lookup_branch b
                ON a.sub_branch_cd = b.sub_branch_cd
                {where_sql}
                GROUP BY b.branch_nm
                ORDER BY count DESC
            """

            logger.info(f"Executing geographic region query: {region_query}")
            logger.info(f"Executing geographic area query: {area_query}")
            logger.info(f"Executing geographic branch query: {branch_query}")

            region_df = self.execute_query(region_query)
            area_df = self.execute_query(area_query)
            branch_df = self.execute_query(branch_query)
            return region_df, area_df, branch_df

        except Exception as e:
            logger.error(f"Error fetching geographic analysis: {e}")
            return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()
    def get_trend_analysis_emp(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        area: Optional[str] = None,
        region: Optional[str] = None,
        branch: Optional[str] = None,
        outlet: Optional[str] = None,
        sub_branch_cd: Optional[str] = None,
        group_by: Optional[str] = None,
        alert_source: Optional[str] = None
    ) -> pd.DataFrame:
        """Get trend analysis for suspicious customers."""
        try:
            logger.info(f"Fetching trend analysis with parameters: start_date={start_date}, end_date={end_date}, area={area}, region={region}, outlet={outlet}, sub_branch_cd={sub_branch_cd}, alert_source={alert_source}")

            if isinstance(start_date, str):
                start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            if isinstance(end_date, str):
                end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00'))

            where_conditions = []
            if start_date:
                start_timestamp = start_date.strftime('%Y-%m-%d %H:%M:%S')
                where_conditions.append(f"CAST(a.detection_date AS TIMESTAMP) >= CAST('{start_timestamp}' AS TIMESTAMP)")

            if end_date:
                end_timestamp = end_date.strftime('%Y-%m-%d %H:%M:%S')
                where_conditions.append(f"CAST(a.detection_date AS TIMESTAMP) <= CAST('{end_timestamp}' AS TIMESTAMP)")

            if area:
                where_conditions.append(f"b.area_nm = '{area}'")
            if region:
                where_conditions.append(f"b.region_nm = '{region}'")
            if branch:
                where_conditions.append(f"b.branch_nm = '{branch}'")
            if outlet:
                where_conditions.append(f"b.sub_branch_nm = '{outlet}'")
            if sub_branch_cd:
                where_conditions.append(f"b.sub_branch_cd = '{sub_branch_cd}'")
            if alert_source:
                where_conditions.append(f"a.alert_source = '{alert_source}'")

            where_clause = and_joiner.join(where_conditions)
            where_sql = f"WHERE {where_clause}" if where_conditions else ""
            date_format, date_alias = _get_trend_group_by(group_by)

            query = f"""
                    SELECT
                        {date_format} as {date_alias},
                        COUNT(*) as count,
                        COUNT(DISTINCT nik_pendek) as unique_employees,
                        COUNT(DISTINCT symptoms) as unique_symptoms
                    FROM dm_tbl_sidik_det_suspicious_emp a
                    LEFT JOIN vt_lookup_branch b
                    ON a.sub_branch_cd = b.sub_branch_cd
                    
                    {where_sql}
                    GROUP BY {date_format}
                    ORDER BY {date_alias} ASC
                    """
            logger.info(f"Trend query: {query}")
            df = self.execute_query(query)
            return df
        except Exception as e:
            logger.error(f"Error fetching trend analysis: {e}")
            return pd.DataFrame()
        
    def get_risk_assesment_emp(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        area: Optional[str] = None,
        region: Optional[str] = None,
        branch: Optional[str] = None,
        outlet: Optional[str] = None,
        sub_branch_cd: Optional[str] = None,
        alert_source: Optional[str] = None    
    ):
        """Get risk assesment analutics"""
        try:
            logger.info(f"Fetching risk assessment with date range: {start_date} to {end_date}, filters: area={area}, region={region}, branch={branch}, outlet={outlet}, sub_branch_cd={sub_branch_cd}, alert_source={alert_source}")

            where_clause = _build_date_where_clause(start_date, end_date, alias='a', cast_timestamp=True)
            location_filters = []
            if area:
                location_filters.append(f"b.area_nm = '{area}'")
            if region:
                location_filters.append(f"b.region_nm = '{region}'")
            if branch:
                location_filters.append(f"b.branch_nm = '{branch}'")
            if outlet:
                location_filters.append(f"b.sub_branch_nm = '{outlet}'")
            if sub_branch_cd:
                location_filters.append(f"b.sub_branch_cd = '{sub_branch_cd}'")
            if alert_source:
                location_filters.append(f"a.alert_source = '{alert_source}'")
    
            if location_filters:
                where_clause = f"{where_clause} AND {' AND '.join(location_filters)}" if where_clause else f"WHERE {' AND '.join(location_filters)}"
    
            risk_query = f"""
            with skor_risk as (
                SELECT 
                a.symptoms, 
                a.nik_pendek,
                a.tingkat_risiko,
                a.detection_date,
                case 
                    when a.tingkat_risiko='High' then  5
                    when a.tingkat_risiko='Moderate to High' then 4
                    when a.tingkat_risiko='Moderate' then 3
                else 4
                end as skor_risiko
            FROM dm_tbl_sidik_sum_suspicious_emp a
            left JOIN vt_lookup_branch b
            ON a.sub_branch_cd = b.sub_branch_cd
            {where_clause}
            )
            select 
            tingkat_risiko,
                COUNT(*) as count,
                COUNT(DISTINCT nik_pendek) as unique_employees,
                AVG(skor_risiko) as avg_skor_risiko,
                SUM(skor_risiko) as total_skor_risiko,
                MIN(skor_risiko) as min_skor_risiko,
                MAX(skor_risiko) as max_skor_risiko
            from skor_risk
            GROUP BY
                tingkat_risiko
            ORDER BY
                tingkat_risiko
                --COUNT(*) DESC
                
            """
    
            symptom_risk_query = f"""
            
                    with skor_risk as (
                    SELECT 
                        a.symptoms, 
                        a.nik_pendek,
                        a.tingkat_risiko,
                        case 
                        when a.tingkat_risiko='High' then  5
                        when a.tingkat_risiko='Moderate to High' then 4
                        when a.tingkat_risiko='Moderate' then 3
                        else 4
                        end as skor_risiko,
                        a.detection_date
                    FROM dm_tbl_sidik_sum_suspicious_emp a
                    left JOIN vt_lookup_branch b
                    ON a.sub_branch_cd = b.sub_branch_cd 
                    {where_clause}
                    )
                    SELECT
                                symptoms,
                                COUNT(*) as count,
                                AVG(skor_risiko) as avg_skor_risiko,
                                SUM(skor_risiko) as total_skor_risiko,
                                MAX(skor_risiko) as max_skor_risiko
                    from skor_risk
                    GROUP BY symptoms
                    ORDER BY avg_skor_risiko DESC
                    LIMIT 10
                    """
    
            logger.info("Executing risk assessment queries")
            risk_df = self.execute_query(risk_query)
            symptom_risk_df = self.execute_query(symptom_risk_query)

            return risk_df, symptom_risk_df
        except Exception as e:
            logger.error(f"Error fetching trend analysis: {e}")
            return pd.DataFrame(), pd.DataFrame()