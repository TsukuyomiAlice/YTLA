# encoding = utf-8

import tempfile
import unittest
from unittest import mock

from core.classic.frame._type.func import utilConfigs
utilConfigs.log_folder_path = tempfile.mkdtemp(prefix='ytla_test_logs_')

from core.classic.modules.module.process import processModules


class TestModuleRouter(unittest.TestCase):
    def test_add_requires_module_sub_type(self):
        result = processModules.module_router({'module_type': 'demo'}, 'add')
        self.assertFalse(result['success'])
        self.assertIn('module_sub_type', result['error'])

    def test_add_requires_module_type(self):
        result = processModules.module_router({'module_sub_type': 'alpha'}, 'add')
        self.assertFalse(result['success'])
        self.assertIn('module_type', result['error'])

    def test_add_rejects_underscore_type(self):
        result = processModules.module_router(
            {'module_type': 'demo', 'module_sub_type': '_type'}, 'add'
        )
        self.assertFalse(result['success'])
        self.assertIn('demo/_type', result['error'])

    def test_add_rejects_unknown_combo(self):
        with mock.patch.object(
            processModules.subtypeDiscovery,
            'get_module_subtype_info',
            return_value=None
        ):
            result = processModules.module_router(
                {'module_type': 'unknown', 'module_sub_type': 'alpha'}, 'add'
            )
        self.assertFalse(result['success'])
        self.assertIn('unknown/alpha', result['error'])

    def test_add_rejects_unavailable_combo(self):
        info = {
            'module_type': 'demo',
            'module_subtype': 'hidden',
            'path': '/tmp/demo/hidden',
            'availability': False,
        }
        with mock.patch.object(
            processModules.subtypeDiscovery,
            'get_module_subtype_info',
            return_value=info
        ):
            result = processModules.module_router(
                {'module_type': 'demo', 'module_sub_type': 'hidden'}, 'add'
            )
        self.assertFalse(result['success'])
        self.assertIn('不可用', result['error'])

    def test_add_accepts_available_combo_and_calls_add_module(self):
        info = {
            'module_type': 'demo',
            'module_subtype': 'alpha',
            'path': '/tmp/demo/alpha',
            'availability': True,
        }
        payload = {'module_type': 'demo', 'module_sub_type': 'alpha', 'name': 'Alpha'}
        with mock.patch.object(
            processModules.subtypeDiscovery,
            'get_module_subtype_info',
            return_value=info
        ), mock.patch.object(
            processModules,
            'add_module',
            return_value={'success': True}
        ) as mocked_add:
            result = processModules.module_router(payload, 'add')

        mocked_add.assert_called_once_with(payload)
        self.assertEqual(result, {'success': {'success': True}})

    def test_update_looks_up_module_type_when_missing(self):
        info = {
            'module_type': 'demo',
            'module_subtype': 'alpha',
            'path': '/tmp/demo/alpha',
            'availability': True,
        }
        with mock.patch.object(
            processModules.daoModules,
            'get_module_type_by_module_id',
            return_value='demo'
        ) as mocked_lookup, mock.patch.object(
            processModules.subtypeDiscovery,
            'get_module_subtype_info',
            return_value=info
        ), mock.patch.object(processModules, 'add_module') as mocked_add:
            result = processModules.module_router(
                {'module_sub_type': 'alpha'}, 'update', module_id=7
            )

        mocked_lookup.assert_called_once_with(7)
        mocked_add.assert_not_called()
        self.assertEqual(result, {'success': False})

    def test_update_rejects_missing_module_record(self):
        with mock.patch.object(
            processModules.daoModules,
            'get_module_type_by_module_id',
            return_value=None
        ):
            result = processModules.module_router(
                {'module_sub_type': 'alpha'}, 'update', module_id=99
            )
        self.assertFalse(result['success'])
        self.assertIn('99', result['error'])


if __name__ == '__main__':
    unittest.main()
