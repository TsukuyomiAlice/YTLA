# encoding = utf-8

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ytla_plan import config
from ytla_plan.features.scaffold.modules.backend_python_flask.process.processGenerateStructure import (
    generate_python_structure,
)


class TestScaffoldSettings(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.backend_root = Path(self._tmp.name) / 'ytla_plan'
        self.backend_root.mkdir(parents=True, exist_ok=True)
        self._original_backend = config.BACKEND_FOLDER

    def tearDown(self):
        config.BACKEND_FOLDER = self._original_backend
        self._tmp.cleanup()

    def _settings_path(self, type_name: str, structure: str, subtype: str) -> Path:
        return (
            self.backend_root
            / 'features'
            / type_name
            / structure
            / subtype
            / 'utils'
            / 'settings.ini'
        )

    def test_module_scaffold_creates_available_settings_and_syncs_type(self):
        config.BACKEND_FOLDER = str(self.backend_root)
        generate_python_structure(False, 'modules', 'demo', 'alpha')

        alpha_settings = self._settings_path('demo', 'modules', 'alpha')
        type_settings = self._settings_path('demo', 'modules', '_type')
        self.assertTrue(alpha_settings.is_file())
        self.assertIn('AVAILABILITY=TRUE', alpha_settings.read_text(encoding='utf-8'))
        self.assertTrue(type_settings.is_file())
        self.assertIn('AVAILABILITY=TRUE', type_settings.read_text(encoding='utf-8'))

        # Existing subtype settings must not be overwritten on re-generation.
        alpha_settings.write_text(
            '[settings]\nAVAILABILITY=FALSE\n', encoding='utf-8'
        )
        generate_python_structure(False, 'modules', 'demo', 'alpha')
        self.assertIn('AVAILABILITY=FALSE', alpha_settings.read_text(encoding='utf-8'))

    def test_card_scaffold_creates_settings_and_syncs_type(self):
        config.BACKEND_FOLDER = str(self.backend_root)
        generate_python_structure(False, 'cards', 'demo_cards', 'sample_card')

        self.assertIn(
            'AVAILABILITY=TRUE',
            self._settings_path('demo_cards', 'cards', 'sample_card').read_text(encoding='utf-8')
        )
        self.assertIn(
            'AVAILABILITY=TRUE',
            self._settings_path('demo_cards', 'cards', '_type').read_text(encoding='utf-8')
        )

    def test_type_availability_is_derived_from_children(self):
        config.BACKEND_FOLDER = str(self.backend_root)
        generate_python_structure(False, 'modules', 'demo', 'alpha')
        alpha_settings = self._settings_path('demo', 'modules', 'alpha')
        alpha_settings.write_text('[settings]\nAVAILABILITY=FALSE\n', encoding='utf-8')

        # Re-run the settings generator directly to recompute _type.
        from ytla_plan.features.scaffold.modules.backend_python_flask.process import (
            processGenerateSettings,
        )

        processGenerateSettings.generate(
            str(alpha_settings.parent.parent), 'demo', 'alpha', is_core=False
        )
        type_settings = self._settings_path('demo', 'modules', '_type')
        self.assertIn('AVAILABILITY=FALSE', type_settings.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
