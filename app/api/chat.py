"""Chatbot API proxy endpoints"""
import hashlib
import json
import logging
import os
import re
import uuid
from typing import Any, Dict, List, Optional

import httpx
from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field
from ..models import APIResponse
from ..services.bigquery_service import BigQueryService
from ..services.bigquery_service import clean_dataframe_for_json
    
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["chat"])

# Initialize BigQuery service
bq_service = BigQueryService()

linkbroker = ''
REMOTE_CHAT_API_URL = os.getenv("CHATBOT_API_BASE_URL")
REMOTE_GRAPH_API_URL = os.getenv("GRAPH_API_BASE_URL")
REMOTE_CHAT_API_USERNAME = os.getenv("CHATBOT_API_USERNAME")
REMOTE_CHAT_API_PASSWORD = os.getenv("CHATBOT_API_PASSWORD")
REMOTE_GRAPH_API_USERNAME = os.getenv("GRAPH_API_USERNAME")
REMOTE_GRAPH_API_PASSWORD = os.getenv("GRAPH_API_PASSWORD")
print('graph----',REMOTE_GRAPH_API_URL)
print('gendis----',REMOTE_CHAT_API_URL)
TABLE_ENV = os.getenv("TABLE_ENV")  # Default to 'dev' if not set


def _build_upstream_auth(username: Optional[str], password: Optional[str]) -> Optional[httpx.BasicAuth]:
    """Create Basic auth credentials only when both username and password are provided."""
    if username and password:
        return httpx.BasicAuth(username, password)
    return None


def _build_graph_prompt(cif: str, graph_payload: Any) -> str:
    """Build the prompt requested for the chatbot endpoint from the graph API response."""
    graph_text = json.dumps(graph_payload, ensure_ascii=False, indent=2)
    # Apply SHA-256 hashing
    hex_hash = hashlib.sha256(cif.encode('utf-8')).hexdigest()
    return (
        f"Lakukan analisis CIF {hex_hash} dengan informasi identitas jaringan berikut:\n"
        f"{graph_text}\n"
    )


def _build_chatbot_request_body(prompt_text: str) -> Dict[str, Any]:
    """Build a payload that matches the remote API schema."""
    return {
        "prompt": prompt_text,
        "username": "sidik_app",
        "session_id": "",
        "agent_id": "164d24b9-33e0-4290-8827-062ec714e1e4",
        "include_debug_metadata": False,
        "visual_format": "svg",
    }

def cleaning_text(text: str) -> str:
    """Remove markdown-style asterisks from Gemini responses."""
    if not text:
        return text
    return text.replace("*", "")


def _hash_cif_value(value: Any) -> Any:
    """Hash 10-digit CIF values using SHA-256 hex."""
    if isinstance(value, int) and not isinstance(value, bool) and len(str(value)) == 10:
        return hashlib.sha256(str(value).encode("utf-8")).hexdigest()
    if isinstance(value, str):
        if re.fullmatch(r"\d{10}", value):
            return hashlib.sha256(value.encode("utf-8")).hexdigest()
        if re.fullmatch(r"cif_\d{10}", value, re.IGNORECASE):
            return f"cif_{hashlib.sha256(value.replace('cif_', '', 1).encode('utf-8')).hexdigest()}"
    return value


def _hash_cif_values_in_payload(payload: Any) -> Any:
    """Recursively hash any 10-digit CIF values found inside a payload."""
    if isinstance(payload, dict):
        return {key: _hash_cif_values_in_payload(value) for key, value in payload.items()}
    if isinstance(payload, list):
        return [_hash_cif_values_in_payload(item) for item in payload]
    return _hash_cif_value(payload)


def _remove_id_fields(payload: Any) -> Any:
    """Recursively remove `id` keys from payload dictionaries."""
    if isinstance(payload, dict):
        return {
            key: _remove_id_fields(value)
            for key, value in payload.items()
            if key != "id"
        }
    if isinstance(payload, list):
        return [_remove_id_fields(item) for item in payload]
    return payload


def _decode_hashed_cif(payload: Any, cif: Optional[str]) -> Any:
    """Decode hashed CIF values back to the original 10-digit CIF in text payloads."""
    if not cif:
        return payload

    expected_hash = hashlib.sha256(cif.encode("utf-8")).hexdigest()
    if isinstance(payload, dict):
        return {key: _decode_hashed_cif(value, cif) for key, value in payload.items()}
    if isinstance(payload, list):
        return [_decode_hashed_cif(item, cif) for item in payload]
    if isinstance(payload, str):
        if payload == expected_hash:
            return cif

        plain_hash_pattern = re.compile(r"\b[0-9a-fA-F]{64}\b")
        backtick_hash_pattern = re.compile(r"`([0-9a-fA-F]{64})`")

        def replace_plain_match(match: re.Match[str]) -> str:
            return cif if match.group(0).lower() == expected_hash.lower() else match.group(0)

        def replace_backtick_match(match: re.Match[str]) -> str:
            inner_hash = match.group(1)
            if inner_hash.lower() == expected_hash.lower():
                return cif
            return match.group(0)

        payload = plain_hash_pattern.sub(replace_plain_match, payload)
        return backtick_hash_pattern.sub(replace_backtick_match, payload)
    return payload


def _extract_chatbot_response_payload(upstream_payload: Any, cif: Optional[str] = None) -> Dict[str, Any]:
    """Extract session_id, title, last_modified, and text responses from the chatbot payload."""
    if not isinstance(upstream_payload, dict):
        logger.warning("Upstream chatbot payload is not a dictionary; storing raw payload")
        return {"chatbot_response": upstream_payload}

    session_id = upstream_payload.get("session_id") or upstream_payload.get("sessionId") or ""
    title = upstream_payload.get("title") or upstream_payload.get("name") or ""
    last_modified = upstream_payload.get("last_modified") or upstream_payload.get("lastModified") or None

    raw_response = upstream_payload.get("response") or upstream_payload.get("responses") or []
    extracted_responses: List[Dict[str, Any]] = []
    if isinstance(raw_response, list):
        for item in raw_response:
            if not isinstance(item, dict):
                continue
            if item.get("type") == "text":
                cleaned_content = cleaning_text(item.get("content"))
                decoded_content = _decode_hashed_cif(cleaned_content, cif)
                extracted_responses.append(
                    {
                        # "type": "text",
                        "content": decoded_content,
                        # "metadata": item.get("metadata", {}),
                    }
                )

    return {
        "session_id": session_id,
        "title": title,
        "last_modified": last_modified,
        "response": extracted_responses,
        # "code": upstream_payload.get("code"),
    }


async def _fetch_graph_payload(cif_suspect: str) -> Any:
    """Fetch network graph data from the internal graph API."""
    try:
        auth = _build_upstream_auth(REMOTE_GRAPH_API_USERNAME, REMOTE_GRAPH_API_PASSWORD)
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.get(
                f"{REMOTE_GRAPH_API_URL}/get_network_graph",
                params={"cif_suspect": cif_suspect},
                auth=auth,
            )
            response.raise_for_status()
            payload = response.json()
            payload = _remove_id_fields(payload)
            return _hash_cif_values_in_payload(payload)
    except httpx.TimeoutException as exc:
        logger.error("Network graph upstream request timed out: %s", exc)
        raise HTTPException(status_code=504, detail="Network graph service timed out") from exc
    except httpx.HTTPStatusError as exc:
        logger.error("Network graph upstream request failed: %s", exc)
        detail = exc.response.text or "Network graph service returned an error"
        raise HTTPException(status_code=exc.response.status_code, detail=detail) from exc
    except Exception as exc:  # pragma: no cover - defensive fallback
        logger.error("Unexpected network graph proxy error: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/prompt", response_model=APIResponse, status_code=status.HTTP_200_OK)
async def get_prompt(cif: str = Query(..., description="CIF suspect identifier")) -> APIResponse:
    """Fetch graph data for a CIF, build the prompt, and send it to the chatbot endpoint."""
    try:
        graph_payload = await _fetch_graph_payload(cif)
        prompt_text = _build_graph_prompt(cif, graph_payload)

        auth = _build_upstream_auth(REMOTE_CHAT_API_USERNAME, REMOTE_CHAT_API_PASSWORD)
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{REMOTE_CHAT_API_URL}/query",
                json=_build_chatbot_request_body(prompt_text),
                auth=auth,
            )
            response.raise_for_status()
            upstream_payload = response.json()
            extracted_payload = _extract_chatbot_response_payload(upstream_payload, cif)

            bq_service.insert_chat_prompt_result(
                cif=cif,
                chatbot_response=extracted_payload,
            )
    except httpx.TimeoutException as exc:
        logger.error("Chatbot upstream request timed out: %s", exc)
        raise HTTPException(status_code=504, detail="Chatbot service timed out") from exc
    except httpx.HTTPStatusError as exc:
        logger.error("Chatbot upstream request failed: %s", exc)
        detail = exc.response.text or "Chatbot service returned an error"
        raise HTTPException(status_code=exc.response.status_code, detail=detail) from exc
    except HTTPException:
        raise
    except Exception as exc:  # pragma: no cover - defensive fallback
        logger.error("Unexpected prompt generation error: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return APIResponse(
        responseCode="2005312103",
        responseDesc="Successfully retrieved chatbot prompt",
        data=extracted_payload,
    )

@router.get("/history-prompts", response_model=APIResponse, status_code=status.HTTP_200_OK)
async def get_history_prompts(
    cif: str = Query(..., description="CIF suspect identifier"),
    session_id: Optional[str] = Query(None, description="Optional session ID to filter historical prompts")
    ) -> APIResponse:
    """Fetch historical chat prompts and responses for a CIF."""
    df = bq_service.get_chat_prompt_result(cif=cif)
    history_data = df.to_dict(orient="records")

    decoded_history = []
    for record in history_data:
        chatbot_response = record.get("chatbot_response")
        record["chatbot_response"] = _decode_hashed_cif(chatbot_response, cif)
        decoded_history.append(record)

    return APIResponse(
        responseCode="2005312203",
        responseDesc="Successfully retrieved chat history prompts",
        data=decoded_history,
    )
