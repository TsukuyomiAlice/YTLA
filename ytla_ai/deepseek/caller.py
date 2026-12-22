# encode = utf-8
# Please install OpenAI SDK first: `pip3 install openai`

from datetime import datetime, timezone
from openai import OpenAI
from ytla_ai.deepseek import api_key
from ytla_ai.deepseek.audit_bridge import record_direct_api_call

"""
Base information
"""
deepSeek_API_key = api_key.DEEPSEEK_API_KEY_1
base_url = "https://api.deepseek.com"
client = OpenAI(api_key=deepSeek_API_key, base_url=base_url)


def _now_iso():
    return datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def _usage_dict(usage):
    if usage is None:
        return {}
    result = {}
    for source, target in (
        ('prompt_tokens', 'prompt_tokens'),
        ('completion_tokens', 'completion_tokens'),
        ('total_tokens', 'total_tokens'),
        ('prompt_cache_hit_tokens', 'prompt_cache_hit_tokens'),
        ('prompt_cache_miss_tokens', 'prompt_cache_miss_tokens'),
    ):
        value = getattr(usage, source, None)
        if value is not None:
            result[target] = value
    if hasattr(usage, 'model_dump'):
        try:
            dumped = usage.model_dump()
            if isinstance(dumped, dict):
                result.update(dumped)
        except Exception:
            pass
    return result


def chat_caller(messages, model="deepseek-chat", temperature: float = 0.0):
    """
    Call the chat API
    :param messages: the messages to send
    :param model: the model to use. The alternative is "deepseek-reasoner" for using thought chain
    :param temperature: the temperature to use
    :return: the response from the API
    """
    started_at = _now_iso()
    request_payload = {
        'model': model,
        'messages': messages,
        'temperature': temperature,
        'stream': False,
    }
    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            stream=False,
            temperature=temperature
        )
    except Exception as e:
        record_direct_api_call(
            trigger_source='direct_api_ytla_ai',
            model=model,
            messages=messages,
            status='failed',
            error=str(e),
            request_payload=request_payload,
            started_at=started_at,
            ended_at=_now_iso(),
        )
        raise

    try:
        message = response.choices[0].message
        content = getattr(message, 'content', None) or ''
        reasoning = getattr(message, 'reasoning_content', None) or ''
        usage = _usage_dict(getattr(response, 'usage', None))
        record_direct_api_call(
            trigger_source='direct_api_ytla_ai',
            model=model,
            messages=messages,
            final_answer=content,
            reasoning_text=reasoning,
            usage=usage,
            status='completed',
            request_payload=request_payload,
            response_payload={
                'content': content,
                'reasoning_content': reasoning,
                'usage': usage,
            },
            started_at=started_at,
            ended_at=_now_iso(),
        )
        return message
    except Exception:
        raise
