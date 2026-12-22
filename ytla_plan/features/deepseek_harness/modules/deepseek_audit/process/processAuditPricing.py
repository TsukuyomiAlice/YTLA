# coding=utf-8
"""Regional token pricing and cost estimation for DeepSeek Audit.

Prices are stored per 1,000,000 tokens and kept as estimates. The default table
lives in ``constDeepseekAudit.DEFAULT_PRICE_CONFIG``; an optional JSON override
can be placed at:

    {DATA_SOURCE_PATH}/deepseek_harness/deepseek_audit/prices.json

Each run stores a snapshot of the prices, exchange rate, and currency used at
recording time so later price changes never rewrite historical costs.
"""

import copy
import json
import os
from pathlib import Path

from ytla_plan import config as ytla_config

from ..const import constDeepseekAudit as const


def audit_data_dir(data_source_path: str | None = None) -> Path:
    base = data_source_path or ytla_config.DATA_SOURCE_PATH
    return Path(base).joinpath(*const.AUDIT_DIR_RELATIVE)


def price_config_path(data_source_path: str | None = None) -> Path:
    return audit_data_dir(data_source_path) / const.PRICES_FILENAME


def _deep_merge(base: dict, override: dict) -> dict:
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def load_price_config(data_source_path: str | None = None) -> dict:
    config = copy.deepcopy(const.DEFAULT_PRICE_CONFIG)
    path = price_config_path(data_source_path)
    try:
        if path.is_file():
            raw = json.loads(path.read_text(encoding='utf-8'))
            if isinstance(raw, dict):
                config = _deep_merge(config, raw)
    except (OSError, ValueError):
        # A broken override must never prevent audit recording; callers can see
        # the default snapshot/source in the returned config.
        pass
    if not isinstance(config.get('regions'), dict) or not config.get('regions'):
        config = copy.deepcopy(const.DEFAULT_PRICE_CONFIG)
    return config


def _normalize_model_name(model: str | None) -> str:
    return (model or '').strip().lower()


def _resolve_model_prices(region_config: dict, model: str | None) -> tuple[str, dict]:
    models = region_config.get('models') if isinstance(region_config.get('models'), dict) else {}
    normalized = _normalize_model_name(model)
    if normalized and normalized in models:
        return normalized, models[normalized]
    if normalized:
        for key, prices in models.items():
            if normalized == key.lower() or normalized.startswith(key.lower()):
                return key, prices
        if 'reasoner' in normalized and 'deepseek-reasoner' in models:
            return 'deepseek-reasoner', models['deepseek-reasoner']
        if 'chat' in normalized and 'deepseek-chat' in models:
            return 'deepseek-chat', models['deepseek-chat']
        if 'flash' in normalized and 'deepseek-flash' in models:
            return 'deepseek-flash', models['deepseek-flash']
    fallback = region_config.get('fallback_model') or next(iter(models.keys()), 'deepseek-chat')
    prices = models.get(fallback) or {
        'cache_hit': 0.0,
        'cache_miss': 0.0,
        'output': 0.0,
        'cache_write': 0.0,
    }
    return fallback, prices


def resolve_region(config: dict, region: str | None = None) -> tuple[str, dict]:
    regions = config.get('regions') or {}
    requested = (region or config.get('default_region') or const.DEFAULT_REGION).strip().lower()
    if requested in regions:
        return requested, regions[requested]
    default_region = str(config.get('default_region') or const.DEFAULT_REGION)
    if default_region in regions:
        return default_region, regions[default_region]
    key = next(iter(regions.keys()))
    return key, regions[key]


def _num(value, default: float = 0.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if number >= 0 else default


def estimate_usage_cost(
    usage: dict | None,
    model: str | None,
    *,
    region: str | None = None,
    config: dict | None = None,
    data_source_path: str | None = None,
) -> dict:
    """Return a cost bundle and price snapshot for one run or step."""
    price_config = config if isinstance(config, dict) else load_price_config(data_source_path)
    region_key, region_config = resolve_region(price_config, region)
    matched_model, prices = _resolve_model_prices(region_config, model)
    currency = str(region_config.get('currency') or 'CNY').upper()
    rates = price_config.get('exchange_rates_to_cny') or const.DEFAULT_EXCHANGE_RATES_TO_CNY
    exchange_rate = _num(rates.get(currency), 1.0 if currency == 'CNY' else 0.0)
    if currency == 'CNY':
        exchange_rate = 1.0

    usage = usage if isinstance(usage, dict) else {}
    tokens = {
        'cache_hit': int(_num(usage.get('cache_read_tokens', usage.get('cacheReadTokens', 0)))),
        'cache_miss': int(_num(usage.get('input_tokens', usage.get('inputTokens', usage.get('uncached_input_tokens', 0))))),
        'output': int(_num(usage.get('output_tokens', usage.get('outputTokens', 0)))),
        'cache_write': int(_num(usage.get('cache_write_tokens', usage.get('cacheWriteTokens', 0)))),
    }
    unit_prices = {
        'cache_hit': _num(prices.get('cache_hit', 0.0)),
        'cache_miss': _num(prices.get('cache_miss', prices.get('input', 0.0))),
        'output': _num(prices.get('output', 0.0)),
        'cache_write': _num(prices.get('cache_write', 0.0)),
    }
    categories = {}
    total_original = 0.0
    for key in ('cache_hit', 'cache_miss', 'output', 'cache_write'):
        cost_original = tokens[key] * unit_prices[key] / 1_000_000.0
        categories[key] = {
            'tokens': tokens[key],
            'unit_price_per_million': unit_prices[key],
            'cost_original': round(cost_original, 8),
            'cost_cny': round(cost_original * exchange_rate, 8),
        }
        total_original += cost_original
    total_cny = total_original * exchange_rate
    snapshot = {
        'estimated': True,
        'region': region_key,
        'region_label': region_config.get('label'),
        'model': matched_model,
        'requested_model': model,
        'currency': currency,
        'exchange_rate_to_cny': exchange_rate,
        'unit_prices_per_million': unit_prices,
        'display_currency': str(price_config.get('display_currency') or const.DEFAULT_DISPLAY_CURRENCY).upper(),
        'prices_source': 'config_override' if price_config_path(data_source_path).is_file() else 'builtin_default',
    }
    return {
        'region': region_key,
        'model': matched_model,
        'currency': currency,
        'exchange_rate_to_cny': exchange_rate,
        'tokens': tokens,
        'categories': categories,
        'cost_original': round(total_original, 8),
        'cost_cny': round(total_cny, 8),
        'price_snapshot': snapshot,
    }


def public_pricing_summary(data_source_path: str | None = None) -> dict:
    config = load_price_config(data_source_path)
    regions = []
    for key, region in (config.get('regions') or {}).items():
        if not isinstance(region, dict):
            continue
        models = []
        for model_name, prices in (region.get('models') or {}).items():
            if not isinstance(prices, dict):
                continue
            models.append({
                'model': model_name,
                'cache_hit': _num(prices.get('cache_hit', 0.0)),
                'cache_miss': _num(prices.get('cache_miss', 0.0)),
                'output': _num(prices.get('output', 0.0)),
                'cache_write': _num(prices.get('cache_write', 0.0)),
            })
        regions.append({
            'region': key,
            'label': region.get('label') or key,
            'currency': region.get('currency'),
            'models': models,
        })
    return {
        'default_region': config.get('default_region'),
        'display_currency': str(config.get('display_currency') or 'CNY').upper(),
        'exchange_rates_to_cny': config.get('exchange_rates_to_cny') or {},
        'regions': regions,
        'override_path': str(price_config_path(data_source_path)),
        'override_exists': price_config_path(data_source_path).is_file(),
        'estimated': True,
    }
