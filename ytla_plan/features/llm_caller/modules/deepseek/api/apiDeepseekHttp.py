"""
DeepSeek HTTP API caller implementation using requests library.
This module provides direct HTTP-based interaction with DeepSeek API.
"""

import requests
import json
from datetime import datetime, timezone
from ytla_ai.deepseek import api_key
from ytla_ai.deepseek.audit_bridge import record_direct_api_call
from ..const.constDeepseekConfig import (
    BASE_URL,
    DEFAULT_MODEL,
    DEFAULT_TEMPERATURE,
    DEFAULT_MAX_TOKENS
)


def _now_iso():
    return datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def chat_http(messages, model=None, temperature=None, max_tokens=None, **kwargs):
    """
    Send a chat completion request to DeepSeek API using HTTP POST.

    Args:
        messages (list): List of message objects with 'role' and 'content' keys.
        model (str, optional): Model identifier to use. Defaults to None, uses DEFAULT_MODEL.
        temperature (float, optional): Sampling temperature. Defaults to None, uses DEFAULT_TEMPERATURE.
        max_tokens (int, optional): Maximum tokens in response. Defaults to None, uses DEFAULT_MAX_TOKENS.
        **kwargs: Additional keyword arguments passed to the API (top_p, frequency_penalty, presence_penalty, etc.)

    Returns:
        str: The model's response message content.

    Raises:
        requests.exceptions.RequestException: If there's an error with the HTTP request.
        KeyError: If the response structure is unexpected or missing expected keys.
        ValueError: If required parameters are missing or invalid.
    """
    if not messages:
        raise ValueError("Messages list cannot be empty")

    started_at = _now_iso()
    url = f"{BASE_URL}/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {api_key.DEEPSEEK_API_KEY_1}",
        "Content-Type": "application/json"
    }
    
    selected_model = model or DEFAULT_MODEL
    payload = {
        "model": selected_model,
        "messages": messages,
        "temperature": temperature if temperature is not None else DEFAULT_TEMPERATURE,
        "max_tokens": max_tokens if max_tokens is not None else DEFAULT_MAX_TOKENS,
        "stream": False
    }

    if "top_p" in kwargs:
        payload["top_p"] = kwargs["top_p"]
    if "frequency_penalty" in kwargs:
        payload["frequency_penalty"] = kwargs["frequency_penalty"]
    if "presence_penalty" in kwargs:
        payload["presence_penalty"] = kwargs["presence_penalty"]

    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        response_json = response.json()
        message = response_json["choices"][0]["message"]
        content = message["content"]
    except requests.exceptions.RequestException as e:
        record_direct_api_call(
            trigger_source='direct_api_http',
            model=selected_model,
            messages=messages,
            status='failed',
            error=f'HTTP request failed: {str(e)}',
            request_payload=payload,
            started_at=started_at,
            ended_at=_now_iso(),
        )
        raise requests.exceptions.RequestException(f"HTTP request failed: {str(e)}")
    except KeyError as e:
        record_direct_api_call(
            trigger_source='direct_api_http',
            model=selected_model,
            messages=messages,
            status='failed',
            error=f'Unexpected response structure, missing key: {str(e)}',
            request_payload=payload,
            started_at=started_at,
            ended_at=_now_iso(),
        )
        raise KeyError(f"Unexpected response structure, missing key: {str(e)}")

    record_direct_api_call(
        trigger_source='direct_api_http',
        model=selected_model,
        messages=messages,
        final_answer=content,
        reasoning_text=message.get('reasoning_content') or '',
        usage=response_json.get('usage') or {},
        status='completed',
        request_payload=payload,
        response_payload=response_json,
        started_at=started_at,
        ended_at=_now_iso(),
    )
    return content
