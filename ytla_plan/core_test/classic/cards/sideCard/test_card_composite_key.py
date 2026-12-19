# encoding = utf-8

import tempfile
import unittest

from flask import Flask

from core.classic.frame._type.func import utilConfigs
utilConfigs.log_folder_path = tempfile.mkdtemp(prefix='ytla_test_logs_')

from core.classic.cards.sideCard.process import processCards


class TestCardCompositeKey(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)

    def test_infer_card_type_no_longer_guesses_from_subtype(self):
        with self.assertRaises(ValueError):
            processCards._infer_card_type('alarm')

    def test_card_router_requires_card_type(self):
        with self.app.app_context():
            response, status = processCards.card_router(
                {'card_sub_type': 'alarm'}, 'add'
            )
        self.assertEqual(status, 500)
        payload = response.get_json()
        self.assertFalse(payload['success'])
        self.assertIn('card_type', payload['error'])

    def test_card_router_requires_card_sub_type(self):
        with self.app.app_context():
            response, status = processCards.card_router(
                {'card_type': 'timer'}, 'add'
            )
        self.assertEqual(status, 500)
        payload = response.get_json()
        self.assertFalse(payload['success'])
        self.assertIn('card_sub_type', payload['error'])


if __name__ == '__main__':
    unittest.main()
