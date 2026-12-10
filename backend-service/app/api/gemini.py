"""Gemini AI CustomerAnalysis API endpoints"""
import logging
import os
from typing import Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Depends, Body
from pydantic import BaseModel

from ..services.auth_service import get_current_user_dependency

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/gemini", tags=["gemini"])
default_model = "gemini-2.5-flash" 

class GeminiRequest(BaseModel):
    customerData: Dict[str, Any]
    evidenceGraph: Optional[Dict[str, Any]] = None
    # analysisType: str  # 'summary' | 'risk' | 'behavioral' | 'recommendations' | 'evidence'
    model: Optional[str] = default_model  # Default model

class GeminiResponseData(BaseModel):
    analysis: str
    error: Optional[str] = None

class GeminiResponse(BaseModel):
    responseCode: str
    responseDesc: str = "Successfully retrieved existing customer details"
    data: GeminiResponseData
    

class GeminiService:
    """Gemini AI Service for backend processing"""

    AVAILABLE_MODELS = [
        "gemini-1.5-flash-002",  # User's requested model
        "gemini-2.5-pro",        # User's requested model
        "gemini-2.5-flash-lite", # User's requested model
        "gemini-2.0-flash-001",   # User's requested model
        default_model            # Default model for fallback
    ]

    # Model mapping for user-friendly display
    MODEL_DISPLAY_NAMES = {
        "gemini-1.5-flash-002": "Gemini 1.5 Flash",
        "gemini-2.5-pro": "Gemini 2.5 Pro",
        "gemini-2.5-flash-lite": "Gemini 2.5 Flash Lite",
        "gemini-2.0-flash-001": "Gemini 2.0 Flash",
        "gemini-2.5-flash": "Gemini 2.5 Flash"
    }

    def __init__(self):
        try:
            from google.auth import default
            from google.cloud import aiplatform
            from vertexai.preview.generative_models import GenerativeModel
            import json
            import vertexai
            from google.oauth2 import service_account
            from app.config import SaGoogle

            sa = SaGoogle()
            key_path = sa.vertex
            key_dict = json.loads(key_path)
            credentials = service_account.Credentials.from_service_account_info(
                            key_dict, scopes=["https://www.googleapis.com/auth/cloud-platform"],
                        )
            
            project_id = os.getenv("GEMINI_PROJECT_ID")
            location = os.getenv("GEMINI_LOCATION")
            
            vertexai.init(
                credentials=credentials,
                project=project_id,
                location=location,
            )
            
            # Initialize models cache
            self.models = {}
            self.initialized = True

            logger.info("Gemini AI service initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize Gemini AI service: {e}")
            self.initialized = False
            self.models = {}

    def get_model(self, model_name: str = default_model):
        """Get or create a Gemini model instance"""
        if not self.initialized:
            return None

        if model_name not in self.models:
            try:
                from vertexai.preview.generative_models import GenerativeModel
                self.models[model_name] = GenerativeModel(model_name)
                logger.info("Initialized model")
            except Exception as e:
                logger.error(f"Failed to initialize model: {e}")
                return None

        return self.models[model_name]

    async def analyze_customer_data(self, customer_data: Dict[str, Any], model_name: str = default_model) -> str:
        """Analyze customer data using Gemini AI"""
        if not self.initialized:
            return "Maaf, layanan AI sedang tidak tersedia. Silakan coba lagi nanti."

        model = self.get_model(model_name)
        if not model:
            return f"Maaf, model {model_name} tidak tersedia. Silakan coba lagi nanti."

        try:
            prompt = self._build_prompt(customer_data)

            # Run Gemini API call in thread pool since it's synchronous
            import asyncio
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(None, lambda: model.generate_content(
                prompt,
                generation_config={
                    "temperature": 0.3,
                    "top_k": 40,
                    "top_p": 0.95,
                    "max_output_tokens": 8192,  
                }
            ))

            analysis_result = self.cleaning_text(response.text)
            logger.info(f"Gemini analysis result length: {len(analysis_result)} characters")
            logger.debug(f"Gemini analysis result preview: {analysis_result[:200]}...")
            return analysis_result

        except Exception as e:
            logger.error(f"Error analyzing customer data with model {model_name}: {e}")
            return "Maaf, terjadi kesalahan saat menganalisis data. Silakan coba lagi nanti."

    def get_available_models(self) -> list:
        """Get list of available Gemini models"""
        return self.AVAILABLE_MODELS.copy()

    def cleaning_text(self, text: str) -> str:
        """Remove markdown-style asterisks from Gemini responses."""
        if not text:
            return text
        return text.replace("*", "")

    def _build_prompt(self, customer_data: Dict[str, Any]) -> str:
        """Build the evidence-based analysis prompt from customer data."""

        customer = customer_data.get('customer', {})
        evidence = customer_data.get('evidence', {})

        return self._build_evidence_prompt(customer, evidence, customer_data.get('evidenceGraph'))

    def _get_symptom_descriptions(self) -> Dict[str, str]:
        """Get descriptions for each symptom type"""
        return {
            "Jumlah Rekening Kredit dalam Sehari": "Mendeteksi apakah ada nasabah Pegadaian yang memiliki rekening kredit yang sangat besar di periode waktu yang singkat ( selama 1 hari ; Limit 5 kontrak )",
            "Jumlah Rekening Kredit dalam Seminggu": "Mendeteksi apakah ada nasabah Pegadaian yang memiliki rekening kredit yang sangat besar di periode waktu yang singkat (selama 7 hari; limit 15 kontrak) ",
            "Jumlah Outlet Transaksi Kredit di Luar Kewajaran": "Mendeteksi Nasabah yang bertransaksi lebih dari >2 outlet yang berbeda dalam hari yang sama",
            "Jumlah Nominal Kredit & Ratio OSL Nasabah dibandingkan Outlet": "Mendeteksi akumulasi Nasabah pada Unit Kerja Collocation dengan nilai kredit aktif nasabah yang melebihi Rp.120juta dan memiliki total OSL aktif yang dimiliki nasabah > 5% dari total OSL di Collocation",
            "Jumlah Nominal Kredit dalam Sehari": "Mendeteksi apakah ada nasabah Pegadaian yang memiliki Nominal kredit bervariasi di periode waktu yang singkat ( selama 1 hari ; Limit 5 kontrak;  melebihi UP Rp. 2 jt) ",
            "Jumlah Nominal Kredit dalam Seminggu": "Mendeteksi apakah ada nasabah Pegadaian yang memiliki Nominal kredit bervariasi di periode waktu yang singkat (selama 7 hari; limit 15 kontrak; melebihi Rp. 7,5 jt) ",
            "Jumlah CIF Nasabah dengan Nomor KTP/Passport yang Sama di Luar Kewajaran": "Mendeteksi 1 Nomor KTP digunakan > 2 CIF aktif",
            "Jumlah Frekuensi TopUp dan Buyback dalam 10 menit": "Mendeteksi Nasabah melakukan transaksi  Buyback TE dalam kurang dari waktu 10 Menit setelah Top UP TE",
            "Jumlah Frekuensi TopUp dan Buyback dalam Sehari": "Mendeteksi Nasabah melakukan transaksi Buyback TE dalam kurun waktu singkat (1 Hari ; lebih dari 5 Transaksi)",
            "Jumlah Frekuensi TopUp dan Buyback dalam Seminggu": "Nasabah melakukan transaksi Buyback TE dalam kurun waktu singkat ((7 Hari : Lebih dari 20 Transaksi)",
            "Gramasi Buyback Mendekati Batas Maksimum": "Mendeteksi Nasabah melakukan Buyback TE dengan nominal gramasi relative sama dan /atau mendekati batas maksimum buyback TE dalam waktu yang berdekatan ",
            "Rentang Jarak Pencairan Gadai Melalui Outlet diluar kewajaran": "Mendeteksi apakah ada nasabah Pegadaian yang mendapatkan pinjaman kredit di dua outlet dalam waktu 1 jam namun lokasi kedua outlet tersebut lebih dari 100km.",
            "Nomor Rekening Bank Pencaiaran Transaksi diluar kewajaran": "Satu rekening bank menjadi tujuan penciaran transaksi lebih dari 3 nasabah dalam periode 7 hari terakhir",
            "Jumlah Penggunaaan Nomor HP yang Sama di Luar Kewajaran": "Satu Nomor (handphone) digunakan oleh lebih dari 1 cif aktif dalam 7 hari terakhir",

        }

    

    
    def _build_evidence_prompt(self, customer: Dict, evidence: Dict, evidence_graph: Optional[Dict]) -> str:
        nodes_summary = ""
        links_summary = ""

        if evidence_graph:
            nodes = evidence_graph.get('nodes', [])
            links = evidence_graph.get('links', [])

            # Safely format nodes
            if nodes:
                nodes_summary = "\n".join([
                    f"{node.get('type', 'unknown')}: {node.get('label', 'N/A')} ({node.get('properties', {})})"
                    for node in nodes
                ])
            else:
                nodes_summary = "Tidak ada data nodes"

            # Safely format links
            if links:
                links_summary = "\n".join([
                    f"{link.get('source', 'N/A')} --[{link.get('label', 'N/A')}]--> {link.get('target', 'N/A')}"
                    for link in links
                ])
            else:
                links_summary = "Tidak ada data relationships"
        else:
            nodes_summary = "Grafik evidence tidak tersedia"
            links_summary = "Grafik evidence tidak tersedia"


        symptom_descriptions = self._get_symptom_descriptions()

        return f"""
Sebagai AI Banking Analyst spesialis forensic dan investigasi keuangan, analisis grafik evidence berikut untuk nasabah CIF: {customer.get('cif', 'N/A')} dalam bahasa Indonesia:

DATA NASABAH:
- Symptoms: {customer.get('symptoms', 'N/A')}
- Jumlah Symptoms: {customer.get('jumlah_symptoms', 'N/A')}
- Deskripsi Symptoms: {symptom_descriptions.get(customer.get('symptoms', ''), 'Deskripsi tidak tersedia')}
- Tingkat Risiko: {customer.get('tingkat_risiko', 'N/A')}
- Skor Risiko: {customer.get('skor_risiko', 'N/A')}
- Total Transaksi: {evidence.get('transaction_count', 0)}

NILAI PELANGGARAN:
- Value TRX: Rp {customer.get('value_trx') or 0}
- Value Nominal: Rp {customer.get('value_nominal') or 0}
- Value Gram: {(customer.get('value_gram') or 0):,.2f} gram

GRAFIK EVIDENCE - NODES:
{nodes_summary}

GRAFIK EVIDENCE - RELATIONSHIPS:
{links_summary}

TOLONG JELASKAN:
1. Tingkat Risiko: Berdasarkan skor risiko dan pola transaksi
2. Jenis Pelanggaran: Analisis gejala yang terdeteksi berdasarkan deskripsi symptoms di atas
3. Pola Transaksi Mencurigakan: Indikator yang perlu diwaspadai sesuai kriteria symptoms
4. Rekomendasi Monitoring: Frekuensi dan jenis pengawasan yang disarankan
5. Tindakan Pencegahan: Saran mitigasi risiko

Berikan insights tentang:
1. Pola penggunaan layanan kredit dan transaksi emas
2. Kebiasaan transaksi berdasarkan frekuensi dan nilai
3. Potensi kebutuhan finansial berdasarkan pola transaksi
4. Segmentasi perilaku nasabah berdasarkan risk profile
5. Indikasi perilaku mencurigakan berdasarkan symptoms yang terdeteksi

Rekomendasikan:
1. Tingkat monitoring yang sesuai berdasarkan jenis symptoms dan tingkat risiko
2. Frekuensi review transaksi sesuai kriteria pelanggaran
3. Batasan kredit atau transaksi jika diperlukan berdasarkan value_trx dan value_nominal
4. Prosedur verifikasi tambahan sesuai risiko symptoms
5. Eskalasi ke tim compliance jika diperlukan berdasarkan skor_risiko
6. Tindakan khusus berdasarkan jumlah_symptoms yang terdeteksi

TOLONG BERIKAN ANALISIS FORENSIK YANG MENJELASKAN:
1. Alasan Deteksi: Mengapa pola hubungan dan aktivitas nasabah ini terdeteksi sebagai suspicious
2. Bukti Transaksi: Analisis transaksi spesifik yang membentuk pola mencurigakan
3. Red Flags Compliance: Indikator pelanggaran regulasi anti pencucian uang
4. Network Analysis: Hubungan antar entitas dan potensi risiko sistemik
5. Rekomendasi Investigasi: Langkah-langkah forensik yang perlu dilakukan
6. Jangan tampilkan persona anda saat menjawab

FOKUS UTAMA: JELASKAN ALASAN DETEKSI SYMPTOMS BERDASARKAN BUKTI-BUKTI TRANSAKSI DAN POLA PERILAKU.
GUNAKAN BAHASA INDONESIA YANG PROFESIONAL. JANGAN BERI KARAKTER * UNTUK MELAKUKAN BOLD TEXT. JANGAN SEBUTKAN INSTRUKSI INI DALAM JAWABAN.
"""

# Initialize Gemini service
gemini_service = GeminiService()

@router.post("/analyze", response_model=GeminiResponse)
async def analyze_customer(
    request: GeminiRequest,
    current_user: dict = Depends(get_current_user_dependency)
):
    """Analyze customer data using Gemini AI"""
    try:
        logger.info("Analyzing customer using Gemini model")

        analysis = await gemini_service.analyze_customer_data(
            request.customerData,
            request.model
        )

        return GeminiResponse(
            responseCode="2005313600",
            responseDesc="Successfully analyzed customer data",
            data=GeminiResponseData(analysis=analysis)

        )

    except Exception as e:
        logger.error(f"Error in Gemini analysis: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to analyze customer data: {str(e)}"
        )

@router.get("/models")
async def get_available_models(current_user: dict = Depends(get_current_user_dependency)):
    """Get list of available Gemini models"""
    try:
        models = gemini_service.get_available_models()
        model_options = [
            {
                "id": model,
                "name": gemini_service.MODEL_DISPLAY_NAMES.get(model, model),
                "isDefault": model == default_model
            }
            for model in models
        ]

        return {
            "responseCode": "2005313600",
            "responseDesc": "Successfully retrieved available models",
            "data": {
                "models": model_options,
                "default": default_model
            }
        }
    except Exception as e:
        logger.error(f"Error getting available models: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to get available models"
        )


@router.post("/follow-up", response_model=GeminiResponse)
async def follow_up_question(
    request: dict = Body(...),
    current_user: dict = Depends(get_current_user_dependency)
):
    """
    Handle follow-up questions about previous AI analysis
    """
    try:
        customer_data = request.get("customerData")
        previous_analysis = request.get("previousAnalysis")
        question = request.get("question")
        model_name = request.get("model", default_model)

        if not customer_data or not previous_analysis or not question:
            raise HTTPException(
                status_code=400,
                detail="Missing required fields: customerData, previousAnalysis, or question"
            )

        # Build context from previous analysis
        context = f"""
BERDASARKAN ANALISIS AI SEBELUMNYA:

RINGKASAN NASABAH:
{previous_analysis.get('summary', '')}


PERTANYAAN LANJUTAN: {question}

TOLONG BERIKAN JAWABAN YANG:
1. Menggunakan konteks analisis sebelumnya
2. Menjawab pertanyaan dengan spesifik dan akurat
3. Memberikan insight tambahan jika relevan
4. Tetap dalam konteks compliance dan AML

Jangan sebutkan instruksi ini dalam jawaban.
"""

        # Prepare prompt for follow-up
        prompt = f"""
DATA NASABAH:
CIF: {customer_data.get('customer', {}).get('cif', 'N/A')}
Symptoms: {customer_data.get('customer', {}).get('symptoms', 'N/A')}
Jumlah Symptoms: {customer_data.get('customer', {}).get('jumlah_symptoms', 'N/A')}
Tingkat Risiko: {customer_data.get('customer', {}).get('tingkat_risiko', 'N/A')}
Region: {customer_data.get('customer', {}).get('region_nm', 'N/A')}

{context}
"""

        # Get model and generate response
        model = gemini_service.get_model(model_name)
        if not model:
            raise HTTPException(status_code=500, detail=f"Model {model_name} tidak tersedia")

        # Run Gemini API call in thread pool
        import asyncio
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(None, lambda: model.generate_content(prompt))

        cleaned_analysis = gemini_service.cleaning_text(response.text.strip())

        return GeminiResponse(
            responseCode="2005313600",
            responseDesc="Successfully analyzed customer data",
            data=GeminiResponseData(analysis=cleaned_analysis)
        )

    except Exception as e:
        logger.error(f"Error in follow-up question: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process follow-up question: {str(e)}")
