# encoding = utf-8

import os
import tempfile
import unittest
from pathlib import Path

from core.classic.frame._type.func import utilConfigs
utilConfigs.log_folder_path = tempfile.mkdtemp(prefix='ytla_test_logs_')

from core.classic.modules.module.func import subtypeDiscovery


def _make_subtype(features_root: Path, module_type: str, subtype: str,
                  availability: str | None = 'TRUE',
                  package: bool = True) -> Path:
    subtype_dir = features_root / module_type / 'modules' / subtype
    subtype_dir.mkdir(parents=True, exist_ok=True)
    if package:
        (subtype_dir / '__init__.py').write_text('', encoding='utf-8')
    if availability is not None:
        utils_dir = subtype_dir / 'utils'
        utils_dir.mkdir(parents=True, exist_ok=True)
        (utils_dir / 'settings.ini').write_text(
            f'[settings]\nAVAILABILITY={availability}\n',
            encoding='utf-8'
        )
    return subtype_dir


class TestSubtypeDiscovery(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.features_root = Path(self._tmp.name) / 'features'
        self.features_root.mkdir(parents=True, exist_ok=True)
        subtypeDiscovery.reset_subtype_cache()

    def tearDown(self):
        subtypeDiscovery.reset_subtype_cache()
        self._tmp.cleanup()

    def test_discovers_available_and_unavailable_feature_subtypes(self):
        _make_subtype(self.features_root, 'demo', 'alpha', 'TRUE')
        _make_subtype(self.features_root, 'demo', 'beta', 'FALSE')
        _make_subtype(self.features_root, 'demo', '_type', 'TRUE')

        discovered = subtypeDiscovery.discover_module_subtypes(self.features_root)

        self.assertIn(('demo', 'alpha'), discovered)
        self.assertTrue(discovered[('demo', 'alpha')]['availability'])
        self.assertIn(('demo', 'beta'), discovered)
        self.assertFalse(discovered[('demo', 'beta')]['availability'])
        self.assertNotIn(('demo', '_type'), discovered)
        self.assertEqual(
            subtypeDiscovery.get_available_module_subtypes(self.features_root),
            {('demo', 'alpha')}
        )
        self.assertTrue(
            subtypeDiscovery.is_module_subtype_addable('demo', 'alpha', self.features_root)
        )
        self.assertFalse(
            subtypeDiscovery.is_module_subtype_addable('demo', 'beta', self.features_root)
        )
        self.assertFalse(
            subtypeDiscovery.is_module_subtype_addable('demo', '_type', self.features_root)
        )

    def test_same_subtype_in_different_types_is_allowed(self):
        _make_subtype(self.features_root, 'type_one', 'shared', 'TRUE')
        _make_subtype(self.features_root, 'type_two', 'shared', 'TRUE')

        available = subtypeDiscovery.get_available_module_subtypes(self.features_root)

        self.assertEqual(available, {('type_one', 'shared'), ('type_two', 'shared')})

    def test_ignores_underscore_hidden_pycache_and_non_packages(self):
        _make_subtype(self.features_root, 'demo', 'alpha', 'TRUE')
        _make_subtype(self.features_root, 'demo', '__pycache__', 'TRUE')
        _make_subtype(self.features_root, 'demo', '_ignored', 'TRUE')
        _make_subtype(self.features_root, 'demo', '.hidden', 'TRUE')
        _make_subtype(self.features_root, 'demo', 'unfinished', 'TRUE', package=False)

        discovered = subtypeDiscovery.discover_module_subtypes(self.features_root)

        self.assertEqual(list(discovered.keys()), [('demo', 'alpha')])

    def test_missing_settings_is_unavailable(self):
        _make_subtype(self.features_root, 'demo', 'no_settings', None)

        discovered = subtypeDiscovery.discover_module_subtypes(self.features_root)

        self.assertFalse(discovered[('demo', 'no_settings')]['availability'])

    def test_invalid_subtype_name_raises_clear_error(self):
        _make_subtype(self.features_root, 'demo', 'bad-name', 'TRUE')

        with self.assertRaises(subtypeDiscovery.SubtypeDiscoveryError) as context:
            subtypeDiscovery.scan_module_subtypes(self.features_root)

        self.assertIn('bad-name', str(context.exception))

    def test_invalid_feature_name_raises_clear_error(self):
        _make_subtype(self.features_root, 'bad-feature', 'alpha', 'TRUE')

        with self.assertRaises(subtypeDiscovery.SubtypeDiscoveryError):
            subtypeDiscovery.scan_module_subtypes(self.features_root)

    def test_duplicate_type_subtype_pair_raises_clear_error(self):
        second_root = Path(self._tmp.name) / 'features_two'
        second_root.mkdir(parents=True, exist_ok=True)
        _make_subtype(self.features_root, 'demo', 'alpha', 'TRUE')
        _make_subtype(second_root, 'demo', 'alpha', 'TRUE')

        with self.assertRaises(subtypeDiscovery.SubtypeDiscoveryError):
            subtypeDiscovery.scan_module_subtypes([self.features_root, second_root])

    def test_result_is_cached_until_reset_or_refresh(self):
        _make_subtype(self.features_root, 'demo', 'alpha', 'TRUE')
        first = subtypeDiscovery.discover_module_subtypes(self.features_root)
        self.assertIn(('demo', 'alpha'), first)

        # Add a new feature module after the first scan.
        _make_subtype(self.features_root, 'demo', 'beta', 'TRUE')
        cached = subtypeDiscovery.discover_module_subtypes(self.features_root)
        self.assertNotIn(('demo', 'beta'), cached)

        refreshed = subtypeDiscovery.discover_module_subtypes(self.features_root, refresh=True)
        self.assertIn(('demo', 'beta'), refreshed)

        _make_subtype(self.features_root, 'demo', 'gamma', 'TRUE')
        subtypeDiscovery.reset_subtype_cache()
        rediscovered = subtypeDiscovery.discover_module_subtypes(self.features_root)
        self.assertIn(('demo', 'gamma'), rediscovered)

    def test_repo_settings_match_current_valid_subtypes(self):
        subtypeDiscovery.reset_subtype_cache()
        available = subtypeDiscovery.get_available_module_subtypes()

        self.assertIn(('dsh_lab', 'lab_notes'), available)
        self.assertIn(('deepseek_harness', 'harness_board'), available)
        self.assertIn(('data_power', 'data_manager'), available)
        self.assertNotIn(('data_power', 'data_analyzer'), available)
        self.assertNotIn(('scaffold', 'general_classic'), available)
        self.assertFalse(any(subtype == '_type' for _, subtype in available))
        self.assertFalse(
            subtypeDiscovery.is_module_subtype_addable('dsh_lab', '_type')
        )


if __name__ == '__main__':
    unittest.main()
