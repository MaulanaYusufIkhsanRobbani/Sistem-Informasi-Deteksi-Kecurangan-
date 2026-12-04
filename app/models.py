"""Pydantic models for API requests and responses"""
from __future__ import annotations
from collections.abc import Mapping
from datetime import datetime
from typing import List, Optional, Dict, Any, Generic, TypeVar, get_args
from pydantic import BaseModel as PydanticBaseModel, Field, model_validator
from enum import Enum

#buat ngecek apakah field type nya datetime, kalo iya dan value nya kosong string, maka diubah ke None
def _contains_datetime_type(annotation):
    return annotation is datetime or any(
        _contains_datetime_type(argument) for argument in get_args(annotation)
    )

#biar bisa nerima empty string untuk datetime field, dan diubah ke None
class BaseModel(PydanticBaseModel):
    @model_validator(mode="before")
    @classmethod
    def empty_datetime_strings_to_none(cls, value):
        if not isinstance(value, Mapping):
            return value

        normalized = dict(value)
        for field_name, model_field in cls.model_fields.items():
            field_value = normalized.get(field_name)
            if (
                _contains_datetime_type(model_field.annotation)
                and isinstance(field_value, str)
                and not field_value.strip()
            ):
                normalized[field_name] = None
        return normalized


class SuspiciousCustomer(BaseModel):
    """Suspicious customer model"""
    cif: str
    symptoms: Optional[str] = None
    branch_code: Optional[str] = None
    detection_date: Optional[datetime] = None
    tingkat_risiko: Optional[str] = None
    branch_nm: Optional[str] = None
    nama_outlet: Optional[str] = None
    area_nm: Optional[str] = None
    region_nm: Optional[str] = None
    alert_source: Optional[str] = None
    status: Optional[str] = None
    keterangan: Optional[str] = None
    updated_by: Optional[str] = None
    update_time: Optional[datetime] = None

class SuspiciousCustomerDetail(BaseModel):
    """Suspicious customer model"""
    cif: str
    symptoms: Optional[str] = None
    violation_value_trx: Optional[str] = None
    violation_value_nominal: Optional[str] = None
    violation_value_gram: Optional[str] = None
    violation_value_jarak: Optional[str] = None
    violation_value_cif: Optional[str] = None
    value_trx: Optional[float] = None
    value_nominal: Optional[float] = None
    value_gram: Optional[float] = None
    skor_risiko: Optional[float] = None
    branch_code: Optional[str] = None
    detection_date: Optional[datetime] = None
    tingkat_risiko: Optional[str] = None
    branch_nm: Optional[str] = None
    nama_outlet: Optional[str] = None
    area_nm: Optional[str] = None
    region_nm: Optional[str] = None
    alert_source: Optional[str] = None
    status: Optional[str] = None
    keterangan: Optional[str] = None
    updated_by: Optional[str] = None
    update_time: Optional[datetime] = None
    nik_karyawan: Optional[str] = None
    

class CreditTransaction(BaseModel):
    """Credit transaction model"""
    cif: str
    nilai_up: float
    tgl_transaksi: Optional[datetime] = None
    no_kontrak: Optional[str] = None
    kode_outlet: Optional[str] = None 
    nama_outlet:Optional[str] = None
    branch_cd: Optional[str] = None
    status_rek: Optional[str] = None
    branch_nm: Optional[str] = None
    region_nm: Optional[str] = None
    symptoms: Optional[str] = None
    source_type: str  # 'realtime' or 'historical'


class TETransaction(BaseModel):
    """TE (Transaksi Emas) transaction model"""
    cif: str
    no_rekening: str
    cif_penerima: Optional[str] = None
    no_rekening_penerima: Optional[str] = None
    create_date: Optional[datetime] =None
    kode_outlet: Optional[str] = None
    jenis_transaksi: str
    nominal_trx: float
    berat_emas: Optional[float] = None
    nama_outlet: Optional[str] = None
    symptoms: Optional[str] = None
    source_type: str  # 'realtime' or 'historical'

class NonTunaiTransaction(BaseModel):
    """Non tunai transaction"""
    cif: str
    no_rek_bank: str
    create_date: Optional[datetime] =None
    kode_outlet: Optional[str] = None
    no_kontrak: Optional[str]=None
    sub_branch_nm: Optional[str] = None
    branch_nm: Optional[str] = None
    area_nm: Optional[str] = None
    region_nm: Optional[str] = None
    no_rek_bank_karyawan: Optional[str] = None
    symptoms: Optional[str] = None
    up: float


class CreditStatistics(BaseModel):
    total_credit_amount: float
    total_credit_count: int
    unique_credit_customers: int


class CreditData(BaseModel):
    records: List[CreditTransaction]
    statistics: CreditStatistics


class TEStatistics(BaseModel):
    total_te_amount: float
    total_te_count: int
    unique_te_customers: int


class TEData(BaseModel):
    records: List[TETransaction]
    statistics: TEStatistics


class NonTunaiStatistics(BaseModel):
    total_nontunai_amount: float
    total_nontunai_count: int
    unique_nontunai_customers: int


class NonTunaiData(BaseModel):
    records: List[NonTunaiTransaction]
    statistics: NonTunaiStatistics

class CustomerEvidence(BaseModel):
    """Customer evidence data"""
    customer: SuspiciousCustomer
    credit_transactions: List[CreditTransaction] = []
    te_transactions: List[TETransaction] = []
    non_tunai_transactions: List[NonTunaiTransaction] = []
    total_credit_amount: float = 0.0
    total_te_amount: float = 0.0
    total_non_tunai_amount: float = 0.0
    transaction_count: int = 0


class CustomerListData(BaseModel):
    """Data payload for customer list"""
    customers: List[SuspiciousCustomer]
    total_count: int
    page: int
    page_size: int
    total_pages: int


class CustomerListResponse(BaseModel):
    """Response for customer list endpoint"""
    responseCode: str
    responseDesc: str = "Successfully retrieved customer list"
    data: CustomerListData


class Status(Enum):
    """Status yang valid buat fetch_caseid / update_status_by_caseid"""
    NULL = 'null'
    OPEN = "open"
    DONE = "done"
    ESKALASI = "eskalasi"
    FRAUD = "fraud"
    NON_FRAUD = "non fraud"
    ON_PROGRESS = "on progress"


class CaseStatusUpdate(BaseModel):
    """Request body for updating a case status"""
    status: Status = Field(..., description="status baru untuk per case_id")
    keterangan: Optional[str] = Field(None, description="Catatan untuk case ini")
    assignee: Optional[str] = Field(None, description="NIK user yang ditugaskan untuk case ini")


class CaseID(BaseModel):
    case_id: str
    cif: Optional[str] = None
    detection_date: Optional[datetime] = None
    symptoms: Optional[str] = None
    tingkat_risiko: Optional[str] = None
    nama_outlet: Optional[str] = None
    kantor_cabang: Optional[str] = None
    kantor_wilayah: Optional[str] = None
    jumlah_symptoms: Optional[str] = None
    status: Optional[str] = None
    log_id: Optional[str] = None
    update_time_log: Optional[datetime] = None
    update_time: Optional[datetime] = None
    keterangan: Optional[str] = None
    assignee: Optional[str] = None
    alert_source: Optional[str] = None
    # last_update: Optional[datetime] = None




class CaseIDListData(BaseModel):
    """Data payload for case ID list"""
    customers: List[CaseID]
    total_count: int
    page: int
    page_size: int
    total_pages: int

class CaseIDListResponse(BaseModel):
    """Response for case ID list endpoint"""
    responseCode: str
    responseDesc: str = "Successfully retrieved case ID list"
    data: CaseIDListData


class CustomerDetailData(BaseModel):
    """Data payload for customer detail"""
    customer: SuspiciousCustomerDetail
    # evidence: CustomerEvidence
    # statistics: Dict[str, Any]

class CustomerDetailResponse(BaseModel):
    responseCode: str
    responseDesc: str = "Successfully retrieved existing customer details"
    data: CustomerDetailData


class FilterParams(BaseModel):
    """Filter parameters for customer list"""
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    symptom: Optional[str] = None
    branch_code: Optional[str] = None
    area: Optional[str] = None
    region: Optional[str] = None
    cif: Optional[str] = None


class StatisticsResponse(BaseModel):
    """Statistics response model"""
    total_customers: int
    customers_by_symptom: Dict[str, int]
    customers_by_branch: Dict[str, int]
    customers_by_area: Dict[str, int]
    customers_by_region: Dict[str, int]
    avg_value_trx: float
    total_value_trx: float
    avg_value_nominal: float
    total_value_nominal: float
    avg_value_gram: float
    total_value_gram: float
    avg_skor_risiko: float
    total_skor_risiko: float
    date_range: Dict[str, datetime]
    unique_symptoms: int
    unique_branches: int
    unique_areas: int
    unique_regions: int
    earliest_detection: datetime
    latest_detection: datetime    


ResponseData = TypeVar("ResponseData")


class APIResponse(BaseModel, Generic[ResponseData]):
    """Standard API response wrapper"""
    responseCode: str
    responseDesc: str
    data: Optional[ResponseData] = None
    error: Optional[str] = None


class DocumentModel(BaseModel):
    """Document model for file metadata"""
    filename: str
    size: int
    content_type: Optional[str] = None
    uploaded_at: Optional[datetime] = None


class DocumentResponse(BaseModel):
    """Response model for single document upload"""
    responseCode: str
    responseDesc: str = "Document uploaded successfully"
    document: DocumentModel


class DocumentListResponse(BaseModel):
    """Response model for listing documents"""
    responseCode: str
    responseDesc: str = "Documents retrieved successfully"
    documents: List[DocumentModel]
    total_count: int


class DocumentUrlResponse(BaseModel):
    """Response model for presigned document URL"""
    responseCode: str
    responseDesc: str = "Presigned URL generated successfully"
    filename: str
    url: str


class ErrorResponse(BaseModel):
    """Error response model"""
    success: bool = False
    message: str
    error: str
    details: Optional[Dict[str, Any]] = None


class CaseIDListData(BaseModel):
    """Data payload for case ID list"""
    customers: List[CaseID]
    total_count: int
    page: int
    page_size: int
    total_pages: int


# User Management Models
class UserMngt(BaseModel):
    """User management model"""
    nik: str = Field(..., description="NIK (Nomor Induk Karyawan)")
    nama: Optional[str] = Field(None, description="Nama lengkap user")
    role_code: Optional[str] = Field(None, description="Kode role user")
    description: Optional[str] = Field(None, description="Deskripsi role")
    unit_kerja: Optional[str] = Field(None, description="Unit Kerja User")
    divisi_kanwil: Optional[str] = Field(None, description="Divisi/Kanwil")
    tingkat: Optional[str] = Field(None, description="Tingkat")
    email: Optional[str] = Field(None, description="Email user")


class UserUpdateRequest(BaseModel):
    """Request body for updating user data"""
    nama: Optional[str] = Field(None, description="Nama lengkap user")
    role_code: Optional[str] = Field(None, description="Kode role user")
    description: Optional[str] = Field(None, description="Deskripsi role")
    unit_kerja: Optional[str] = Field(None, description="Unit Kerja User")

class UserResponseData(BaseModel):
    """Data payload for user response"""
    user: UserMngt
    message: str = "Success"

class UserResponse(BaseModel):
    """Response for user management endpoints"""
    responseCode: str
    responseDesc: str = "Successfully retrieved user details"
    data: UserResponseData

class UserListData(BaseModel):
    """Data payload for user list endpoint"""
    users: List[UserMngt]
    total_count: int
    message: str = "Success"

class UserListResponse(BaseModel):
    """Response for user list endpoint"""
    responseCode: str
    responseDesc: str = "Successfully retrieved user list"
    data: UserListData

class TopCustomerSymptoms(BaseModel):
    """Model for top customers by jumlah_symptoms"""
    cif: str
    start_date: Optional[datetime]=None
    end_date: Optional[datetime]= None
    jumlah_symptoms: int
    skor_risiko: float
    tingkat_risiko: Optional[str] = None
    symptoms: Optional[str] = None
    branch_cd: Optional[float] = None
    detection_date: Optional[datetime] = None
    tingkat_risiko: Optional[str] = None
    branch_nm: Optional[str] = None
    nama_outlet: Optional[str] = None
    area_nm: Optional[str] = None
    region_nm: Optional[str] = None
    skor_risiko: Optional[float] = None

class CifSymptomsQuantity(BaseModel):
    """model to count CIF/symptom freq"""
    jumlah_cif: int
    jumlah_symptoms: int

class CifSymptomsQuantityResponse(BaseModel):
    """Response of CIF/symptoms freq endpoint"""
    data: List[CifSymptomsQuantity]
    total_cif: int
    total_groups: int
    statistics: Dict[str, Any]

class GraphKoneksi(BaseModel):
    """Graph Koneksi model"""
    nik: Optional[str] = Field(..., description="NIK (Nomor Induk Karyawan)")
    cif: str = Field(None, description="Daftar CIF")
    hp: Optional[str] = Field(None, description="No HP customer")
    no_rek_bank: Optional[str] = Field(None, description="No rek bank customer")
    ktp: Optional[str] = Field(None, description="NIK customer")

class GraphTrx(BaseModel):
    """Graph Transaction model"""
    cif: str = Field(None, description="Daftar CIF")
    kode_outlet: Optional[str] = Field(None, description="Kode outlet")
    non_tunai: Optional[float] = Field(None, description="Transaksi non-tunai")
    te: Optional[float] = Field(None, description="Transaksi tabungan emas")
    kredit: Optional[float] = Field(None, description="Transaksi kredit")



class SuspiciousEmployee(BaseModel):
    """Suspicious employee model"""
    nik_pendek: str
    cif: Optional[str] = None
    symptoms: Optional[str] = None
    jumlah_symptoms: Optional[int] = None
    detection_date: Optional[datetime] = None
    tingkat_risiko: Optional[str] = None
    branch_nm: Optional[str] = None
    nama_outlet: Optional[str] = None
    area_nm: Optional[str] = None
    region_nm: Optional[str] = None
    branch_code: Optional[str] = None
    skor_risiko: Optional[float] = None
    alert_source: Optional[str] = None
    kode_outlet: Optional[str] = None
    branch_code: Optional[str] = None
    sub_branch_cd: Optional[str] = None
    sub_branch_nm: Optional[str] = None
    alert_source: Optional[str] = None
    status: Optional[str] = None
    keterangan: Optional[str] = None
    updated_by: Optional[str] = None
    update_time: Optional[datetime] = None



class EmployeeListData(BaseModel):
    """Data payload for employee list"""
    employees: List[SuspiciousEmployee]
    total_count: int
    page: int
    page_size: int
    total_pages: int


class EmployeeListResponse(BaseModel):
    """Response for employee list endpoint"""
    responseCode: str
    responseDesc: str = "Successfully retrieved employee list"
    data: EmployeeListData


class EmployeeCaseID(BaseModel):
    """Employee case ID model"""
    case_id: str
    nik_pendek: Optional[str] = None
    cif: Optional[str] = None
    detection_date: Optional[datetime] = None
    symptoms: Optional[str] = None
    kode_outlet: Optional[str] = None
    tingkat_risiko: Optional[str] = None
    nama_outlet: Optional[str] = None
    kantor_cabang: Optional[str] = None
    kantor_wilayah: Optional[str] = None
    jumlah_symptoms: Optional[int] = None
    status: Optional[str] = None
    keterangan: Optional[str] = None
    assignee: Optional[str] = None
    kode_outlet: Optional[str] = None
    area_nm: Optional[str] = None
    region_nm: Optional[str] = None
    branch_nm: Optional[str] = None
    sub_branch_nm: Optional[str] = None
    alert_source: Optional[str] = None
    log_id: Optional[str] = None
    update_time: Optional[datetime] = None
    update_time_log: Optional[datetime] = None


class EmployeeCaseIDListData(BaseModel):
    """Data payload for employee case ID list"""
    employees: List[EmployeeCaseID]
    total_count: int
    page: int
    page_size: int
    total_pages: int


class EmployeeCaseIDListResponse(BaseModel):
    """Response for employee case ID list endpoint"""
    responseCode: str
    responseDesc: str = "Successfully retrieved employee case ID list"
    data: EmployeeCaseIDListData


class EmployeeDetail(BaseModel):
    """Employee detail model"""
    nik_pendek: str
    create_by: Optional[str] = None
    update_by: Optional[str] = None
    approval_by: Optional[str] = None
    analyzed_by: Optional[str] = None
    tgl_transaksi: Optional[datetime] = None
    create_date: Optional[datetime] = None
    update_date: Optional[datetime] = None
    no_kontrak: Optional[str] = None
    deskripsi: Optional[str] = None
    up: Optional[float] = None
    nama_outlet: Optional[str] = None
    kantor_cabang: Optional[str] = None
    sub_branch_code: Optional[str] = None
    sub_branch: Optional[str] = None
    alert_source: Optional[str] = None

class CreditTransactionEmployee(BaseModel):
    """Credit transaction model for employee"""
    nik_pendek: str
    nilai_up: float
    tgl_transaksi: Optional[datetime] = None
    no_kontrak: Optional[str] = None
    kode_outlet: Optional[str] = None
    nama_outlet: Optional[str] = None
    branch_nd: Optional[str] = None
    area_nm: Optional[str] = None
    source_type: str  # 'realtime' or 'historical'
    status_rek: Optional[str] = None
    tgl_lunas: Optional[datetime] = None
    symptoms: Optional[str] = None
    
class FetchEmployeeCreditDataResponse(BaseModel):
    """Response for fetching employee credit data"""
    responseCode: str
    responseDesc: str = "Successfully retrieved employee credit data"
    data: List[CreditTransactionEmployee]

class EmployeeUPKontrak(BaseModel):
    """Employee UP Kontrak model"""
    nik_pendek: str
    terkahir_proses: Optional[str] = None
    terakhir_date: Optional[datetime] = None
    jumlah_kontrak: Optional[int] = None
    total_up: Optional[float] = None


class EmployeeBarangJaminan(BaseModel):
    """Employee Barang Jaminan model"""
    nik_pendek: str
    terkahir_proses: Optional[str] = None
    terakhir_date: Optional[datetime] = None
    jumlah_bj: Optional[int] = None


class EmployeeDetailData(BaseModel):
    """Data payload for employee detail"""
    employee: SuspiciousEmployee
    statistics: Dict[str, Any]


class EmployeeDetailResponse(BaseModel):
    """Response for employee detail endpoint"""
    responseCode: str
    responseDesc: str = "Successfully retrieved employee details"
    data: EmployeeDetailData

# MinIo
class SimpleAPIResponse(BaseModel):
    success: bool
    message: str

class DocumentModel(BaseModel):
    filename: str
    size: int

class DocumentResponse(BaseModel):
    document: DocumentModel
    message: str

class DocumentListResponse(BaseModel):
    documents: List[DocumentModel]
    total_count: int
    message: str

class DocumentUrlResponse(BaseModel):
    filename: str
    url: str
    message: str
