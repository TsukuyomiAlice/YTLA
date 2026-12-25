# coding=utf-8
"""Read-only discovery for Kanban scope initialization.

Kanban scope is chosen once from global backend layout, not from the Plan the
board instance lives in:

    features/<module_type>/modules/<module_sub_type>/  -> module type-subtypes
    features/<card_type>/cards/<card_sub_type>/        -> card type-subtypes

Each subtype carries ``utils/settings.ini`` with ``[settings] AVAILABILITY=``.
Card discovery mirrors the existing module subtype discovery but is read-only.
"""

import configparser
import os
import re

from ytla_plan import config
from core.classic.frame._type.func.loggerConfig import process_warning_logger
from core.classic.modules.module.func import subtypeDiscovery
from ..const import constKanban as const


_NAME_PATTERN = re.compile(r'^[A-Za-z][A-Za-z0-9_]*$')
_SETTINGS_SECTION = 'settings'
_AVAILABILITY_KEY = 'AVAILABILITY'

# Cache key: tuple of absolute feature root paths
_module_cache = {}
_card_cache = {}


class KanbanDiscoveryError(ValueError):
    """Raised when the discovered subtype layout is invalid."""


def reset_discovery_cache():
    """Clear process-local discovery caches (primarily for tests)."""
    _module_cache.clear()
    _card_cache.clear()
    subtypeDiscovery.reset_subtype_cache()


def _default_features_roots():
    return [os.path.join(config.BACKEND_FOLDER, 'features')]


def _normalize_features_roots(features_roots=None):
    if features_roots is None:
        roots = _default_features_roots()
    elif isinstance(features_roots, (str, os.PathLike)):
        roots = [features_roots]
    else:
        roots = list(features_roots)
    return tuple(os.path.abspath(str(root)) for root in roots)


def _is_ignored_dir_name(name: str) -> bool:
    return name.startswith('_') or name.startswith('.') or name == '__pycache__'


def _validate_identifier(name: str, path: str, kind: str) -> None:
    if not _NAME_PATTERN.match(name):
        raise KanbanDiscoveryError(
            f'非法的 {kind} 名称 "{name}"（路径: {path}），'
            '名称必须以字母开头，且只能包含字母、数字和下划线'
        )


def _read_availability(subtype_dir: str, card_type: str, card_sub_type: str) -> bool:
    settings_path = os.path.join(subtype_dir, 'utils', 'settings.ini')
    if not os.path.isfile(settings_path):
        process_warning_logger.warning(
            '缺少 card subtype 配置文件: %s/%s (%s)，按 AVAILABILITY=FALSE 处理',
            card_type, card_sub_type, settings_path
        )
        return False

    parser = configparser.ConfigParser()
    try:
        with open(settings_path, 'r', encoding='utf-8') as settings_file:
            parser.read_file(settings_file)
    except Exception as exc:
        process_warning_logger.warning(
            '无法读取 card subtype 配置文件: %s/%s (%s): %s，按 AVAILABILITY=FALSE 处理',
            card_type, card_sub_type, settings_path, exc
        )
        return False

    if not parser.has_section(_SETTINGS_SECTION) or not parser.has_option(
            _SETTINGS_SECTION, _AVAILABILITY_KEY):
        process_warning_logger.warning(
            'card subtype 配置缺少 [settings] AVAILABILITY: %s/%s (%s)，按 AVAILABILITY=FALSE 处理',
            card_type, card_sub_type, settings_path
        )
        return False

    raw_value = parser.get(_SETTINGS_SECTION, _AVAILABILITY_KEY).strip().upper()
    if raw_value == 'TRUE':
        return True
    if raw_value == 'FALSE':
        return False

    process_warning_logger.warning(
        'card subtype 配置 AVAILABILITY 值无效: %s/%s (%s): %s，按 AVAILABILITY=FALSE 处理',
        card_type, card_sub_type, settings_path, raw_value
    )
    return False


def scan_card_subtypes(features_roots=None):
    """Scan feature roots and return discovered card subtypes without caching.

    Returns a mapping keyed by ``(card_type, card_sub_type)``. Each value
    contains ``card_type``, ``card_sub_type``, ``path`` and ``availability``.
    ``_type`` and other underscore-prefixed directories are never included.
    """
    roots = _normalize_features_roots(features_roots)
    discovered = {}

    for features_root in roots:
        if not os.path.isdir(features_root):
            continue

        for card_type_name in sorted(os.listdir(features_root)):
            if _is_ignored_dir_name(card_type_name):
                continue
            feature_path = os.path.join(features_root, card_type_name)
            if not os.path.isdir(feature_path):
                continue

            cards_root = os.path.join(feature_path, 'cards')
            if not os.path.isdir(cards_root):
                continue

            _validate_identifier(card_type_name, feature_path, 'card_type')

            for subtype_name in sorted(os.listdir(cards_root)):
                if _is_ignored_dir_name(subtype_name):
                    continue
                subtype_path = os.path.join(cards_root, subtype_name)
                if not os.path.isdir(subtype_path):
                    continue
                if not os.path.isfile(os.path.join(subtype_path, '__init__.py')):
                    continue

                _validate_identifier(subtype_name, subtype_path, 'card_sub_type')

                key = (card_type_name, subtype_name)
                if key in discovered:
                    raise KanbanDiscoveryError(
                        f'重复的 card subtype: {card_type_name}/{subtype_name} '
                        f'({discovered[key]["path"]} 与 {subtype_path})'
                    )

                discovered[key] = {
                    'card_type': card_type_name,
                    'card_sub_type': subtype_name,
                    'path': subtype_path,
                    'availability': _read_availability(
                        subtype_path, card_type_name, subtype_name
                    ),
                }

    return discovered


def discover_module_subtypes(features_roots=None, refresh=False):
    roots = _normalize_features_roots(features_roots)
    if refresh or roots not in _module_cache:
        _module_cache[roots] = subtypeDiscovery.scan_module_subtypes(roots)
    return dict(_module_cache[roots])


def discover_card_subtypes(features_roots=None, refresh=False):
    roots = _normalize_features_roots(features_roots)
    if refresh or roots not in _card_cache:
        _card_cache[roots] = scan_card_subtypes(roots)
    return dict(_card_cache[roots])


def get_kanban_options(features_roots=None, refresh=False) -> dict:
    """Return discovery options for the initialization wizard / settings."""
    module_subtypes = discover_module_subtypes(features_roots, refresh=refresh)
    card_subtypes = discover_card_subtypes(features_roots, refresh=refresh)

    features_map: dict[str, list[str]] = {}
    module_subtype_list = []
    for (module_type, module_sub_type), info in sorted(module_subtypes.items()):
        if not info.get('availability'):
            continue
        module_subtype_list.append({
            'module_type': module_type,
            'module_sub_type': module_sub_type,
            'label': f'{module_type}/{module_sub_type}',
        })
        features_map.setdefault(module_type, []).append(module_sub_type)

    card_types_map: dict[str, list[str]] = {}
    card_subtype_list = []
    for (card_type, card_sub_type), info in sorted(card_subtypes.items()):
        if not info.get('availability'):
            continue
        card_subtype_list.append({
            'card_type': card_type,
            'card_sub_type': card_sub_type,
            'label': f'{card_type}/{card_sub_type}',
        })
        card_types_map.setdefault(card_type, []).append(card_sub_type)

    features = [
        {
            'key': name,
            'title': name,
            'module_subtypes': subtypes,
        }
        for name, subtypes in sorted(features_map.items())
    ]
    card_types = [
        {
            'key': name,
            'title': name,
            'subtypes': subtypes,
        }
        for name, subtypes in sorted(card_types_map.items())
    ]

    return {
        'scope_types': const.SCOPE_TYPES,
        'features': features,
        'module_subtypes': module_subtype_list,
        'card_types': card_types,
        'card_subtypes': card_subtype_list,
        'providers': const.DEFAULT_PROVIDERS,
        'instance_types': const.INSTANCE_TYPES,
        'trigger_modes': const.TRIGGER_MODES,
        'lanes': const.LANES,
        'kinds': const.KINDS,
        'priorities': [
            {'key': p['key'], 'title': p['title']} for p in const.PRIORITIES
        ],
        'generated_at': _now(),
    }


def _now() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def validate_scope(scope_type, scope_feature='', scope_subtype='',
                   features_roots=None, refresh=False) -> dict:
    """Validate a scope selection and return normalized scope fields."""
    if not isinstance(scope_type, str) or scope_type not in const.SCOPE_KEYS:
        raise KanbanDiscoveryError(
            '范围必须是 ' + ', '.join(const.SCOPE_KEYS) + ' 之一'
        )

    feature = (scope_feature or '').strip() if isinstance(scope_feature, str) else ''
    subtype = (scope_subtype or '').strip() if isinstance(scope_subtype, str) else ''

    module_subtypes = discover_module_subtypes(features_roots, refresh=refresh)
    card_subtypes = discover_card_subtypes(features_roots, refresh=refresh)

    available_features = sorted({
        module_type
        for (module_type, _), info in module_subtypes.items()
        if info.get('availability')
    })
    available_card_types = sorted({
        card_type
        for (card_type, _), info in card_subtypes.items()
        if info.get('availability')
    })

    if scope_type == 'generic':
        feature = ''
        subtype = ''
        display = '通用'
    elif scope_type == 'feature':
        if feature not in available_features:
            raise KanbanDiscoveryError(f'无效或不可用的 feature: {feature or "（空）"}')
        subtype = ''
        display = f'feature: {feature}'
    elif scope_type == 'module_subtype':
        info = module_subtypes.get((feature, subtype))
        if not info or not info.get('availability'):
            raise KanbanDiscoveryError(
                f'无效或不可用的 module type-subtype: {feature or "（空）"}/{subtype or "（空）"}'
            )
        display = f'module: {feature}/{subtype}'
    elif scope_type == 'card_type':
        if feature not in available_card_types:
            raise KanbanDiscoveryError(f'无效或不可用的 card_type: {feature or "（空）"}')
        subtype = ''
        display = f'card_type: {feature}'
    else:  # card_subtype
        info = card_subtypes.get((feature, subtype))
        if not info or not info.get('availability'):
            raise KanbanDiscoveryError(
                f'无效或不可用的 card type-subtype: {feature or "（空）"}/{subtype or "（空）"}'
            )
        display = f'card: {feature}/{subtype}'

    return {
        'scope_type': scope_type,
        'scope_feature': feature,
        'scope_subtype': subtype,
        'scope_display': display,
    }
