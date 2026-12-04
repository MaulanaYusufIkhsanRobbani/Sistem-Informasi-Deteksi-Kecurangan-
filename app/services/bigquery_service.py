"""BigQuery service for data retrieval"""
import json
import os
import logging
import re
import numpy as np
from typing import List, Dict, Any, Optional
from datetime import datetime
import pandas as pd
from google.cloud import bigquery
from google.oauth2 import service_account
from ..models import UserMngt, UserUpdateRequest
from ..config import get_bigquery_config

logger = logging.getLogger(__name__)

and_joiner = " AND " # used for repeatable query to defy an annoying sonarcube sast
or_joiner = " OR " # used for repeatable query to defy an annoying sonarcube sast

machine_learning = 'Machine Learning'
rule_based = 'Rule-Based'
where = "WHERE "

TABLE_ENV = os.getenv("TABLE_ENV")  # Default to 'dev' if not set


def _normalize_scalar(value: Any) -> Any:
    if pd.isna(value):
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
    return series.apply(lambda x: '' if pd.isna(x) or str(x).strip().lower() in ['nat', 'nan', 'none', 'null', 'inf', '-inf'] else str(x))


def _clean_optional_string(series: pd.Series) -> pd.Series:
    return series.apply(lambda x: None if pd.isna(x) or str(x).strip().lower() in ['nat', 'nan', 'none', 'null', 'inf', '-inf'] else str(x))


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
    df_clean = df_clean.replace([np.inf, -np.inf], np.nan)

    value_fields = ['value_trx', 'value_nominal', 'value_gram', 'skor_risiko']
    df_clean = _coerce_numeric_fields(df_clean, value_fields)
    if any(field in df_clean.columns for field in value_fields):
        logger.info(f"Coerced numeric value fields: {[f for f in value_fields if f in df_clean.columns]}")

    df_clean = df_clean.map(_normalize_scalar)

    required_string_fields = ['kode_outlet', 'cif', 'symptoms', 'tingkat_risiko', 'branch_nm', 'area_nm', 'region_nm', 'nama_outlet']
    for field in required_string_fields:
        if field in df_clean.columns:
            df_clean[field] = _clean_required_string(df_clean[field])

    for col in df_clean.columns:
        if df_clean[col].dtype == object:
            df_clean[col] = _clean_optional_string(df_clean[col])

    df_clean = df_clean.replace({np.nan: None})
    logger.info(f"Final dtypes after cleaning: {df_clean.dtypes.to_dict()}")
    return df_clean

def _build_where_clause_suspicious_cust(
        start_date,
        end_date,
        symptoms,
        branch_code,
        area,
        region,
        branch,
        sub_branch,
        outlet,
        tingkat_risiko,
        jumlah_symptoms,
        alert_source,
        cif,
        status,
        case_id,
        keterangan,
        update_time,
        updated_by
):
    where_conditions = []
            
    if start_date:
        # Use more precise timestamp format for better filtering
        start_timestamp = start_date.strftime('%Y-%m-%d %H:%M:%S')
        where_conditions.append(f"s.detection_date >= CAST('{start_timestamp}' AS TIMESTAMP)")

    if end_date:
        # Use more precise timestamp format for better filtering
        end_timestamp = end_date.strftime('%Y-%m-%d %H:%M:%S')
        where_conditions.append(f"s.detection_date <= CAST('{end_timestamp}' AS TIMESTAMP)")
    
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
    if alert_source == machine_learning:
        where_conditions.append("s.alert_source IN ('Machine Learning')")
    if alert_source == rule_based:
        where_conditions.append("s.alert_source IN ('Rule-Based')")
    if cif:
        where_conditions.append(f"s.cif LIKE '%{cif}%'") 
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
    return where_clause

def _build_where_clause_suspicious_cust_less(
        start_date,
        end_date,
        symptoms,
        branch_code,
        area,
        region,
        branch,
        sub_branch,
        outlet,
        kode_outlet,
        tingkat_risiko,
        jumlah_symptoms,
        alert_source,
        cif
):
    where_conditions = []
            
    if start_date:
        # Use more precise timestamp format for better filtering
        start_timestamp = start_date.strftime('%Y-%m-%d %H:%M:%S')
        where_conditions.append(f"s.detection_date >= CAST('{start_timestamp}' AS TIMESTAMP)")

    if end_date:
        # Use more precise timestamp format for better filtering
        end_timestamp = end_date.strftime('%Y-%m-%d %H:%M:%S')
        where_conditions.append(f"s.detection_date <= CAST('{end_timestamp}' AS TIMESTAMP)")
    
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
    return where_clause

def safe_float(value):
    if pd.isna(value) or value is None:
        return 0.0
    try:
        val = float(value)
        return val if np.isfinite(val) else 0.0
    except (ValueError, TypeError, OverflowError):
        return 0.0

def safe_int(value):
    if pd.isna(value) or value is None:
        return 0
    try:
        val = int(float(value))  # Convert to float first to handle scientific notation
        return val if np.isfinite(val) else 0
    except (ValueError, TypeError, OverflowError):
        return 0

def _if_else_stat(stats):
    if pd.notna(stats['earliest_detection']):
        earliest_detection = stats['earliest_detection']
        # If it's a pandas Timestamp, convert to string format
        if hasattr(earliest_detection, 'strftime'):
            earliest_detection = earliest_detection.strftime('%Y-%m-%d %H:%M:%S')
        elif hasattr(earliest_detection, 'to_pydatetime'):
            earliest_detection = earliest_detection.to_pydatetime().strftime('%Y-%m-%d %H:%M:%S')

    if pd.notna(stats['latest_detection']):
        latest_detection = stats['latest_detection']
        # If it's a pandas Timestamp, convert to string format
        if hasattr(latest_detection, 'strftime'):
            latest_detection = latest_detection.strftime('%Y-%m-%d %H:%M:%S')
        elif hasattr(latest_detection, 'to_pydatetime'):
            latest_detection = latest_detection.to_pydatetime().strftime('%Y-%m-%d %H:%M:%S')

    return earliest_detection, latest_detection


class BigQueryService:
    """Service for BigQuery operations"""
    
    def __init__(self):
        self.config = get_bigquery_config()
        self.clients = {}
        try:
            self._initialize_clients()
        except Exception as e:
            logger.warning(f"BigQuery clients not initialized: {e}")
    
    def _initialize_clients(self):
        """Initialize BigQuery clients for both projects"""
        for project_type, config in self.config.items():
            try:
                if isinstance(config['service_account_path'], dict) and config['service_account_path']:
                     # Use service account info dict directly
                    credentials = service_account.Credentials.from_service_account_info(
                        config['service_account_path']
                    )
                    logger.info(f"Using service account info for {credentials.project_id} for {project_type}")
                    client = bigquery.Client(
                        project=config['project_id'], 
                        credentials=credentials
                    )
                elif config['service_account_path'] and isinstance(config['service_account_path'], str) and os.path.exists(config['service_account_path']):
                    # Use service account file
                    credentials = service_account.Credentials.from_service_account_file(
                        config['service_account_path']
                    )
                    logger.info(f"Using service account file for {credentials.project_id} for {project_type}")
                    client = bigquery.Client(
                        project=config['project_id'], 
                        credentials=credentials
                    )
                else:
                    # Use default credentials (ADC)
                    logger.warning(f"Service account file not found for {project_type}, using default credentials")
                    client = bigquery.Client(project=config['project_id'])
                
                self.clients[project_type] = client
                logger.info(f"✓ Initialized BigQuery client for {project_type}: {config['project_id']}")
                
            except Exception as e:
                logger.error(f"✗ Failed to initialize client for {project_type}: {e}")
                raise

    def get_client(self, project_type: str) -> bigquery.Client:
        """Get BigQuery client for specific project type"""
        if project_type not in self.clients:
            raise ValueError(f"No client configured for project type: {project_type}")
        return self.clients[project_type]

    def _get_user_table_id(self) -> str:
        """Return the configured fully qualified BigQuery user table."""
        table_id = self.config.get("name", {}).get("user_table_id", "").strip()
        parts = table_id.split(".")
        if len(parts) != 3 or any(
            not re.fullmatch(r"[A-Za-z0-9_-]+", part) for part in parts
        ):
            raise ValueError(
                "Set BIGQUERY_USER_TABLE to a fully qualified "
                "project.dataset.table identifier"
            )
        return f"`{table_id}`"

    def get_user_by_nik(self, nik: str) -> Optional[UserMngt]:
        """Get a user by NIK from BigQuery."""
        try:
            client = self.get_client("name")
            query = f"""
            SELECT nik, nama, role_code, description, unit_kerja
            FROM {self._get_user_table_id()}
            WHERE nik = @nik
            LIMIT 1
            """
            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("nik", "STRING", nik)
                ]
            )
            row = next(iter(client.query(query, job_config=job_config).result()), None)
            return UserMngt(**dict(row.items())) if row is not None else None
        except Exception:
            logger.exception("Error getting user by NIK from BigQuery")
            raise

    def get_all_users(self) -> List[UserMngt]:
        """Get all users from BigQuery."""
        try:
            client = self.get_client("name")
            query = f"""
            SELECT nik, nama, role_code, description, unit_kerja
            FROM {self._get_user_table_id()}
            ORDER BY nik
            """
            rows = client.query(query).result()
            return [UserMngt(**dict(row.items())) for row in rows]
        except Exception:
            logger.exception("Error getting users from BigQuery")
            raise

    def update_user(self, nik: str, update_data: UserUpdateRequest) -> bool:
        """Update supplied user fields in BigQuery."""
        try:
            fields = ("nama", "role_code", "description", "unit_kerja")
            update_values = {
                field: getattr(update_data, field)
                for field in fields
                if getattr(update_data, field) is not None
            }
            if not update_values:
                return False

            assignments = ", ".join(
                f"{field} = @{field}" for field in update_values
            )
            query = f"""
            UPDATE {self._get_user_table_id()}
            SET {assignments}
            WHERE nik = @nik
            """
            query_parameters = [
                bigquery.ScalarQueryParameter(field, "STRING", value)
                for field, value in update_values.items()
            ]
            query_parameters.append(
                bigquery.ScalarQueryParameter("nik", "STRING", nik)
            )
            client = self.get_client("name")
            query_job = client.query(
                query,
                job_config=bigquery.QueryJobConfig(
                    query_parameters=query_parameters
                )
            )
            query_job.result()
            return (query_job.num_dml_affected_rows or 0) > 0
        except Exception:
            logger.exception("Error updating user in BigQuery")
            raise

    def create_user(self, user: UserMngt) -> bool:
        """Create a user row in BigQuery."""
        try:
            client = self.get_client("name")
            query = f"""
            INSERT INTO {self._get_user_table_id()}
                (nik, nama, role_code, description, unit_kerja)
            VALUES
                (@nik, @nama, @role_code, @description, @unit_kerja)
            """
            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("nik", "STRING", user.nik),
                    bigquery.ScalarQueryParameter("nama", "STRING", user.nama),
                    bigquery.ScalarQueryParameter(
                        "role_code", "STRING", user.role_code
                    ),
                    bigquery.ScalarQueryParameter(
                        "description", "STRING", user.description
                    ),
                    bigquery.ScalarQueryParameter(
                        "unit_kerja", "STRING", user.unit_kerja
                    ),
                ]
            )
            query_job = client.query(query, job_config=job_config)
            query_job.result()
            return (query_job.num_dml_affected_rows or 0) > 0
        except Exception:
            logger.exception("Error creating user in BigQuery")
            raise

    def delete_user(self, nik: str) -> bool:
        """Delete a user row by NIK from BigQuery."""
        try:
            client = self.get_client("name")
            query = f"""
            DELETE FROM {self._get_user_table_id()}
            WHERE nik = @nik
            """
            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("nik", "STRING", nik)
                ]
            )
            query_job = client.query(query, job_config=job_config)
            query_job.result()
            return (query_job.num_dml_affected_rows or 0) > 0
        except Exception:
            logger.exception("Error deleting user from BigQuery")
            raise

    def insert_chat_prompt_result(
        self,
        cif: str,
        chatbot_response: Any,
        project_type: str = "name"
    ) -> bool:
        """Persist chat prompt and response into BigQuery for auditing and analytics."""
        try:
            if not self.clients:
                logger.warning("BigQuery clients are not initialized; skipping chat prompt insert")
                return False

            table_id = f"{TABLE_ENV}-datamart_audit.dm_tbl_sidik_gendis_result"

            client = self.get_client(project_type)

            session_id = None
            last_modified = None
            if isinstance(chatbot_response, dict):
                session_id = chatbot_response.get("session_id") or chatbot_response.get("sessionId")
                last_modified = chatbot_response.get("last_modified") or chatbot_response.get("lastModified")

            # check if chatbot only ' '
            if chatbot_response is None:
                chatbot_response_text = ""
            elif isinstance(chatbot_response, str):
                chatbot_response_text = chatbot_response
            else:
                chatbot_response_text = json.dumps(chatbot_response, ensure_ascii=False, default=str)

            query = f"""
            INSERT INTO `{table_id}`
            (cif, session_id, last_modified, chatbot_response)
            VALUES
            (@cif, @session_id, @last_modified, @chatbot_response)
            """

            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("cif", "STRING", cif),
                    bigquery.ScalarQueryParameter("session_id", "STRING", session_id),
                    bigquery.ScalarQueryParameter("last_modified", "STRING", last_modified),
                    bigquery.ScalarQueryParameter(
                        "chatbot_response",
                        "STRING",
                        chatbot_response_text,
                    ),
                ]
            )

            logger.info(f"Executing insert chat prompt for CIF: {cif}")
            query_job = client.query(query, job_config=job_config)
            query_job.result()

            affected_rows = query_job.num_dml_affected_rows or 0
            logger.info(f"Rows affected by insert_chat_prompt_result: {affected_rows}")

            if affected_rows > 0:
                logger.info(f"Inserted chat prompt result for CIF {cif} into {table_id}")
                return True

            logger.warning("No rows inserted into chat prompt result table.")
            return False

        except Exception as exc:
            logger.error(f"Failed to insert chat prompt result into BigQuery: {exc}")
            return False

    def get_chat_prompt_result(
        self,
        cif: str,
        project_type: str = "name",
        session_id: Optional[str] = None
    ) -> pd.DataFrame:
        """Fetch chat prompt and response from BigQuery for auditing and analytics."""
        try:
            if not self.clients:
                logger.warning("BigQuery clients are not initialized; skipping chat prompt fetch")
                return pd.DataFrame()

            table_id = f"{TABLE_ENV}-datamart_audit.dm_tbl_sidik_gendis_result"

            client = self.get_client(project_type)

            query = f"""
            SELECT *
            FROM `{table_id}`
            WHERE cif = @cif OR session_id = @session_id
            order by last_modified desc
            limit 1
            """

            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("cif", "STRING", cif),
                    bigquery.ScalarQueryParameter("session_id", "STRING", session_id),
                ]
            )

            logger.info(f"Executing fetch chat prompt for CIF: {cif}")
            df = client.query(query, job_config=job_config).to_dataframe()
            logger.info(f"Query executed successfully, got {len(df)} rows")

            return df

        except Exception as exc:
            logger.error(f"Failed to fetch chat prompt result from BigQuery: {exc}")
            return pd.DataFrame()

    def fetch_suspicious_customers(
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
        cif: Optional[str] = None,
        tingkat_risiko: Optional[str] = None,
        jumlah_symptoms: Optional[str] = None,
        alert_source: Optional[str] = None,
        status: Optional[str] = None,
        case_id: Optional[str] = None,
        keterangan: Optional[str] = None,
        update_time: Optional[datetime] = None,
        updated_by: Optional[str] = None
    ) -> pd.DataFrame:
        """Fetch suspicious customers from BigQuery for customer detail"""
        
        # Build WHERE conditions
        where_clause = _build_where_clause_suspicious_cust(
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
            alert_source=alert_source,
            cif=cif,
            status=status,
            case_id=case_id,
            keterangan=keterangan,
            update_time=update_time,
            updated_by=updated_by

        )
        query = f"""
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
        -- case
--             when '{alert_source}' = 'None' then s.alert_source
--             when '{alert_source}' = '' then s.alert_source
--             when '{alert_source}' = 'Rule-Based' then 'Rule-Based'
--             when '{alert_source}' = 'Machine Learning' then 'Machine Learning'
--             when (symptoms like '%Machine Learning' or symptoms like 'Machine Learning,%'or symptoms like '%Machine Learning%') then 'Machine Learning'
--         end as alert_source,
        --'{alert_source}' as alert_source,
        s.alert_source,
        --c.hp,
        --c.ktp,
        CASE -- biar gk nampilin nik pendek yg ke hashing bq berjumlah 44 karakter
        WHEN LENGTH(s.nik_karyawan) < 16 THEN
            MAX(IF(LENGTH(s.nik_karyawan) < 16, s.nik_karyawan, NULL)) OVER(PARTITION BY s.cif)
        ELSE s.nik_karyawan 
        END AS nik_karyawan,
        ca.updated_by,
        ca.update_time,
        ca.new_status as status,
        ca.new_keterangan as keterangan
        from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_suspicious_cust as s
        left join 
        (select updated_by, update_time, left(case_id, 10) as cif, new_status, new_keterangan from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_log_case_id order by update_time desc) as ca
        on s.cif = ca.cif
        where {where_clause} 
        ORDER BY s.detection_date DESC, ca.update_time DESC
        LIMIT 1
        """
        
        try:
            client = self.get_client('name')
            logger.info(f"Executing query: {query}")
            df = client.query(query).to_dataframe()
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
            logger.error(f"Error fetching suspicious customers: {e}")
            logger.error(f"Query was: {query}")
            return pd.DataFrame()
    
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
        """Fetch suspicious customers from BigQuery in Dashboard"""
        
        # Build WHERE conditions
        where_clause = _build_where_clause_suspicious_cust_less(
            start_date=start_date,
            end_date=end_date,
            symptoms=symptoms,
            branch_code=branch_code,
            area=area,
            region=region,
            branch=branch,
            sub_branch=sub_branch,
            outlet=outlet,
            kode_outlet=kode_outlet,
            tingkat_risiko=tingkat_risiko,
            jumlah_symptoms=jumlah_symptoms,
            cif=cif,
            alert_source=alert_source
        )
        query = f"""
        SELECT DISTINCT
            s.cif,
            s.symptoms,
            s.detection_date,
            s.tingkat_risiko,
            s.branch_nm,
            s.area_nm,
            s.region_nm,
            s.nama_outlet,
            s.branch_code,
            -- case
--                 when '{alert_source}' = 'None' then s.alert_source
--                 when '{alert_source}' = '' then s.alert_source
--                 when '{alert_source}' = 'Rule-Based' then 'Rule-Based'
--                 when '{alert_source}' = 'Machine Learning' then 'Machine Learning'
--                 when (symptoms like '%Machine Learning' or symptoms like 'Machine Learning,%'or symptoms like '%Machine Learning%') then 'Machine Learning'
--             end as alert_source,
            --'{alert_source}' as alert_source
            s.alert_source,
            ca.updated_by,
            ca.update_time,
            ca.new_status as status,
            ca.new_keterangan as keterangan
        FROM {TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_suspicious_cust s
        left join (select updated_by, update_time, left(case_id, 10) as cif, new_status, new_keterangan, new_assignee from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_log_case_id order by update_time desc) as ca
        on s.cif = ca.cif and s.region_nm = UPPER(ca.new_assignee)
        where {where_clause}
        ORDER BY s.detection_date DESC
        LIMIT {limit}
        OFFSET {offset}
        """
        
        try:
            client = self.get_client('name')
            logger.info(f"Executing query: {query}")
            df = client.query(query).to_dataframe()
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
            logger.error(f"Error fetching suspicious customers: {e}")
            logger.error(f"Query was: {query}")
            return pd.DataFrame()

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
        where_clause = _build_where_clause_suspicious_cust_less(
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
        FROM {TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_suspicious_cust s
        left join (select updated_by, update_time, left(case_id, 10) as cif, new_status, new_keterangan, new_assignee from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_log_case_id order by update_time desc) as ca
        on s.cif = ca.cif and s.region_nm = UPPER(ca.new_assignee)
        where {where_clause}
        ) as s   
     """
        
        try:
            client = self.get_client('name')
            logger.info(f"Executing count query: {query}")
            result = client.query(query).to_dataframe()
            total_count = int(result['total_count'].iloc[0])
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
        where_clause = _build_where_clause_suspicious_cust(
            start_date=start_date,
            end_date=end_date,
            symptoms=symptoms,
            branch_code=branch_code,
            area=area,
            region=region,
            branch=branch,
            sub_branch=sub_branch,
            outlet=outlet,
            nomor_rekening_tab_emas=nomor_rekening_tab_emas,
            cif=cif,
            tingkat_risiko=tingkat_risiko,
            jumlah_symptoms=jumlah_symptoms,
            alert_source=alert_source,
            status=status,
            case_id=case_id,
            keterangan=keterangan,
            update_time=update_time,
            updated_by=updated_by
        )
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
        from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_suspicious_cust as s
        left join 
        (select updated_by, update_time, left(case_id, 10) as cif, new_status, new_keterangan from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_log_case_id order by update_time desc) as ca
        --{TABLE_ENV}-datamart_audit.dm_tbl_sidik_log_case_id as ca
        on s.cif = ca.cif
        where {where_clause}
        ) as s   
     """
        
        try:
            client = self.get_client('name')
            logger.info(f"Executing count query: {query}")
            result = client.query(query).to_dataframe()
            total_count = int(result['total_count'].iloc[0])
            logger.info(f"Total count: {total_count}")
            return total_count
            
        except Exception as e:
            logger.error(f"Error getting suspicious customers count: {e}")
            return 0
    
    def fetch_credit_data(
        self, 
        cifs: List[str],
        limit: Optional[int] = 1000,
        offset: Optional[int] = 0
    ) -> pd.DataFrame:
        """Fetch credit data for given CIFs from both sources"""
        
        if not cifs:
            return pd.DataFrame()
        
        cif_list = "', '".join([str(cif) for cif in cifs])
        
        
        
        # Historical credit data from name
        historical_query = f"""
        SELECT DISTINCT
            a.cif,
            a.up AS nilai_up,
            a.tgl_transaksi,
            a.no_kontrak, 
            a.sub_branch_cd as kode_outlet,
            a.sub_branch_nm as nama_outlet,
            a.branch_nm,
            a.area_nm,
            a.region_nm,
            'historical' as source_type,
            case
                when a.status_rek = '4' then 'Aktif'
                when a.status_rek = '0' then 'Tidak Aktif'
                when a.status_rek = '1' then 'Dalam Proses'
                when a.status_rek = '2' then 'Dalam Proses'
                when a.status_rek = '3' then 'Dibatalkan'
                when a.status_rek = '7' then 'Konfirmasi'
                when a.status_rek = '8' then 'Hapus Buku'
                else ''
            end as status_rek,
            --status_rek,
            a.tgl_lunas,
            b.symptoms
        FROM
            {TABLE_ENV}-datamart_audit.dm_tbl_sidik_kredit a
            left join {TABLE_ENV}-datamart_audit.dm_tbl_sidik_transaksi_kredit_suspicious_cust b
            on a.no_kontrak = b.norek
        WHERE
            a.cif IN ('{cif_list}')
            AND a.cif IS NOT NULL
            AND a.no_kontrak IS NOT NULL
            AND a.tgl_transaksi IS NOT NULL
            AND a.up IS NOT NULL
            AND a.up != 0
            -- filter yg aktif seluruh tampil, yg non aktif 3 bln terakhir aja
            AND (
            a.status_rek = '4' 
            OR (a.status_rek != '4' AND a.tgl_transaksi >= DATE_SUB(CURRENT_DATE('Asia/Jakarta'), INTERVAL 4 MONTH))
            )
        limit {limit if limit is not None else 10000}
        offset {offset if offset is not None else 0}
        """
        
        try:
            # Fetch from both sources
            name_client = self.get_client('name')
            
            df_historical = name_client.query(historical_query).to_dataframe()
            
            # Handle BigQuery data type conversion issues for credit data
            credit_numeric_fields = ['nilai_up']
            for field in credit_numeric_fields:
                if field in df_historical.columns:
                    df_historical[field] = pd.to_numeric(df_historical[field], errors='coerce')

            df_historical = clean_dataframe_for_json(df_historical)
            
            logger.info(f"Fetched {len(df_historical)} credit records")
            return df_historical
            
        except Exception as e:
            logger.error(f"Error fetching credit data: {e}")
            return pd.DataFrame()
    
    def fetch_te_data(
        self, 
        cifs: List[str], 
        limit: Optional[int] = None,
        offset: Optional[int] = None
    ) -> pd.DataFrame:
        """Fetch TE transaction data for given CIFs from both sources"""
        
        if not cifs:
            return pd.DataFrame()
        
        cif_list = "', '".join([str(cif) for cif in cifs])
        
        
        
        # Historical TE data from name
        historical_query = f"""
        SELECT DISTINCT
            a.cif,
            --as_of_dt as create_date,
            a.create_date,
            a.norek as no_rekening,
            a.norek_penerima as no_rekening_penerima,
            a.cif_penerima,
            a.jenis_transaksi,
            a.nominal_trx,
            a.berat as berat_emas,
            a.branch_code as kode_outlet,
            'historical' as source_type,
            a.tgl_transaksi,
            a.sub_branch_nm as nama_outlet,
            b.symptoms

        FROM
            --{TABLE_ENV}-datamart_audit.dm_det_tbl_trx_te
            {TABLE_ENV}-datamart_audit.dm_tbl_sidik_transaksi_tabungan_emas a
            left join {TABLE_ENV}-datamart_audit.dm_tbl_sidik_transaksi_tabungan_suspicious_cust b
            on a.id = cast(b.id as string)
        WHERE
            (a.cif IN ('{cif_list}') or a.cif_penerima IN ('{cif_list}'))
            AND a.cif IS NOT NULL
            AND a.id IS NOT NULL
            AND a.jenis_transaksi IS NOT NULL
            AND a.tgl_transaksi >= TIMESTAMP(DATE_SUB(CURRENT_DATE('Asia/Jakarta'), INTERVAL 4 MONTH), 'Asia/Jakarta')
        limit {limit if limit is not None else 10000}
        offset {offset if offset is not None else 0}
            """
        
        try:
            # Fetch from both sources
            name_client = self.get_client('name')
            
            df_historical = name_client.query(historical_query).to_dataframe()
            

            # Handle BigQuery data type conversion issues for TE data
            te_numeric_fields = ['nominal_trx', 'berat_emas']
            for field in te_numeric_fields:
                if field in df_historical.columns:
                    df_historical[field] = pd.to_numeric(df_historical[field], errors='coerce')

            df_historical = clean_dataframe_for_json(df_historical)
            
            logger.info(f"Fetched {len(df_historical)} TE records")
            return df_historical
            
        except Exception as e:
            logger.error(f"Error fetching TE data: {e}")
            return pd.DataFrame()
    def fetch_non_tunai_data(
        self, 
        cifs: List[str], 
        limit: Optional[int] = None,
        offset: Optional[int] = None
    ) -> pd.DataFrame:
        """Fetch Non Tunai transaction data for given CIFs from both sources"""
        
        if not cifs:
            return pd.DataFrame()
        
        cif_list = "', '".join([str(cif) for cif in cifs])
        
        
        
        # Non Tunai data from name
        non_tunai_query = f"""
        WITH 
        non_tunai AS(
        SELECT DISTINCT
                    a.cif,
                    a.up,
                    a.create_date,
                    a.no_kontrak,
                    a.no_rek_bank,
                    a.sub_branch_nm,
                    a.kode_outlet,
                    a.nik_pendek,
                    case
                        when a.nik_pendek is not null then a.nik_pendek
                        else '-'
                    end as no_rek_bank_karyawan,
                    b.symptoms
                FROM
                    {TABLE_ENV}-datamart_audit.dm_tbl_sidik_transaksi_nontunai a
                    left join {TABLE_ENV}-datamart_audit.dm_tbl_sidik_transaksi_kredit_suspicious_cust b
                    on a.no_rek_bank = b.norek
                WHERE
                    a.create_date >= timestamp(date_sub(current_date('Asia/Jakarta'), interval 4 month)) and a.no_rek_bank is not null and a.no_rek_bank != ''

        ), 
        norek_list AS (
        SELECT DISTINCT
            a.no_rek_bank
        FROM {TABLE_ENV}-datamart_audit.dm_tbl_sidik_transaksi_nontunai a
        JOIN non_tunai b
        ON a.cif = b.cif
        WHERE a.cif IN ('{cif_list}')
        ),
        norek_karyawan_list as (
            select distinct
            no_rek_bank,
            nik_pendek
            FROM {TABLE_ENV}-datamart_audit.dm_tbl_sidik_transaksi_nontunai
            where nik_pendek is not null
        )
        SELECT 
        b.* except (no_rek_bank_karyawan),
        c.nik_pendek as no_rek_bank_karyawan
        FROM non_tunai b
        JOIN norek_list a
        ON a.no_rek_bank = b.no_rek_bank
        left join norek_karyawan_list c
        on a.no_rek_bank = c.no_rek_bank
        WHERE b.cif != ''
        ORDER BY a.no_rek_bank DESC
        limit {limit if limit is not None else 10000}
        offset {offset if offset is not None else 0};
        """
        
        try:
            # Fetch from both sources
            name_client = self.get_client('name')
            
            df_non_tunai = name_client.query(non_tunai_query).to_dataframe()
            
            

            # Handle BigQuery data type conversion issues for non tunai
            non_tunai_numeric_fields = ['up']
            for field in non_tunai_numeric_fields:
                if field in df_non_tunai.columns:
                    df_non_tunai[field] = pd.to_numeric(df_non_tunai[field], errors='coerce')

            df_non_tunai = clean_dataframe_for_json(df_non_tunai)
            
            logger.info(f"Fetched {len(df_non_tunai)} non tunai records")
            return df_non_tunai
            
        except Exception as e:
            logger.error(f"Error fetching non tunai data: {e}")
            return pd.DataFrame()
    def execute_query(self, query: str, project_type: str = 'name') -> pd.DataFrame:
        """Execute a custom SQL query and return results as DataFrame"""
        try:
            logger.info(f"Executing query on {project_type}: {query[:100]}...")
            client = self.get_client(project_type)

            # Execute the query
            query_job = client.query(query)
            df = query_job.to_dataframe()

            # Clean the dataframe for JSON serialization
            df = clean_dataframe_for_json(df)

            logger.info(f"Query executed successfully, returned {len(df)} rows")
            return df

        except Exception as e:
            logger.error(f"Error executing query: {e}")
            raise

    def test_table_access(self) -> Dict[str, Any]:
        """Test if the table exists and has data"""
        try:
            client = self.get_client('name')
            
            # Test 1: Check if table exists
            table_id = f"{TABLE_ENV}-datamart_audit.dm_tbl_sidik_sum_suspicious_cust"
            table = client.get_table(table_id)
            logger.info(f"Table exists: {table_id}")
            logger.info(f"Table schema: {len(table.schema)} columns")
            
            # Test 2: Simple count query
            count_query = f"SELECT COUNT(*) as total FROM `{table_id}`"
            result = client.query(count_query).to_dataframe()
            total_rows = result.iloc[0]['total']
            logger.info(f"Total rows in table: {total_rows}")
            
            # Test 3: Get sample data
            sample_query = f"SELECT * FROM `{table_id}` LIMIT 5"
            sample_df = client.query(sample_query).to_dataframe()
            sample_df = clean_dataframe_for_json(sample_df)
            logger.info(f"Sample data shape: {sample_df.shape}")
            logger.info(f"Sample columns: {list(sample_df.columns)}")
            
            return {
                "table_exists": True,
                "total_rows": int(total_rows),
                "sample_columns": list(sample_df.columns),
                "sample_data": sample_df.to_dict('records') if not sample_df.empty else []
            }
            
        except Exception as e:
            logger.error(f"Error testing table access: {e}")
            return {
                "table_exists": False,
                "error": str(e)
            }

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
        where_clause = self._build_customer_analytics_filters(
            start_date, end_date, area, region, branch, outlet, sub_branch_cd, alert_source
        )
        query = f"""
            SELECT
                a.symptoms,
                COUNT(*) AS count,
                COUNT(DISTINCT a.cif) AS unique_customers,
                AVG(a.value_trx) AS avg_value_trx,
                SUM(a.value_trx) AS total_value_trx,
                AVG(a.value_nominal) AS avg_value_nominal,
                SUM(a.value_nominal) AS total_value_nominal,
                AVG(a.value_gram) AS avg_value_gram,
                SUM(a.value_gram) AS total_value_gram,
                a.tingkat_risiko
            FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_det_suspicious_cust` a
            LEFT JOIN `{TABLE_ENV}-datalake.vt_lookup_branch` b
                ON a.branch_code = b.sub_branch_cd
            {where_clause}
            GROUP BY a.symptoms, a.tingkat_risiko
            ORDER BY count DESC
        """
        try:
            client = self.get_client("name")
            client = self.get_client("name")
            df = client.query(query).to_dataframe()
            logger.info("Fetched symptom distribution, got %s rows", len(df))
            return df
        except Exception as exc:
            logger.error("Error fetching symptom distribution from BigQuery: %s", exc)
            raise

    def _build_customer_analytics_filters(
        self,
        start_date: Optional[datetime],
        end_date: Optional[datetime],
        area: Optional[str],
        region: Optional[str],
        branch: Optional[str],
        outlet: Optional[str],
        sub_branch_cd: Optional[str],
        alert_source: Optional[str],
    ) -> str:
        conditions = []
        filters = [
            ("b.area_nm", area),
            ("b.region_nm", region),
            ("b.branch_nm", branch),
            ("b.sub_branch_nm", outlet),
            ("b.sub_branch_cd", sub_branch_cd),
            ("a.alert_source", alert_source),
        ]

        if start_date:
            start_timestamp = json.dumps(start_date.isoformat())
            conditions.append(
                f"CAST(a.detection_date AS TIMESTAMP) >= TIMESTAMP({start_timestamp})"
            )
        if end_date:
            end_timestamp = json.dumps(end_date.isoformat())
            conditions.append(
                f"CAST(a.detection_date AS TIMESTAMP) <= TIMESTAMP({end_timestamp})"
            )
        for column, value in filters:
            if value:
                conditions.append(f"{column} = {json.dumps(value)}")

        where_clause = f"WHERE {and_joiner.join(conditions)}" if conditions else ""
        return where_clause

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
        where_clause = self._build_customer_analytics_filters(
            start_date, end_date, area, region, branch, outlet, sub_branch_cd, alert_source
        )
        client = self.get_client("name")
        results = []

        for field, alias in (
            ("b.region_nm", "region"),
            ("b.area_nm", "area"),
            ("b.branch_nm", "branch"),
        ):
            query = f"""
                SELECT
                    {field} AS {alias},
                    COUNT(*) AS count,
                    COUNT(DISTINCT a.cif) AS unique_customers,
                    AVG(a.value_trx) AS avg_value_trx,
                    SUM(a.value_trx) AS total_value_trx,
                    AVG(a.value_nominal) AS avg_value_nominal,
                    SUM(a.value_nominal) AS total_value_nominal,
                    AVG(a.value_gram) AS avg_value_gram,
                    SUM(a.value_gram) AS total_value_gram
                FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_det_suspicious_cust` a
                LEFT JOIN `prod-datalake.vt_lookup_branch` b
                    ON a.branch_code = b.sub_branch_cd
                {where_clause} AND {field} IS NOT NULL AND {field} != '' 
                GROUP BY {field}
                ORDER BY count DESC
            """
            results.append(client.query(query).to_dataframe())

        return results[0], results[1], results[2]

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
        alert_source: Optional[str] = None,
    ) -> pd.DataFrame:
        """Get trend analysis for suspicious customers."""
        date_formats = {
            "day": ("FORMAT_DATE('%Y-%m-%d', DATE(a.detection_date))", "day"),
            "week": ("FORMAT_DATE('%Y-%U', DATE(a.detection_date))", "week"),
            "month": ("FORMAT_DATE('%Y-%m', DATE(a.detection_date))", "month"),
        }
        date_format, date_alias = date_formats.get(group_by, date_formats["day"])
        where_clause = self._build_customer_analytics_filters(
            start_date, end_date, area, region, branch, outlet, sub_branch_cd, alert_source
        )
        query = f"""
            SELECT
                {date_format} AS {date_alias},
                COUNT(*) AS count,
                COUNT(DISTINCT a.cif) AS unique_customers,
                AVG(a.value_trx) AS avg_value_trx,
                SUM(a.value_trx) AS total_value_trx,
                AVG(a.value_nominal) AS avg_value_nominal,
                SUM(a.value_nominal) AS total_value_nominal,
                AVG(a.value_gram) AS avg_value_gram,
                SUM(a.value_gram) AS total_value_gram,
                COUNT(DISTINCT a.symptoms) AS unique_symptoms
            FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_det_suspicious_cust` a
            LEFT JOIN `prod-datalake.vt_lookup_branch` b
                ON a.branch_code = b.sub_branch_cd
            {where_clause}
            GROUP BY {date_format}
            ORDER BY {date_alias}
        """
        return self.get_client("name").query(query).to_dataframe()

    def get_risk_assessment(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        area: Optional[str] = None,
        region: Optional[str] = None,
        branch: Optional[str] = None,
        outlet: Optional[str] = None,
        sub_branch_cd: Optional[str] = None,
        alert_source: Optional[str] = None,
    ) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Get risk assessment analytics."""
        where_clause = self._build_customer_analytics_filters(
            start_date, end_date, area, region, branch, outlet, sub_branch_cd, alert_source
        )
        from_clause = f"""
            FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_det_suspicious_cust` a
            LEFT JOIN `prod-datalake.vt_lookup_branch` b
                ON a.branch_code = b.sub_branch_cd
        """
        risk_query = f"""
            SELECT
                a.tingkat_risiko,
                COUNT(*) AS count,
                COUNT(DISTINCT a.cif) AS unique_customers,
                AVG(a.skor_risiko) AS avg_skor_risiko,
                SUM(a.skor_risiko) AS total_skor_risiko,
                MIN(a.skor_risiko) AS min_skor_risiko,
                MAX(a.skor_risiko) AS max_skor_risiko
            {from_clause}
            {where_clause}
            GROUP BY a.tingkat_risiko
            ORDER BY a.tingkat_risiko
        """
        symptom_risk_query = f"""
            SELECT
                a.symptoms,
                COUNT(*) AS count,
                AVG(a.skor_risiko) AS avg_skor_risiko,
                SUM(a.skor_risiko) AS total_skor_risiko,
                MAX(a.skor_risiko) AS max_skor_risiko
            {from_clause}
            {where_clause}
            GROUP BY a.symptoms
            ORDER BY avg_skor_risiko DESC
            LIMIT 10
        """
        client = self.get_client("name")
        risk_df = client.query(risk_query).to_dataframe()
        symptom_risk_df = client.query(symptom_risk_query).to_dataframe()
        return risk_df, symptom_risk_df

    def get_statistics(self, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None) -> Dict[str, Any]:
        """Get overall statistics for suspicious customers"""

        # Build WHERE clause based on date filters
        where_conditions = []
        if start_date:
            start_timestamp = start_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"a.detection_date >= TIMESTAMP('{start_timestamp}')")
        if end_date:
            # Use the exact end time without adding extra day for more precise filtering
            end_timestamp = end_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"a.detection_date <= TIMESTAMP('{end_timestamp}')")

        where_clause = where + and_joiner.join(where_conditions) if where_conditions else "WHERE a.detection_date >= TIMESTAMP_SUB(TIMESTAMP(DATETIME(CURRENT_TIMESTAMP(), 'Asia/Jakarta')), INTERVAL 30 DAY)"



        query = f"""
        SELECT
            COUNT(*) as total_customers,
            COUNT(DISTINCT a.symptoms) as unique_symptoms,
            COUNT(DISTINCT a.branch_code) as unique_branches,
            COUNT(DISTINCT b.area_nm) as unique_areas,
            COUNT(DISTINCT b.region_nm) as unique_regions,
            AVG(a.value_trx) as avg_value_trx,
            SUM(a.value_trx) as total_value_trx,
            AVG(a.value_nominal) as avg_value_nominal,
            SUM(a.value_nominal) as total_value_nominal,
            AVG(a.value_gram) as avg_value_gram,
            SUM(a.value_gram) as total_value_gram,
            AVG(a.skor_risiko) as avg_skor_risiko,
            SUM(a.skor_risiko) as total_skor_risiko,
            MIN(a.detection_date) as earliest_detection,
            MAX(a.detection_date) as latest_detection
        FROM {TABLE_ENV}-datamart_audit.dm_tbl_sidik_det_suspicious_cust a
        LEFT JOIN prod-datalake.vt_lookup_branch b
        ON a.branch_code=b.sub_branch_cd
        LEFT JOIN {TABLE_ENV}-datamart_audit.dm_tbl_sidik_sum_suspicious_cust c
        ON a.cif = c.cif
        {where_clause}
        """
        
        try:
            client = self.get_client('name')
            result = client.query(query).to_dataframe()
            
            if not result.empty:
                stats = result.iloc[0].to_dict()
                
                # Clean numeric values to avoid JSON serialization issues
                earliest_detection, latest_detection= _if_else_stat(stats)

                
                return {
                    'total_customers': safe_int(stats['total_customers']),
                    'unique_symptoms': safe_int(stats['unique_symptoms']),
                    'unique_branches': safe_int(stats['unique_branches']),
                    'unique_areas': safe_int(stats['unique_areas']),
                    'unique_regions': safe_int(stats['unique_regions']),
                    'avg_value_trx': safe_float(stats['avg_value_trx']),
                    'total_value_trx': safe_float(stats['total_value_trx']),
                    'avg_value_nominal': safe_float(stats['avg_value_nominal']),
                    'total_value_nominal': safe_float(stats['total_value_nominal']),
                    'avg_value_gram': safe_float(stats['avg_value_gram']),
                    'total_value_gram': safe_float(stats['total_value_gram']),
                    'earliest_detection': earliest_detection,
                    'latest_detection': latest_detection
                }
            
        except Exception as e:
            logger.error(f"Error fetching statistics: {e}")
            return {}

    def get_distinct_counts(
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
        jumlah_symptoms: Optional[int] = None,
        alert_source: Optional[str] = None,
        cif: Optional[str] = None,
        status: Optional[str] = None,
        case_id: Optional[str] = None,
        keterangan: Optional[str] = None,
        update_time: Optional[datetime] = None,
        updated_by: Optional[str] = None
        ) -> Dict[str, Any]:
        """Get distinct counts for CIF, rekening, and kontrak"""
        # Build WHERE clause
        where_clause = _build_where_clause_suspicious_cust(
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
            alert_source=alert_source,
            cif=cif,
            status=status,
            case_id=case_id,
            keterangan=keterangan,
            update_time=update_time,
            updated_by=updated_by
        )

        query = f"""
        SELECT
            COUNT(DISTINCT a.cif) as distinct_cif_count,
            COUNT(DISTINCT f.norek) as distinct_rekening_count, 
            COUNT(DISTINCT e.no_kontrak) as distinct_kontrak_count
        FROM (select distinct cif, branch_code, detection_date from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_suspicious_cust) a
        LEFT JOIN prod-datalake.vt_lookup_branch b
            ON a.branch_code=b.sub_branch_cd
        LEFT JOIN (select distinct cif, detection_date from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_suspicious_cust) s
          ON a.cif=s.cif and a.detection_date=s.detection_date
        LEFT JOIN (select distinct cif, no_kontrak from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_kredit) e
        ON a.cif=e.cif
        LEFT JOIN (select distinct cif, norek from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_transaksi_tabungan_emas) f
        ON a.cif = f.cif



        WHERE {where_clause}
        """# alternative tabel join dm_tbl_sidik_kredit & dm_det_tbl_sidik_te_poc

        try:
            client = self.get_client('name')
            df = client.query(query).to_dataframe()
            if not df.empty:
                stats = df.iloc[0].to_dict()
                return {
                    'total_customers': int(stats['distinct_cif_count'])
                    ,'distinct_rekening_count': int(stats['distinct_rekening_count']),
                    'distinct_kontrak_count': int(stats['distinct_kontrak_count'])
                }

            return {
                'total_customers': 0,
                'distinct_rekening_count': 0,
                'distinct_kontrak_count': 0
            }

        except Exception as e:
            logger.error(f"Error fetching distinct counts: {e}")
            return {
                'total_customers': 0,
                'distinct_rekening_count': 0,
                'distinct_kontrak_count': 0
            }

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
        FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_caseid_cust` a
        LEFT JOIN (
            SELECT case_id, 
                log_id, 
                update_time,
                ROW_NUMBER() OVER (PARTITION BY case_id ORDER BY update_time DESC) as rn
            FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_log_case_id`
        ) b ON a.case_id = b.case_id AND b.rn = 1
        WHERE {where_clause}
        ORDER BY b.update_time DESC, a.detection_date DESC, a.tingkat_risiko DESC
        
        """


        try:
            client = self.get_client('name')
            logger.info(f"Executing query: {query}")
            df = client.query(query).to_dataframe()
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
            where_conditions.append(f"a.detection_date >= TIMESTAMP('{start_date}')")

        if end_date:
            end_date = end_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"a.detection_date  <= TIMESTAMP('{end_date}')")
        
        if symptoms:
            where_conditions.append(f"a.symptoms LIKE '%{symptoms}%'")
        
        if kode_outlet:
            where_conditions.append(f"a.kode_outlet = '{kode_outlet}'")
        
        if area:
            where_conditions.append(f"a.area_nm = '{area}'")
        
        if region:
            where_conditions.append(f"a.region_nm = '{region}'")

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
        SELECT a.*,
            b.log_id, 
            b.update_time as update_time_log
        FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_caseid_cust` a
        LEFT JOIN (
            SELECT case_id, 
                log_id, 
                update_time,
                ROW_NUMBER() OVER (PARTITION BY case_id ORDER BY update_time DESC) as rn
            FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_log_case_id`
        ) b ON a.case_id = b.case_id AND b.rn = 1
        WHERE {where_clause}
        ORDER BY b.update_time DESC, a.detection_date, a.tingkat_risiko DESC
        LIMIT {limit}
        OFFSET {offset}
        """
        
        try:
            client = self.get_client('name')
            logger.info(f"Executing query: {query}")
            df = client.query(query).to_dataframe()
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
            where_conditions.append(f"detection_date >= TIMESTAMP('{start_date}')")

        if end_date:
            end_date = end_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"detection_date  <= TIMESTAMP('{end_date}')")
        
        if symptoms:
            where_conditions.append(f"symptoms LIKE '%{symptoms}%'")
        
        if kode_outlet:
            where_conditions.append(f"kode_outlet = '{kode_outlet}'")
        
        if area:
            where_conditions.append(f"area_nm = '{area}'")
        
        if region:
            where_conditions.append(f"region_nm = '{region}'")

        if branch:
            where_conditions.append(f"branch_nm = '{branch}'")

        if sub_branch:
            where_conditions.append(f"sub_branch_nm = '{sub_branch}'")

        if outlet:
            where_conditions.append(f"sub_branch_cd = '{outlet}'")

        if tingkat_risiko:
            where_conditions.append(f"tingkat_risiko = '{tingkat_risiko}'")

        if jumlah_symptoms:
            where_conditions.append(f"jumlah_symptoms = {jumlah_symptoms}")

        if status is not None:
            if status.lower() == 'null':
                where_conditions.append("status IS NULL")
            elif status.lower() == 'none':
                where_conditions.append("status IS NULL")
            else:
                where_conditions.append(f"status = '{status}'")
        
        if case_id:
            where_conditions.append(f"case_id = '{case_id}'")

        if cif:
            where_conditions.append(f"cif LIKE '%{cif}%'")

        if log_id:
            where_conditions.append(f"log_id = '{log_id}'")

        if assignee:
            where_conditions.append(f"assignee = '{assignee}'")

        if update_time:
            update_time_str = update_time.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"update_time >= TIMESTAMP('{update_time_str}')")
        
        where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
        
        query = f"""
        SELECT COUNT(*) as total_count
        FROM (select distinct *  from `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_caseid_cust`
        WHERE {where_clause}
        ) 
        
        """
        
        try:
            client = self.get_client('name')
            logger.info(f"Executing count query: {query}")
            result = client.query(query).to_dataframe()
            total_count = int(result['total_count'].iloc[0])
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
            new_assignee: Optional[str] = None
        ) -> bool:
        """update status berdasarkan case_id"""
        try:
            client = self.get_client('name')
            
            # Use parameterized query to prevent SQL injection
            query = F"""
            UPDATE `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_caseid_cust`
            SET status = @new_status, keterangan = @new_keterangan, assignee = @new_assignee, update_time = TIMESTAMP(DATETIME(CURRENT_TIMESTAMP(), 'Asia/Jakarta'))
            WHERE case_id = @case_id
            """
            
            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("new_status", "STRING", new_status),
                    bigquery.ScalarQueryParameter("new_keterangan", "STRING", new_keterangan),
                    bigquery.ScalarQueryParameter("new_assignee", "STRING", new_assignee),
                    bigquery.ScalarQueryParameter("case_id", "STRING", case_id),
                ]
            )
                
            logger.info(f"Executing status update for case_id: {case_id} to status: {new_status}, keterangan:{new_keterangan}")
            query_job = client.query(query, job_config=job_config)
            query_job.result()  # Wait for the DML query to complete
            
            affected_rows = query_job.num_dml_affected_rows or 0
            logger.info(f"Rows affected by update_case_status: {affected_rows}")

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


    def fetch_case_log(
        self,
        case_id: str,
    ) -> list:
        "Fetch case status & keterangan log from biquery"
        try:
            client = self.get_client('name')

            query = f"""
            SELECT *
            FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_log_case_id`
            WHERE case_id = @case_id
            ORDER BY update_time DESC
            """
            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("case_id", "STRING", case_id),
                ]
            )

            logger.info(f"Fetching audit log for case_id: {case_id}")
            df_log = client.query(query, job_config=job_config).to_dataframe()

            df_log = clean_dataframe_for_json(df_log)
            records = df_log.to_dict("records") if not df_log.empty else []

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
            client = self.get_client('name')
            
            query = f"""
            INSERT INTO `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_log_case_id`
            (case_id, old_status, new_status, old_keterangan, new_keterangan, old_assignee, new_assignee, updated_by, updated_by_role, update_time, log_id)
            VALUES
            (@case_id, @old_status, @new_status, @old_keterangan, @new_keterangan, @old_assignee, @new_assignee, @updated_by, @updated_by_role, TIMESTAMP(DATETIME(CURRENT_TIMESTAMP(), 'Asia/Jakarta')), @log_id)
            """
            
            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("case_id", "STRING", case_id),
                    bigquery.ScalarQueryParameter("old_status", "STRING", old_status),
                    bigquery.ScalarQueryParameter("new_status", "STRING", new_status),
                    bigquery.ScalarQueryParameter("old_keterangan", "STRING", old_keterangan),
                    bigquery.ScalarQueryParameter("new_keterangan", "STRING", new_keterangan),
                    bigquery.ScalarQueryParameter("old_assignee", "STRING", old_assignee),
                    bigquery.ScalarQueryParameter("new_assignee", "STRING", new_assignee),
                    bigquery.ScalarQueryParameter("updated_by", "STRING", updated_by),
                    bigquery.ScalarQueryParameter("updated_by_role", "STRING", updated_by_role),
                    bigquery.ScalarQueryParameter("update_time", "TIMESTAMP", update_time),
                    bigquery.ScalarQueryParameter("log_id", "STRING", log_id)
                ]
            )
            
            logger.info(f"Inserting audit log for case_id: {case_id}")
            query_job = client.query(query, job_config=job_config)
            query_job.result()  # Wait for the query to complete
            
            logger.info(f"Success insert status & keterangan log for case_id: {case_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error insert status & keterangan log for case_id {case_id}: {e}")
            return False

    def fetch_ml_explainer_customer(
        self,
        cif: Optional[str] = None,
        # detection_date: Optional[datetime] = None,
    ) :
        """Fetch ml explainer data from BigQuery for customer detail"""
        where_conditions = []
        
        if cif:
            where_conditions.append(f"a.cif = '{cif}'")
        
        
        where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"

        try:
            client = self.get_client('name')
            query = f"""
            SELECT 
                a.cif,
                concat('Skor koneksi anomali sebesar ',connection_proba_norm, ', skor transaksi anomali sebesar ', transaction_proba_norm, ', sehingga skor anomali akhir sebesar ', combined_proba) as deskripsi,
                a.current_date as detection_date
            FROM `{TABLE_ENV}-datamart_audit.dm_dt_sidik_ml_customer` a
            where {where_clause}
            order by a.current_date desc
            """
            logger.info(f"Executing query: {query}")
            df = client.query(query).to_dataframe()
            logger.info(f"Query executed successfully, got {len(df)} rows")
            df = clean_dataframe_for_json(df)
            return df
        except Exception as e:
            logger.error(f"Error fetching ml explainer data: {e}")
            return pd.DataFrame()

    def fetch_ml_community_detection(
        self,
        cif: Optional[str] = None,
    ):
        """Fetch ml community detection data from BigQuery"""
        where_conditions = []
        
        if cif:
            where_conditions.append(f"a.cif = '{cif}'")
            where_conditions.append(f"a.cif_penerima = '{cif}'")
        
        where_clause = or_joiner.join(where_conditions) if where_conditions else "1=1"

        try:
            client = self.get_client('name')
            query = f"""
            SELECT 
                cast(a.community_sender as int64) as community,
                a.as_of_dt
            FROM `{TABLE_ENV}-datamart_audit.dm_dt_sidik_cif_list` a
            where {where_clause}
            order by a.as_of_dt desc
            limit 1
            """
            logger.info(f"Executing query: {query}")
            community_id = client.query(query).to_dataframe()
            logger.info(f"Query executed successfully, got {len(community_id)} rows")
            query2 = f"""
            SELECT 
            t1.cif,
            t1.cif_penerima,
            CASE 
                WHEN EXISTS (
                SELECT 1 
                FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_suspicious_cust` t2 
                WHERE t1.cif = t2.cif
                ) THEN 'Mencurigakan'
                ELSE 'Tidak Mencurigakan'
            END AS is_cif_sus,
            CASE 
                WHEN EXISTS (
                SELECT 1 
                FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_suspicious_cust` t2 
                WHERE t1.cif_penerima = t2.cif
                ) THEN 'Mencurigakan'
                ELSE 'Tidak Mencurigakan'
            END AS is_cif_penerima_sus,
            t1.berat,
            t1.as_of_dt,
            
            FROM `{TABLE_ENV}-datamart_audit.dm_dt_sidik_cif_list` t1
            where cast(cast(t1.community_receiver as int64) as string) = '{community_id.iloc[0]['community']}' and
            t1.as_of_dt = '{community_id.iloc[0]['as_of_dt']}'
            """
            df = client.query(query2).to_dataframe()
            logger.info(f"Query executed successfully, got {len(df)} rows")

            return df
        except Exception as e:
            logger.error(f"Error fetching ml community detection data: {e}")
            return pd.DataFrame()

    def fetch_kanwil(
        self,
        nik: Optional[str] = None
    ) -> Optional[str]:
        """fetch kanwil based on nik"""
        
        # Build WHERE conditions with parameters
        where_conditions = []
        
        if nik:
            where_conditions.append(f"nik_pendek = '{nik}'")
        
        where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
        
        query = f"""
        SELECT
            case
                WHEN div_name = 'Kantor Wilayah I' THEN 'KANWIL MEDAN'
                    WHEN div_name = 'Kantor Wilayah II' THEN 'KANWIL PEKANBARU'
                    WHEN div_name = 'Kantor Wilayah III' THEN 'KANWIL PALEMBANG'
                    WHEN div_name = 'Kantor Wilayah IV' THEN 'KANWIL BALIKPAPAN'
                    WHEN div_name = 'Kantor Wilayah V' THEN 'KANWIL MANADO'
                    WHEN div_name = 'Kantor Wilayah VI' THEN 'KANWIL MAKASSAR'
                    WHEN div_name = 'Kantor Wilayah VII' THEN 'KANWIL DENPASAR'
                    WHEN div_name = 'Kantor Wilayah VIII' THEN 'KANWIL JAKARTA 1'
                    WHEN div_name = 'Kantor Wilayah IX' THEN 'KANWIL JAKARTA 2'
                    WHEN div_name = 'Kantor Wilayah X' THEN 'KANWIL BANDUNG'
                    WHEN div_name = 'Kantor Wilayah XI' THEN 'KANWIL SEMARANG'
                    WHEN div_name = 'Kantor Wilayah XII' THEN 'KANWIL SURABAYA'
                ELSE 'KANTOR PUSAT'
            END as kanwil,
            nama_unit_kerja
        FROM prod-datalake.hcms_emp_cur_data
        WHERE {where_clause}
        LIMIT 1
        """
        
        try:
            client = self.get_client('name')
            logger.info(f"Executing query: {query}")
            df = client.query(query).to_dataframe()
            logger.info(f"Query executed successfully, got {len(df)} rows")

            
            # kanwil = df['kanwil'].iloc[0]
            return df
        
        except Exception as e:
            logger.error(f"Error fetching kanwil: {e}")
            logger.error(f"Query was: {query}")
            return None

    def get_symptoms_list_employees(self) -> pd.DataFrame:
        """Get distinct symptoms from suspicious employee records."""
        query = f"""
            SELECT DISTINCT symptoms
            FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_det_suspicious_emp`
            WHERE symptoms IS NOT NULL
            ORDER BY symptoms
        """
        return self.get_client("name").query(query).to_dataframe()

    def _build_employee_analytics_where_clause(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        area: Optional[str] = None,
        region: Optional[str] = None,
        branch: Optional[str] = None,
        outlet: Optional[str] = None,
        sub_branch_cd: Optional[str] = None,
        alert_source: Optional[str] = None,
    ) -> str:
        conditions = []
        if start_date:
            conditions.append(
                f"CAST(a.detection_date AS TIMESTAMP) >= TIMESTAMP({json.dumps(start_date.isoformat())})"
            )
        if end_date:
            conditions.append(
                f"CAST(a.detection_date AS TIMESTAMP) <= TIMESTAMP({json.dumps(end_date.isoformat())})"
            )

        for column, value in (
            ("b.area_nm", area),
            ("b.region_nm", region),
            ("b.branch_nm", branch),
            ("b.sub_branch_nm", outlet),
            ("b.sub_branch_cd", sub_branch_cd),
            ("a.alert_source", alert_source),
        ):
            if value:
                conditions.append(f"{column} = {json.dumps(value)}")

        return f"WHERE {and_joiner.join(conditions)}" if conditions else ""

    def get_symptom_distribution_employees(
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
        """Get symptom distribution for suspicious employees."""
        where_clause = self._build_employee_analytics_where_clause(
            start_date, end_date, area, region, branch, outlet, sub_branch_cd, alert_source
        )
        query = f"""
            SELECT
                a.symptoms,
                COUNT(*) AS count,
                COUNT(DISTINCT a.nik_pendek) AS unique_employees,
                a.tingkat_risiko
            FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_det_suspicious_emp` a
            LEFT JOIN `prod-datalake.vt_lookup_branch` b
                ON a.sub_branch_cd = b.sub_branch_cd
            {where_clause}
            GROUP BY a.symptoms, a.tingkat_risiko
            ORDER BY count DESC
        """
        return self.get_client("name").query(query).to_dataframe()

    def get_geographic_analysis_employees(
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
        """Get geographic analysis for suspicious employees."""
        where_clause = self._build_employee_analytics_where_clause(
            start_date, end_date, area, region, branch, outlet, sub_branch_cd, alert_source
        )
        client = self.get_client("name")
        results = []

        for field, alias in (
            ("b.region_nm", "region"),
            ("b.area_nm", "area"),
            ("b.branch_nm", "branch"),
        ):
            query = f"""
                SELECT
                    {field} AS {alias},
                    COUNT(*) AS count,
                    COUNT(DISTINCT a.nik_pendek) AS unique_employees
                FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_det_suspicious_emp` a
                LEFT JOIN `prod-datalake.vt_lookup_branch` b
                    ON a.sub_branch_cd = b.sub_branch_cd
                {where_clause}
                GROUP BY {field}
                ORDER BY count DESC
            """
            results.append(client.query(query).to_dataframe())

        return results[0], results[1], results[2]

    def get_trend_analysis_employees(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        area: Optional[str] = None,
        region: Optional[str] = None,
        branch: Optional[str] = None,
        outlet: Optional[str] = None,
        sub_branch_cd: Optional[str] = None,
        group_by: Optional[str] = None,
        alert_source: Optional[str] = None,
    ) -> pd.DataFrame:
        """Get trend analysis for suspicious employees."""
        date_formats = {
            "day": ("FORMAT_DATE('%Y-%m-%d', DATE(a.detection_date))", "day"),
            "week": ("FORMAT_DATE('%Y-%U', DATE(a.detection_date))", "week"),
            "month": ("FORMAT_DATE('%Y-%m', DATE(a.detection_date))", "month"),
        }
        date_format, date_alias = date_formats.get(group_by, date_formats["day"])
        where_clause = self._build_employee_analytics_where_clause(
            start_date, end_date, area, region, branch, outlet, sub_branch_cd, alert_source
        )
        query = f"""
            SELECT
                {date_format} AS {date_alias},
                COUNT(*) AS count,
                COUNT(DISTINCT a.nik_pendek) AS unique_employees,
                COUNT(DISTINCT a.symptoms) AS unique_symptoms
            FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_det_suspicious_emp` a
            LEFT JOIN `prod-datalake.vt_lookup_branch` b
                ON a.sub_branch_cd = b.sub_branch_cd
            {where_clause}
            GROUP BY {date_format}
            ORDER BY {date_alias} ASC
        """
        return self.get_client("name").query(query).to_dataframe()

    def get_risk_assessment_employees(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        area: Optional[str] = None,
        region: Optional[str] = None,
        branch: Optional[str] = None,
        outlet: Optional[str] = None,
        sub_branch_cd: Optional[str] = None,
        alert_source: Optional[str] = None,
    ) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Get risk assessment analytics for suspicious employees."""
        where_clause = self._build_employee_analytics_where_clause(
            start_date, end_date, area, region, branch, outlet, sub_branch_cd, alert_source
        )
        from_clause = f"""
            FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_sum_suspicious_emp` a
            LEFT JOIN `prod-datalake.vt_lookup_branch` b
                ON a.sub_branch_cd = b.sub_branch_cd
            {where_clause}
        """
        risk_query = f"""
            WITH skor_risk AS (
                SELECT
                    a.symptoms,
                    a.nik_pendek,
                    a.tingkat_risiko,
                    CASE
                        WHEN a.tingkat_risiko = 'High' THEN 5
                        WHEN a.tingkat_risiko = 'Moderate to High' THEN 4
                        WHEN a.tingkat_risiko = 'Moderate' THEN 3
                        ELSE 4
                    END AS skor_risiko
                {from_clause}
            )
            SELECT
                tingkat_risiko,
                COUNT(*) AS count,
                COUNT(DISTINCT nik_pendek) AS unique_employees,
                AVG(skor_risiko) AS avg_skor_risiko,
                SUM(skor_risiko) AS total_skor_risiko,
                MIN(skor_risiko) AS min_skor_risiko,
                MAX(skor_risiko) AS max_skor_risiko
            FROM skor_risk
            GROUP BY tingkat_risiko
            ORDER BY tingkat_risiko
        """
        symptom_risk_query = f"""
            WITH skor_risk AS (
                SELECT
                    a.symptoms,
                    a.nik_pendek,
                    a.tingkat_risiko,
                    CASE
                        WHEN a.tingkat_risiko = 'High' THEN 5
                        WHEN a.tingkat_risiko = 'Moderate to High' THEN 4
                        WHEN a.tingkat_risiko = 'Moderate' THEN 3
                        ELSE 4
                    END AS skor_risiko
                {from_clause}
            )
            SELECT
                symptoms,
                COUNT(*) AS count,
                AVG(skor_risiko) AS avg_skor_risiko,
                SUM(skor_risiko) AS total_skor_risiko,
                MAX(skor_risiko) AS max_skor_risiko
            FROM skor_risk
            GROUP BY symptoms
            ORDER BY avg_skor_risiko DESC
            LIMIT 10
        """
        client = self.get_client("name")
        risk_df = client.query(risk_query).to_dataframe()
        symptom_risk_df = client.query(symptom_risk_query).to_dataframe()
        return risk_df, symptom_risk_df

    def fetch_suspicious_employees(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        cif: Optional[str] = None,
        symptoms: Optional[str] = None,
        area_nm: Optional[str] = None,
        region_nm: str = None,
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
        """Fetch suspicious customers from BigQuery for customer detail"""
        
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
            where_conditions.append(f"emp.symptoms LIKE '%Machine Learning%'")
        if alert_source == rule_based:
            where_conditions.append(f"emp.symptoms NOT LIKE '%Machine Learning%'")
        if tingkat_risiko:
            where_conditions.append(f"emp.tingkat_risiko = '{tingkat_risiko}")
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
        ca.new_keterangan as keterangan,
        from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_suspicious_emp emp
        left join (select updated_by, update_time, left(case_id, 10) as cif, new_status, new_keterangan, new_assignee from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_log_case_id order by update_time desc) as ca
        on emp.cif = ca.cif and emp.region_nm = ca.new_assignee
        where {where_clause} and emp.nik_pendek not like '%='
        ORDER BY emp.detection_date DESC
        LIMIT {limit}
        OFFSET {offset}
        """
        
        try:
            client = self.get_client('name')
            logger.info(f"Executing query: {query}")
            df = client.query(query).to_dataframe()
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
        ca.new_keterangan as keterangan,
        from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_suspicious_emp emp
        left join (select updated_by, update_time, left(case_id, 10) as cif, new_status, new_keterangan, new_assignee from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_log_case_id order by update_time desc) as ca
        on emp.cif = ca.cif and emp.region_nm = ca.new_assignee
        where {where_clause}
        ) as s   
     """
        
        try:
            client = self.get_client('name')
            logger.info(f"Executing count query: {query}")
            result = client.query(query).to_dataframe()
            total_count = int(result['total_count'].iloc[0])
            logger.info(f"Total count: {total_count}")
            return total_count
            
        except Exception as e:
            logger.error(f"Error getting suspicious customers count: {e}")
            return 0


    def fetch_employees_details_table(
        self,
        nik_pendek: Optional[str] = None,
        create_by: Optional[str] = None,
        update_by: Optional[str] = None,
        approval_by: Optional[str] = None,
        analyzed_by: Optional[str] = None,
        tgl_transaksi: Optional[datetime] = None,
        create_date: Optional[datetime] = None,
        update_date: Optional[datetime] = None,
        cif: Optional[str] = None,
        no_kontrak: Optional[str] = None,
        deskripsi: Optional[str] = None,
        up: Optional[str] = None,
        sub_branch_code: Optional[str] = None,
        sub_branch: Optional[str] = None,
        limit: int = 1000,
        offset: int = 0
    ) -> pd.DataFrame:
        """Fetch suspicious customers from BigQuery for customer detail"""
        
        # Build WHERE conditions
        where_conditions = []
        
        if nik_pendek:
            where_conditions.append(f"update_by LIKE '%{nik_pendek}%' or create_by LIKE '%{nik_pendek}%'")
        
        if create_by:
            where_conditions.append(f"create_by = '{create_by}'")
        
        if update_by:
            where_conditions.append(f"update_by = '{update_by}'")
        
        if approval_by:
            where_conditions.append(f"approval_by = '{approval_by}'")
        
        if analyzed_by:
            where_conditions.append(f"analyzed_by = '{analyzed_by}'")
        
        if tgl_transaksi:
            # Use more precise timestamp format for better filtering
            tgl_timestamp = tgl_transaksi.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"tgl_transaksi = CAST('{tgl_timestamp}' AS TIMESTAMP)")

        if create_date:
            # Use more precise timestamp format for better filtering
            create_timestamp = create_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"create_date = CAST('{create_timestamp}' AS TIMESTAMP)")

        if update_date:
            # Use more precise timestamp format for better filtering
            update_timestamp = update_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"update_date = CAST('{update_timestamp}' AS TIMESTAMP)")
        
        if cif:
            where_conditions.append(f"cif LIKE '%{cif}%'")
        
        if no_kontrak:
            where_conditions.append(f"no_kontrak = '{no_kontrak}'")
        
        if deskripsi:
            where_conditions.append(f"deskripsi LIKE '%{deskripsi}%'")
        
        if up:
            where_conditions.append(f"up = '{up}'")
        
        if sub_branch_code:
            where_conditions.append(f"sub_branch_cd = '{sub_branch_code}'")

        if sub_branch:
            where_conditions.append(f"sub_branch_nm = '{sub_branch}'") 
        
        where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
        
        query = f"""
        SELECT 
            *
        FROM {TABLE_ENV}-datamart_audit.dm_tbl_emp_detail
        WHERE {where_clause} AND up != 0
        ORDER BY create_date DESC
        LIMIT {limit}
        OFFSET {offset}
        """
        
        try:
            client = self.get_client('name')
            logger.info(f"Executing query: {query}")
            df = client.query(query).to_dataframe()
            logger.info(f"Query executed successfully, got {len(df)} rows")
            logger.info(f"DataFrame dtypes before cleaning: {df.dtypes.to_dict()}")

            # Handle BigQuery data type conversion issues
            # Sometimes numeric fields are returned as strings even with correct schema
            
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
            if 'update_date' in df.columns:
                sample_val = df['update_date'].iloc[0] if len(df) > 0 else None
                logger.info(f"Sample update_date value: {sample_val} (type: {type(sample_val)})")


            return df
        except Exception as e:
            logger.error(f"Error fetching suspicious employees: {e}")
            logger.error(f"Query was: {query}")
            return pd.DataFrame()

    def fetch_employees_details_up_kontrak(
        self,
        terkahir_proses: Optional[str] = None,
        terakhir_date: Optional[datetime] = None,
        jumlah_kontrak: Optional[int] = None,
        total_up: Optional[float] = None,
        limit: int = 1000,
        offset: int = 0
    ) -> pd.DataFrame:
        """Fetch suspicious customers from BigQuery for customer detail"""
        
        # Build WHERE conditions
        where_conditions = []
        
        if terkahir_proses:
            where_conditions.append(f"terkahir_proses = '{terkahir_proses}'")
        
        if terakhir_date:
            # Use more precise timestamp format for better filtering
            terakhir_timestamp = terakhir_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"terakhir_date = CAST('{terakhir_timestamp}' AS TIMESTAMP)")
        
        if jumlah_kontrak:
            where_conditions.append(f"jumlah_kontrak = {jumlah_kontrak}")
        
        if total_up:
            where_conditions.append(f"total_up = {total_up}") 
        
        where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
        
        query = f"""
        SELECT 
            *
        FROM {TABLE_ENV}-datamart_audit.dm_grafik_sidik_up_kontrak_emp
        WHERE {where_clause}
        ORDER BY terakhir_date DESC
        LIMIT {limit}
        OFFSET {offset}
        """
        
        try:
            client = self.get_client('name')
            logger.info(f"Executing query: {query}")
            df = client.query(query).to_dataframe()
            logger.info(f"Query executed successfully, got {len(df)} rows")
            logger.info(f"DataFrame dtypes before cleaning: {df.dtypes.to_dict()}")

            # Handle BigQuery data type conversion issues
            df['jumlah_kontrak'] = df['jumlah_kontrak'].astype(object)
            

            # Log sample values for timestamp columns
            if 'terakhir_date' in df.columns:
                sample_val = df['terakhir_date'].iloc[0] if len(df) > 0 else None
                logger.info(f"Sample terakhir_date value: {sample_val} (type: {type(sample_val)})")

            return df
        except Exception as e:
            logger.error(f"Error fetching employee UP/kontrak records: {e}")
            logger.error(f"Query was: {query}")
            return pd.DataFrame()

    def fetch_employees_details_bj(
        self,
        terkahir_proses: Optional[str] = None,
        terakhir_date: Optional[datetime] = None,
        jumlah_bj: Optional[int] = None,
        limit: int = 1000,
        offset: int = 0
    ) -> pd.DataFrame:
        """Fetch suspicious customers from BigQuery for customer detail"""
        
        # Build WHERE conditions
        where_conditions = []
        
        if terkahir_proses:
            where_conditions.append(f"terkahir_proses = '{terkahir_proses}'")
        
        if terakhir_date:
            # Use more precise timestamp format for better filtering
            terakhir_timestamp = terakhir_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"terakhir_date = CAST('{terakhir_timestamp}' AS TIMESTAMP)")
        
        if jumlah_bj:
            where_conditions.append(f"jumlah_bj = {jumlah_bj}")
        
        where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
        
        query = f"""
        with base as (
        SELECT
        terkahir_proses,
        date(terakhir_date) terakhir_date,
        tot_bj
        FROM `{TABLE_ENV}-datamart_audit.dm_grafik_sidik_bj_emp` 
        where tot_bj is not null

        )
        select
        terkahir_proses,
        terakhir_date,
        sum(tot_bj) as tot_bj
        from base
        WHERE {where_clause}
        group by terkahir_proses, terakhir_date
        ORDER BY terakhir_date DESC
        LIMIT {limit}
        OFFSET {offset}
        """
        
        try:
            client = self.get_client('name')
            logger.info(f"Executing query: {query}")
            df = client.query(query).to_dataframe()
            logger.info(f"Query executed successfully, got {len(df)} rows")
            logger.info(f"DataFrame dtypes before cleaning: {df.dtypes.to_dict()}")

            
            return df
        except Exception as e:
            logger.error(f"Error fetching employee barang jaminan records: {e}")
            logger.error(f"Query was: {query}")
            return pd.DataFrame()

    def fetch_ml_explainer(
        self,
        nik_pendek: Optional[str] = None,
    ):
        """Fetch ML explainer information for a specific employee based on nik_pendek"""
        # Implementation for fetching ML explainer
        where_conditions = []
        if nik_pendek:
            where_conditions.append(f"a.nik_pendek = '{nik_pendek}'")
        where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
        query = f"""
        with list as (
        SELECT distinct
        a.nik_pendek, Feature, Importance, a.detection_date
        FROM {TABLE_ENV}-datamart_audit.dm_dt_sidik_ml_employee a
        left join {TABLE_ENV}-datamart_audit.dm_dt_sidik_ml_employee_explainer b
                on a.detection_date = b.detection_date
                
        where {where_clause} and
        Feature not like '%jumlah_imputasi%' and (Feature like '%>%' or Feature like '%<%')
        -- REGEXP_CONTAINS(Feature, r'^[a-zA-Z]+$')
        order by a.detection_date, Importance desc
        limit 5
        ), 
        summary as (
        select 
        nik_pendek,
        concat(Feature, ' dengan nilai ', Importance) as deskripsi,
        -- STRING_AGG(Feature, ', ') as Explainer,
        -- STRING_AGG(CAST(Importance as STRING), ', ') as Nilai,
        detection_date
        from list
        group by nik_pendek, detection_date, Feature, Importance

        )
        select
        nik_pendek,
        concat('Variabel terpenting bagi model menentukan anomali: ' ,string_agg(deskripsi, ', ')) as deskripsi,
        detection_date
        from summary
        group by nik_pendek, detection_date
        """
        try:
            client = self.get_client('name')
            df = client.query(query).to_dataframe()
            return df.to_dict() if not df.empty else None
        except Exception as e:
            logger.error(f"Error fetching ML explainer: {e}")
            return None

    def get_distinct_counts_employees(
        self, 
        start_date: Optional[datetime] = None, 
        end_date: Optional[datetime] = None,
        symptoms: Optional[str] = None,
        branch_code: Optional[str] = None,
        area_nm: Optional[str] = None,
        region_nm: str = None,
        branch_nm: Optional[str] = None,
        sub_branch_nm: Optional[str] = None,
        sub_branch_cd: Optional[str] = None,
        alert_source: Optional[str] = None,
        tingkat_risiko: Optional[str] = None,
        nik_pendek: Optional[str] = None,
        status: Optional[str] = None,
        keterangan: Optional[str] = None,
        updated_by: Optional[str] = None,
        update_time: Optional[datetime] = None
        ) -> Dict[str, Any]:
        """Get distinct counts for nik pendek, rekening, and kontrak"""
        # Build WHERE clause
        where_conditions = []
        if start_date:
            where_conditions.append(f"emp.detection_date >= TIMESTAMP('{start_date.strftime('%Y-%m-%d %H:%M:%S')}')")
        if end_date:
            where_conditions.append(f"emp.detection_date <= TIMESTAMP('{end_date.strftime('%Y-%m-%d %H:%M:%S')}')")
        if symptoms:
            where_conditions.append(f"emp.symptoms LIKE '%{symptoms}%'")
        
        if branch_code:
            where_conditions.append(f"emp.sub_branch_cd = '{branch_code}'")
        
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
            where_conditions.append(f"emp.symptoms LIKE '%Machine Learning%'")
        if alert_source == rule_based:
            where_conditions.append(f"emp.symptoms NOT LIKE '%Machine Learning%'")
        
        if nik_pendek:
            where_conditions.append(f"emp.nik_pendek = '{nik_pendek}'")
        
                
        where_clause = where + and_joiner.join(where_conditions) if where_conditions else "WHERE detection_date >= TIMESTAMP_SUB(TIMESTAMP(DATETIME(CURRENT_TIMESTAMP(), 'Asia/Jakarta')), INTERVAL 30 DAY)"

        query = f"""
        SELECT
            COUNT(DISTINCT emp.nik_pendek) as distinct_nik_pendek_count,
            SUM( b.tot_bj) as distinct_bj_count, 
            SUM( c.jumlah_kontrak) as distinct_kontrak_count
        from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_suspicious_emp emp
                left join (select updated_by, update_time, left(case_id, 10) as cif, new_status, new_keterangan, new_assignee from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_log_case_id order by update_time desc) as ca
                on emp.cif = ca.cif and emp.region_nm = ca.new_assignee
        LEFT JOIN {TABLE_ENV}-datamart_audit.dm_grafik_sidik_bj_emp b
            ON emp.nik_pendek=b.terkahir_proses
        LEFT JOIN {TABLE_ENV}-datamart_audit.dm_grafik_sidik_up_kontrak_emp c
        ON emp.nik_pendek=c.terkahir_proses
        {where_clause}
        """# alternative tabel join dm_tbl_sidik_kredit & dm_det_tbl_sidik_te_poc

        try:
            client = self.get_client('name')
            df = client.query(query).to_dataframe()
            logger.info(f"Query executed successfully, {query}")
            if not df.empty:
                stats = df.iloc[0].to_dict()
                return {
                    'total_customers': stats['distinct_nik_pendek_count']
                    ,'distinct_bj_count': stats['distinct_bj_count'],
                    'distinct_kontrak_count': stats['distinct_kontrak_count']
                }

            return {
                'total_customers': 0,
                'distinct_bj_count': 0,
                'distinct_kontrak_count': 0
            }

        except Exception as e:
            logger.error(f"Error fetching distinct counts: {e}")
            return {
                'total_customers': 0,
                'distinct_bj_count': 0,
                'distinct_kontrak_count': 0
            }

    def get_case_id_employees(
        self,
        case_id: Optional[str] = None
    ) -> Optional[dict]:
        """fetch case_id data"""
        
        # Build WHERE conditions with parameters
        where_conditions = []
        
        if case_id:
            where_conditions.append(f"a.caseid = '{case_id}'")
        
        where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
        
        query = f"""
        SELECT distinct
            a.caseid as case_id,
            a.status,
            a.keterangan,
            a.assignee,
            a.update_time,
            a.detection_date,
            a.tingkat_risiko,
            b.log_id, 
            b.update_time as update_time_log
        FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_caseid_emp` a
        LEFT JOIN (
            SELECT case_id, 
                log_id, 
                update_time,
                ROW_NUMBER() OVER (PARTITION BY case_id ORDER BY update_time DESC) as rn
            FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_log_case_id_employees`
        ) b ON a.caseid = b.case_id AND b.rn = 1
        WHERE {where_clause}
        ORDER BY b.update_time DESC, a.detection_date desc, a.tingkat_risiko DESC
        """
        
        try:
            client = self.get_client('name')
            logger.info(f"Executing query: {query}")
            df = client.query(query).to_dataframe()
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
        area_nm: Optional[str] = None,
        region_nm: Optional[str] = None,
        branch_nm: Optional[str] = None,
        sub_branch_nm: Optional[str] = None,
        sub_branch_cd: Optional[str] = None,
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
            where_conditions.append(f"a.detection_date >= TIMESTAMP('{start_date}')")

        if end_date:
            end_date = end_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"a.detection_date  <= TIMESTAMP('{end_date}')")
        
        if symptoms:
            where_conditions.append(f"a.symptoms LIKE '%{symptoms}%'")
        
        if area_nm:
            where_conditions.append(f"a.area_nm = '{area_nm}'")
        
        if region_nm:
            where_conditions.append(f"a.region_nm = '{region_nm}'")

        if branch_nm:
            where_conditions.append(f"a.branch_nm = '{branch_nm}'")

        if sub_branch_nm:
            where_conditions.append(f"a.sub_branch_nm = '{sub_branch_nm}'")

        if sub_branch_cd:
            where_conditions.append(f"a.sub_branch_cd = '{sub_branch_cd}'")

        if jumlah_symptoms:
            where_conditions.append(f"a.jumlah_symptoms = {jumlah_symptoms}")

        if alert_source:
            where_conditions.append(f"a.alert_source LIKE '%{alert_source}%'")

        if status is not None:
            empty_status = "a.status IS NULL"
            if status.lower() == 'null':
                where_conditions.append(empty_status)
            elif status.lower() == 'none':
                where_conditions.append(empty_status)
            else:
                where_conditions.append(f"a.status = '{status}'")
        
        if case_id:
            where_conditions.append(f"a.caseid = '{case_id}'")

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

        where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
        
        query = f"""
        select distinct
            * 
        from (
        SELECT DISTINCT
        a.caseid as case_id,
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
        from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_caseid_emp a
            LEFT JOIN (
                SELECT case_id, 
                    log_id, 
                    update_time,
                    ROW_NUMBER() OVER (PARTITION BY case_id ORDER BY update_time DESC) as rn
                FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_log_case_id_employees`
            ) b ON a.caseid = b.case_id AND b.rn = 1
        WHERE {where_clause}
        ORDER BY b.update_time, a.detection_date, a.tingkat_risiko DESC
        )
        LIMIT {limit}
        OFFSET {offset}
        """
        
        try:
            client = self.get_client('name')
            logger.info(f"Executing query: {query}")
            df = client.query(query).to_dataframe()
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
            
            return df
        
        except Exception as e:
            logger.error(f"Error fetching suspicious customers: {e}")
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
        jumlah_symptoms: Optional[str] = None,
        status: Optional[str] = None,
        assignee: Optional[str] = None,
        update_time: Optional[datetime] = None,
        keterangan: Optional[str] = None,
    ) -> int:
        """Get total count of suspicious customers for pagination"""
        
        # Build WHERE conditions with parameters (same logic as fetch_caseid)
        where_conditions = []
        
        if start_date:
            start_date = start_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"detection_date >= TIMESTAMP('{start_date}')")

        if end_date:
            end_date = end_date.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"detection_date  <= TIMESTAMP('{end_date}')")
        
        if symptoms:
            where_conditions.append(f"symptoms LIKE '%{symptoms}%'")
        
        if area_nm:
            where_conditions.append(f"area_nm = '{area_nm}'")
        
        if region_nm:
            where_conditions.append(f"region_nm = '{region_nm}'")

        if branch_nm:
            where_conditions.append(f"branch_nm = '{branch_nm}'")

        if sub_branch_nm:
            where_conditions.append(f"sub_branch_nm = '{sub_branch_nm}'")

        if sub_branch_cd:
            where_conditions.append(f"sub_branch_cd = '{sub_branch_cd}'")

        if jumlah_symptoms:
            where_conditions.append(f"jumlah_symptoms = {jumlah_symptoms}")

        # if alert_source:
        #     where_conditions.append(f"alert_source LIKE '%{alert_source}%'")
            
        if status is not None:
            if status.lower() == 'null':
                where_conditions.append("status IS NULL")
            elif status.lower() == 'none':
                where_conditions.append("status IS NULL")
            else:
                where_conditions.append(f"status = '{status}'")
        
        if case_id:
            where_conditions.append(f"case_id = '{case_id}'")

        if nik_pendek:
            where_conditions.append(f"nik_pendek = '{nik_pendek}'")
        
        if assignee:
            where_conditions.append(f"assignee = '{assignee}'")

        if update_time:
            update_time_str = update_time.strftime('%Y-%m-%d %H:%M:%S')
            where_conditions.append(f"update_time >= TIMESTAMP('{update_time_str}')")

        if keterangan:
            where_conditions.append(f"keterangan LIKE '%{keterangan}%'")
        
        where_clause = and_joiner.join(where_conditions) if where_conditions else "1=1"
        
        query = f"""
        SELECT COUNT(*) as total_count
        FROM (select distinct * from {TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_caseid_emp) 
        WHERE {where_clause}
        """
        
        try:
            client = self.get_client('name')
            logger.info(f"Executing count query: {query}")
            result = client.query(query).to_dataframe()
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
            client = self.get_client('name')
            
            # Use parameterized query to prevent SQL injection
            query = f"""
            UPDATE {TABLE_ENV}-datamart_audit.dm_tbl_sidik_fetch_caseid_emp 
            SET status = @new_status, keterangan = @new_keterangan, assignee = @new_assignee, update_time = TIMESTAMP(DATETIME(CURRENT_TIMESTAMP(), 'Asia/Jakarta'))
            WHERE caseid = @case_id
            """
            
            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("new_status", "STRING", new_status),
                    bigquery.ScalarQueryParameter("new_keterangan", "STRING", new_keterangan),
                    bigquery.ScalarQueryParameter("new_assignee", "STRING", new_assignee),
                    bigquery.ScalarQueryParameter("case_id", "STRING", case_id),
                ]
            )
                
            logger.info(f"Executing status update for case_id: {case_id} to status: {new_status}, keterangan:{new_keterangan}")
            query_job = client.query(query, job_config=job_config)
            query_job.result()  # Wait for the DML query to complete
            
            # Check if any rows were actually updated
            if query_job.num_dml_affected_rows > 0:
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
        "Fetch case status & keterangan log from biquery"
        try:
            client = self.get_client('name')
            
            query = f"""
            SELECT *
            FROM `{TABLE_ENV}-datamart_audit.dm_tbl_sidik_log_case_id_employees`
            WHERE case_id = @case_id
            ORDER BY update_time DESC
            """
            
            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("case_id", "STRING", case_id)
                ]
            )
            
            logger.info(f"Fetching audit log for case_id: {case_id}")
            df_log = client.query(query, job_config=job_config).to_dataframe()
            
            df_log = clean_dataframe_for_json(df_log)
            records = df_log.to_dict("records") if not df_log.empty else []
            
            logger.info(f"Success fetching status & keterangan log for case_id: {case_id}, got {len(records)} rows")
            return records
        except Exception as e:
            logger.error(f"Error fetching status & keterangan log for case_id {case_id}: {e}")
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
        "Insert case status & keterangan log to biquery"
        try:
            client = self.get_client('name')
            
            query = f"""
            INSERT INTO {TABLE_ENV}-datamart_audit.dm_tbl_sidik_log_case_id_employees
            (case_id, old_status, new_status, old_keterangan, new_keterangan, old_assignee, new_assignee, updated_by, updated_by_role, update_time, log_id)
            VALUES
            (@case_id, @old_status, @new_status, @old_keterangan, @new_keterangan, @old_assignee, @new_assignee, @updated_by, @updated_by_role, TIMESTAMP(DATETIME(CURRENT_TIMESTAMP(), 'Asia/Jakarta')), @log_id)
            """
            
            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("case_id", "STRING", case_id),
                    bigquery.ScalarQueryParameter("old_status", "STRING", old_status),
                    bigquery.ScalarQueryParameter("new_status", "STRING", new_status),
                    bigquery.ScalarQueryParameter("old_keterangan", "STRING", old_keterangan),
                    bigquery.ScalarQueryParameter("new_keterangan", "STRING", new_keterangan),
                    bigquery.ScalarQueryParameter("old_assignee", "STRING", old_assignee),
                    bigquery.ScalarQueryParameter("new_assignee", "STRING", new_assignee),
                    bigquery.ScalarQueryParameter("updated_by", "STRING", updated_by),
                    bigquery.ScalarQueryParameter("updated_by_role", "STRING", updated_by_role),
                    bigquery.ScalarQueryParameter("update_time", "TIMESTAMP", update_time),
                    bigquery.ScalarQueryParameter("log_id", "STRING", log_id)
                ]
            )
            
            logger.info(f"Inserting audit log for case_id: {case_id}")
            query_job = client.query(query, job_config=job_config)
            query_job.result()  # Wait for the query to complete
            
            logger.info(f"Success insert status & keterangan log for case_id: {case_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error insert status & keterangan log for case_id {case_id}: {e}")
            return False
