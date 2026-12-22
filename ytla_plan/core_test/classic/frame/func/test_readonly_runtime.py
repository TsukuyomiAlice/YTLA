# coding=utf-8
"""Regression tests for read-only logging and SQLite connection support."""

import atexit
import io
import logging
import os
import shutil
import sqlite3
import tempfile
import unittest
from contextlib import redirect_stderr
from logging.handlers import RotatingFileHandler
from unittest import mock

from core.classic.frame._type.func import utilConfigs

# Keep import-time logger initialization from touching the real data folder,
# which may be read-only in sandboxed runs.
_IMPORT_LOG_DIR = tempfile.mkdtemp(prefix='ytla_readonly_test_logs_')
utilConfigs.log_folder_path = _IMPORT_LOG_DIR
atexit.register(shutil.rmtree, _IMPORT_LOG_DIR, True)

from core.classic.frame._type.func import loggerConfig
from core.classic.frame.database.func import sqliteConnector


class TestReadonlyRuntime(unittest.TestCase):
    def setUp(self):
        self._env_patcher = mock.patch.dict(os.environ, {}, clear=False)
        self._env_patcher.start()
        os.environ.pop('YTLA_READONLY', None)
        os.environ.pop('YTLA_LOG_TO_FILE', None)

        self._tmp = tempfile.TemporaryDirectory(prefix='ytla_readonly_test_')
        self.tmp_dir = self._tmp.name

        self._original_log_dir = loggerConfig.LOG_DIR
        self._original_warning_flag = loggerConfig._fallback_warning_written
        self._loggers = []
        self.log_dir = os.path.join(self.tmp_dir, 'logs')
        os.makedirs(self.log_dir, exist_ok=True)
        loggerConfig.LOG_DIR = self.log_dir
        loggerConfig._fallback_warning_written = False

    def tearDown(self):
        for logger in self._loggers:
            for handler in list(logger.handlers):
                try:
                    handler.close()
                except Exception:
                    pass
                logger.removeHandler(handler)
        loggerConfig.LOG_DIR = self._original_log_dir
        loggerConfig._fallback_warning_written = self._original_warning_flag
        self._env_patcher.stop()
        self._tmp.cleanup()

    def _new_logger(self, suffix):
        logger = loggerConfig.setup_logger(
            f'test_readonly_{suffix}_{id(self)}',
            f'test_readonly_{suffix}',
        )
        self._loggers.append(logger)
        return logger

    def test_logger_degrades_when_log_dir_unwritable(self):
        blocker = os.path.join(self.tmp_dir, 'not_a_directory')
        with open(blocker, 'w', encoding='utf-8') as handle:
            handle.write('x')
        loggerConfig.LOG_DIR = os.path.join(blocker, 'logs')

        stderr = io.StringIO()
        with redirect_stderr(stderr):
            first = self._new_logger('blocked_one')
            second = self._new_logger('blocked_two')

        first.info('logger remains usable')
        second.warning('second logger remains usable')

        self.assertTrue(any(isinstance(h, logging.NullHandler) for h in first.handlers))
        self.assertTrue(any(isinstance(h, logging.NullHandler) for h in second.handlers))
        warning_text = stderr.getvalue()
        self.assertIn('[loggerConfig] WARNING', warning_text)
        self.assertEqual(warning_text.count('[loggerConfig] WARNING'), 1)

    def test_logger_degrades_on_file_handler_permission_error(self):
        stderr = io.StringIO()
        with mock.patch.object(
            loggerConfig,
            'RotatingFileHandler',
            side_effect=PermissionError('permission denied'),
        ), redirect_stderr(stderr):
            logger = self._new_logger('permission')

        logger.info('still usable')
        self.assertTrue(any(isinstance(h, logging.NullHandler) for h in logger.handlers))
        self.assertIn('permission denied', stderr.getvalue())

    def test_logger_skips_file_handler_when_env_disabled(self):
        for env_name, env_value in (
            ('YTLA_LOG_TO_FILE', '0'),
            ('YTLA_READONLY', '1'),
        ):
            with self.subTest(env=env_name):
                os.environ.pop('YTLA_LOG_TO_FILE', None)
                os.environ.pop('YTLA_READONLY', None)
                os.environ[env_name] = env_value
                suffix = f'{env_name}_{id(self)}'
                logger = self._new_logger(suffix)
                logger.info('env-disabled file logging')
                self.assertTrue(any(isinstance(h, logging.NullHandler)
                                    for h in logger.handlers))
                self.assertFalse(any(isinstance(h, RotatingFileHandler)
                                     for h in logger.handlers))
                self.assertFalse(
                    os.path.exists(os.path.join(self.log_dir, f'test_readonly_{suffix}.log'))
                )

    def test_logger_default_writable_path_unchanged(self):
        logger = self._new_logger('normal')
        logger.info('normal file logging message')
        log_path = os.path.join(self.log_dir, 'test_readonly_normal.log')
        self.assertTrue(any(isinstance(h, RotatingFileHandler)
                            for h in logger.handlers))
        self.assertTrue(os.path.exists(log_path))
        with open(log_path, 'r', encoding='utf-8') as handle:
            self.assertIn('normal file logging message', handle.read())

    def test_normal_sqlite_mode_creates_and_commits(self):
        db_path = os.path.join(self.tmp_dir, 'nested', 'dir', 'normal.db')
        sqliteConnector.sqlite_cursor(
            db_path,
            'CREATE TABLE notes (id INTEGER PRIMARY KEY, name TEXT)',
            (),
        )
        sqliteConnector.sqlite_cursor(
            db_path,
            'INSERT INTO notes (name) VALUES (?)',
            ('alpha',),
        )
        rows = sqliteConnector.sqlite_cursor(
            db_path,
            'SELECT name FROM notes WHERE id = ?',
            (1,),
        )
        self.assertTrue(os.path.isfile(db_path))
        self.assertEqual(rows, [{'name': 'alpha'}])

    def _create_sample_db(self):
        db_path = os.path.join(self.tmp_dir, 'readonly.db')
        sqliteConnector.sqlite_cursor(
            db_path,
            'CREATE TABLE notes (id INTEGER PRIMARY KEY, name TEXT)',
            (),
        )
        sqliteConnector.sqlite_cursor(
            db_path,
            'INSERT INTO notes (name) VALUES (?)',
            ('original',),
        )
        return db_path

    def test_readonly_select_works_with_env(self):
        db_path = self._create_sample_db()
        os.environ['YTLA_READONLY'] = '1'
        rows = sqliteConnector.sqlite_cursor(
            db_path,
            'SELECT id, name FROM notes',
            (),
        )
        self.assertEqual(rows, [{'id': 1, 'name': 'original'}])

    def test_readonly_select_works_with_explicit_param(self):
        db_path = self._create_sample_db()
        rows = sqliteConnector.sqlite_cursor(
            db_path,
            'SELECT name FROM notes WHERE id = ?',
            (1,),
            readonly=True,
        )
        self.assertEqual(rows, [{'name': 'original'}])

    def test_readonly_writes_fail_clearly(self):
        db_path = self._create_sample_db()
        os.environ['YTLA_READONLY'] = '1'
        statements = (
            ('INSERT INTO notes (name) VALUES (?)', ('new',)),
            ('UPDATE notes SET name = ? WHERE id = ?', ('changed', 1)),
            ('DELETE FROM notes WHERE id = ?', (1,)),
            ('CREATE TABLE extra (id INTEGER)', ()),
        )
        for sql, params in statements:
            with self.subTest(sql=sql):
                with self.assertRaises(sqlite3.OperationalError) as ctx:
                    sqliteConnector.sqlite_cursor(db_path, sql, params)
                self.assertIn('read-only mode', str(ctx.exception).lower())

        rows = sqliteConnector.sqlite_cursor(
            db_path,
            'SELECT name FROM notes',
            (),
        )
        self.assertEqual(rows, [{'name': 'original'}])

    def test_readonly_missing_database_is_not_created(self):
        db_dir = os.path.join(self.tmp_dir, 'missing_dir')
        db_path = os.path.join(db_dir, 'missing.db')
        os.environ['YTLA_READONLY'] = '1'
        with self.assertRaises(sqlite3.OperationalError) as ctx:
            sqliteConnector.sqlite_cursor(db_path, 'SELECT 1', ())
        self.assertIn('read-only mode', str(ctx.exception).lower())
        self.assertFalse(os.path.exists(db_path))
        self.assertFalse(os.path.exists(db_dir))

    def test_config_helpers_parse_environment(self):
        self.assertFalse(utilConfigs.is_readonly_mode())
        self.assertTrue(utilConfigs.is_log_to_file_enabled())

        os.environ['YTLA_LOG_TO_FILE'] = '0'
        self.assertFalse(utilConfigs.is_log_to_file_enabled())
        os.environ['YTLA_LOG_TO_FILE'] = '1'
        self.assertTrue(utilConfigs.is_log_to_file_enabled())

        os.environ['YTLA_READONLY'] = 'true'
        self.assertTrue(utilConfigs.is_readonly_mode())
        self.assertFalse(utilConfigs.is_log_to_file_enabled())


if __name__ == '__main__':
    unittest.main()
