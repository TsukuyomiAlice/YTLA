# encoding = utf-8
"""
Test script for card type inference removal.

Card identity is now always looked up by the (card_type, card_sub_type)
composite key; subtype-only inference must fail explicitly.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ytla_plan'))

from core.classic.cards.sideCard.process.processCards import _infer_card_type
from core.classic.cards.sideCard.process.processCardHandlerFactory import CardHandlerFactory


def test_inference_removed():
    print("=" * 60)
    print("Testing Card Type Inference Removal")
    print("=" * 60)

    all_passed = True
    for card_sub_type in ('alarm', 'countdown', 'sample1', 'wordle', 'unknown_sub_type'):
        try:
            _infer_card_type(card_sub_type)
            print(f"  FAIL: _infer_card_type('{card_sub_type}') should raise ValueError")
            all_passed = False
        except ValueError:
            print(f"  PASS: _infer_card_type('{card_sub_type}') raises ValueError")

    print("\nChecking registered handlers in factory...")
    CardHandlerFactory.load_and_register_handlers()
    print(f"  Total registered handlers: {len(CardHandlerFactory._handlers)}")
    for (card_type, sub_type), handler in CardHandlerFactory._handlers.items():
        print(f"  - {card_type}/{sub_type}: {handler.__class__.__name__}")

    print("\n" + "=" * 60)
    if all_passed:
        print("All tests passed!")
    else:
        print("Some tests failed!")
    print("=" * 60)
    return all_passed


if __name__ == "__main__":
    success = test_inference_removed()
    sys.exit(0 if success else 1)
