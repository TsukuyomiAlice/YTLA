# encode = utf-8

import configparser
import os
from pathlib import Path
from ytla_plan.features.scaffold.modules._type.script import scriptCreateFile as File


_SETTINGS_SECTION = 'settings'
_AVAILABILITY_KEY = 'AVAILABILITY'


def _is_ignored_dir_name(name: str) -> bool:
    return name.startswith('_') or name.startswith('.') or name == '__pycache__'


def _write_settings(settings_path: Path, available: bool) -> None:
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    content = f'[settings]\nAVAILABILITY={"TRUE" if available else "FALSE"}\n'
    settings_path.write_text(content, encoding='utf-8')


def _read_child_availability(child_dir: Path) -> bool:
    settings_path = child_dir / 'utils' / 'settings.ini'
    if not settings_path.is_file():
        return False
    parser = configparser.ConfigParser()
    try:
        with open(settings_path, 'r', encoding='utf-8') as settings_file:
            parser.read_file(settings_file)
    except Exception:
        return False
    if not parser.has_section(_SETTINGS_SECTION) or not parser.has_option(
            _SETTINGS_SECTION, _AVAILABILITY_KEY):
        return False
    return parser.get(_SETTINGS_SECTION, _AVAILABILITY_KEY).strip().upper() == 'TRUE'


def _sync_type_availability(structure_path: Path) -> None:
    type_dir = structure_path / '_type'
    if not type_dir.is_dir():
        return
    has_available_child = False
    for child in structure_path.iterdir():
        if not child.is_dir() or _is_ignored_dir_name(child.name):
            continue
        if _read_child_availability(child):
            has_available_child = True
            break
    _write_settings(type_dir / 'utils' / 'settings.ini', has_available_child)


def generate(target_path, type_name, sub_type_name, is_core=False):
    """
    Generate utils/settings.ini for a module/card subtype and keep the parent
    _type availability summary in sync.

    New subtypes default to AVAILABILITY=TRUE. Existing subtype settings are
    preserved. _type is always derived from its child subtypes.
    :param target_path: Target subtype path
    :param type_name: Type name
    :param sub_type_name: Sub type name
    :param is_core: Is core or feature
    :return: None
    """
    target = Path(target_path)
    utils_dir = target / 'utils'
    File.create_directory_if_not_exists(str(utils_dir))
    File.create_init_file(str(utils_dir / '__init__.py'))

    settings_path = utils_dir / 'settings.ini'
    structure_path = target.parent

    if sub_type_name == '_type':
        has_available_child = False
        for child in structure_path.iterdir():
            if not child.is_dir() or _is_ignored_dir_name(child.name):
                continue
            if _read_child_availability(child):
                has_available_child = True
                break
        _write_settings(settings_path, has_available_child)
    else:
        if not settings_path.exists():
            _write_settings(settings_path, True)
        _sync_type_availability(structure_path)

    print(f"Generated settings at: {settings_path}")
