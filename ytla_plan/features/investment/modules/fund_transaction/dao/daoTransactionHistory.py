# coding=utf-8
"""Compatibility shim.

The transaction history DAO has moved to
``features.investment.modules.transaction_management.dao.daoTransactionHistory``.
This module re-exports it so existing analysis code and tooling keep working.
"""
from ...transaction_management.dao.daoTransactionHistory import *  # noqa: F401,F403
