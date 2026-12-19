# encode = utf-8
"""
Read-only discovery for backend module subtypes.

The backend directory layout is the source of truth:

    ytla_plan/features/<module_type>/modules/<module_subtype>/

Each discovered subtype must be a real Python package (contains ``__init__.py``)
and carries its availability in ``utils/settings.ini``:

    [settings]
    AVAILABILITY=TRUE

Directories starting with ``_`` (including ``_type``), hidden directories, and
``__pycache__`` are ignored. The scan result is cached per process until
``reset_subtype_cache`` is called or ``refresh=True`` is requested.
"""

import configparser
import os
import re

from ytla_plan import config
from core.classic.frame._type.func.loggerConfig import process_warning_logger


_NAME_PATTERN = re.compile(r'^[A-Za-z][A-Za-z0-9_]*$')
_SETTINGS_SECTION = 'settings'
_AVAILABILITY_KEY = 'AVAILABILITY'

# Cache key: tuple of absolute feature root paths -> discovered subtype mapping
_subtype_cache = {}


class SubtypeDiscoveryError(ValueError):
    """Raised when the discovered module subtype layout is invalid."""


def reset_subtype_cache():
    """Clear the in-process discovery cache (primarily for tests)."""
    _subtype_cache.clear()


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
        raise SubtypeDiscoveryError(
            f'非法的 {kind} 名称 "{name}"（路径: {path}），'
            '名称必须以字母开头，且只能包含字母、数字和下划线'
        )


def _read_availability(module_dir: str, module_type: str, module_subtype: str) -> bool:
    settings_path = os.path.join(module_dir, 'utils', 'settings.ini')
    if not os.path.isfile(settings_path):
        process_warning_logger.warning(
            '缺少模块 subtype 配置文件: %s/%s (%s)，按 AVAILABILITY=FALSE 处理',
            module_type, module_subtype, settings_path
        )
        return False

    parser = configparser.ConfigParser()
    try:
        with open(settings_path, 'r', encoding='utf-8') as settings_file:
            parser.read_file(settings_file)
    except Exception as exc:
        process_warning_logger.warning(
            '无法读取模块 subtype 配置文件: %s/%s (%s): %s，按 AVAILABILITY=FALSE 处理',
            module_type, module_subtype, settings_path, exc
        )
        return False

    if not parser.has_section(_SETTINGS_SECTION) or not parser.has_option(
            _SETTINGS_SECTION, _AVAILABILITY_KEY):
        process_warning_logger.warning(
            '模块 subtype 配置缺少 [settings] AVAILABILITY: %s/%s (%s)，按 AVAILABILITY=FALSE 处理',
            module_type, module_subtype, settings_path
        )
        return False

    raw_value = parser.get(_SETTINGS_SECTION, _AVAILABILITY_KEY).strip().upper()
    if raw_value == 'TRUE':
        return True
    if raw_value == 'FALSE':
        return False

    process_warning_logger.warning(
        '模块 subtype 配置 AVAILABILITY 值无效: %s/%s (%s): %s，按 AVAILABILITY=FALSE 处理',
        module_type, module_subtype, settings_path, raw_value
    )
    return False


def scan_module_subtypes(features_roots=None):
    """
    Scan feature roots and return discovered module subtypes without caching.

    Returns a mapping keyed by ``(module_type, module_subtype)``. Each value is a
    dictionary containing ``module_type``, ``module_subtype``, ``path``, and
    ``availability``. ``_type`` and other underscore-prefixed directories are
    never included.
    """
    roots = _normalize_features_roots(features_roots)
    discovered = {}

    for features_root in roots:
        if not os.path.isdir(features_root):
            continue

        for feature_name in sorted(os.listdir(features_root)):
            if _is_ignored_dir_name(feature_name):
                continue
            feature_path = os.path.join(features_root, feature_name)
            if not os.path.isdir(feature_path):
                continue

            modules_root = os.path.join(feature_path, 'modules')
            if not os.path.isdir(modules_root):
                continue

            _validate_identifier(feature_name, feature_path, 'module_type')

            for subtype_name in sorted(os.listdir(modules_root)):
                if _is_ignored_dir_name(subtype_name):
                    continue
                subtype_path = os.path.join(modules_root, subtype_name)
                if not os.path.isdir(subtype_path):
                    continue

                # Ignore unfinished scaffold directories that are not yet packages.
                if not os.path.isfile(os.path.join(subtype_path, '__init__.py')):
                    continue

                _validate_identifier(subtype_name, subtype_path, 'module_subtype')

                key = (feature_name, subtype_name)
                if key in discovered:
                    raise SubtypeDiscoveryError(
                        f'重复的模块 subtype: {feature_name}/{subtype_name} '
                        f'({discovered[key]["path"]} 与 {subtype_path})'
                    )

                discovered[key] = {
                    'module_type': feature_name,
                    'module_subtype': subtype_name,
                    'path': subtype_path,
                    'availability': _read_availability(
                        subtype_path, feature_name, subtype_name
                    ),
                }

    return discovered


def discover_module_subtypes(features_roots=None, refresh=False):
    """
    Return discovered module subtypes, caching the result per process.

    :param features_roots: Optional feature root path or sequence of paths.
                           Defaults to ``ytla_plan/features``.
    :param refresh: If True, rescan and replace the cached result.
    """
    roots = _normalize_features_roots(features_roots)
    if refresh or roots not in _subtype_cache:
        _subtype_cache[roots] = scan_module_subtypes(roots)
    return dict(_subtype_cache[roots])


def get_module_subtype_info(module_type, module_subtype, features_roots=None):
    """Return discovered metadata for a ``(module_type, module_subtype)`` pair."""
    if not module_type or not module_subtype:
        return None
    discovered = discover_module_subtypes(features_roots)
    return discovered.get((module_type, module_subtype))


def is_module_subtype_addable(module_type, module_subtype, features_roots=None):
    """Whether a module subtype may be added via ``add_module``."""
    if module_subtype == '_type':
        return False
    info = get_module_subtype_info(module_type, module_subtype, features_roots)
    return bool(info and info['availability'])


def get_available_module_subtypes(features_roots=None):
    """Return the set of addable ``(module_type, module_subtype)`` pairs."""
    discovered = discover_module_subtypes(features_roots)
    return {
        key for key, info in discovered.items()
        if info['availability'] and key[1] != '_type'
    }
