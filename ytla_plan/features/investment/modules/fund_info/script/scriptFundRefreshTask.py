# coding=utf-8

import json
import threading
import time

from core.classic.modules.module.dao import daoModules
from ..dao import daoFundRefreshTask
from . import scriptFundHistory
from ...transaction_management.dao import daoTransactionHistory

SOURCE_MODULE_TYPE = 'investment'
SOURCE_MODULE_SUB_TYPE = 'transaction_management'
INTERRUPTED_MESSAGE = '后端重启，任务已中断'

_task_lock = threading.Lock()
_active_task_id = None


def _now_string():
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())


def _parse_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _serialize_task(row):
    if row is None:
        return None
    failures_raw = row.get('FAILURES') or '[]'
    try:
        failures = json.loads(failures_raw)
    except (TypeError, ValueError):
        failures = []
    if not isinstance(failures, list):
        failures = []
    return {
        'task_id': row.get('TASK_ID'),
        'plan_id': row.get('PLAN_ID'),
        'status': row.get('STATUS') or '',
        'total': row.get('TOTAL') or 0,
        'processed': row.get('PROCESSED') or 0,
        'failed_count': row.get('FAILED_COUNT') or 0,
        'current_code': row.get('CURRENT_CODE') or '',
        'failures': failures,
        'message': row.get('MESSAGE') or '',
        'started_at': row.get('STARTED_AT') or '',
        'finished_at': row.get('FINISHED_AT') or '',
        'acknowledged': bool(row.get('ACK')),
    }


def recover_stale_tasks():
    """将上个进程遗留的 running 任务标记为中断（不触碰当前进程正在执行的任务）。"""
    try:
        with _task_lock:
            active_id = _active_task_id
        daoFundRefreshTask.mark_running_interrupted(
            active_id, _now_string(), INTERRUPTED_MESSAGE
        )
    except Exception:
        pass


def collect_plan_fund_codes(plan_id):
    """收集当前 Plan 下全部启用 transaction_management 模块的基金代码（去重）。

    返回 (codes, skipped)：codes 为去重后的基金代码列表；skipped 记录被跳过的模块及原因。
    只读访问各交易库，不创建缺失的数据库或表。
    """
    plan_id_int = _parse_int(plan_id)
    if plan_id_int is None:
        raise ValueError('plan_id 不合法')
    modules = daoModules.get_modules(plan_id=plan_id_int)
    codes = []
    seen = set()
    skipped = []
    for module in modules:
        if _parse_int(module.get('belong_plan_id')) != plan_id_int:
            continue
        if (module.get('module_type') != SOURCE_MODULE_TYPE
                or module.get('module_sub_type') != SOURCE_MODULE_SUB_TYPE):
            continue
        if str(module.get('delete_flag', '0')) != '0':
            continue
        if str(module.get('active_flag', '0')) != '1':
            continue
        module_id = _parse_int(module.get('module_id'))
        if module_id is None:
            continue
        module_name = module.get('name') or f'#{module_id}'
        if not daoTransactionHistory.transaction_db_exists(plan_id_int, module_id):
            skipped.append({'module_id': module_id, 'name': module_name, 'reason': '交易库不存在'})
            continue
        try:
            rows = daoTransactionHistory.transaction_fund_code_get(
                plan_id_int, module_id, ensure_table=False
            )
        except Exception as e:
            skipped.append({'module_id': module_id, 'name': module_name, 'reason': f'读取失败: {e}'})
            continue
        module_codes = []
        for row in rows:
            if isinstance(row, dict):
                code = row.get('CODE')
            else:
                code = row[0] if len(row) > 0 else None
            code = str(code or '').strip()
            if code:
                module_codes.append(code)
        if not module_codes:
            skipped.append({'module_id': module_id, 'name': module_name, 'reason': '交易库中没有基金代码'})
            continue
        for code in module_codes:
            if code not in seen:
                seen.add(code)
                codes.append(code)
    return codes, skipped


def _run_task(task_id, codes):
    global _active_task_id
    failures = []
    processed = 0
    try:
        for code in codes:
            daoFundRefreshTask.update_task(task_id, current_code=code)
            try:
                scriptFundHistory.get_history(code)
            except Exception as e:
                failures.append({'code': code, 'message': str(e)})
            processed += 1
            daoFundRefreshTask.update_task(
                task_id,
                processed=processed,
                failed_count=len(failures),
                failures=json.dumps(failures, ensure_ascii=False),
                current_code='',
            )
        finished_at = _now_string()
        if failures:
            message = f'更新完成：成功 {processed - len(failures)} 只，失败 {len(failures)} 只'
        else:
            message = f'更新完成：成功 {processed} 只'
        daoFundRefreshTask.update_task(
            task_id,
            status='completed',
            processed=processed,
            failed_count=len(failures),
            failures=json.dumps(failures, ensure_ascii=False),
            current_code='',
            message=message,
            finished_at=finished_at,
        )
    except Exception as e:
        try:
            daoFundRefreshTask.update_task(
                task_id,
                status='failed',
                processed=processed,
                failed_count=len(failures),
                failures=json.dumps(failures, ensure_ascii=False),
                current_code='',
                message=f'任务执行异常: {e}',
                finished_at=_now_string(),
            )
        except Exception:
            pass
    finally:
        with _task_lock:
            if _active_task_id == task_id:
                _active_task_id = None


def start_batch_task(plan_id):
    """启动批量更新任务。返回 (task_dict, status_code, message)。"""
    global _active_task_id
    plan_id_int = _parse_int(plan_id)
    if plan_id_int is None:
        raise ValueError('plan_id 不合法')
    recover_stale_tasks()
    with _task_lock:
        if _active_task_id is not None:
            return None, 409, '已有任务正在运行'
        codes, skipped = collect_plan_fund_codes(plan_id_int)
        if not codes:
            message = '当前计划下没有可更新的基金代码，未创建更新任务'
            if skipped:
                detail = '；'.join(f"{item['name']}: {item['reason']}" for item in skipped)
                message = f'{message}（{detail}）'
            return None, 400, message
        started_at = _now_string()
        task_id = daoFundRefreshTask.create_task(plan_id_int, len(codes), started_at)
        _active_task_id = task_id
        thread = threading.Thread(
            target=_run_task,
            args=(task_id, codes),
            daemon=True,
            name=f'fund-refresh-{task_id}',
        )
        try:
            thread.start()
        except Exception as e:
            daoFundRefreshTask.update_task(
                task_id,
                status='failed',
                finished_at=_now_string(),
                message=f'启动后台任务失败: {e}',
            )
            _active_task_id = None
            return None, 500, f'启动后台任务失败: {e}'
        task = _serialize_task(daoFundRefreshTask.get_task(task_id))
    return task, 200, ''


def get_latest_status(plan_id):
    plan_id_int = _parse_int(plan_id)
    if plan_id_int is None:
        raise ValueError('plan_id 不合法')
    recover_stale_tasks()
    row = daoFundRefreshTask.get_latest_task(plan_id_int)
    if row is None or row.get('ACK'):
        return None
    return _serialize_task(row)


def acknowledge_task(task_id):
    """确认并隐藏任务结果。返回 (task_dict, status_code, message)。"""
    task_id_int = _parse_int(task_id)
    if task_id_int is None:
        raise ValueError('task_id 不合法')
    recover_stale_tasks()
    row = daoFundRefreshTask.get_task(task_id_int)
    if row is None:
        return None, 404, '更新任务不存在'
    if row.get('STATUS') == 'running':
        return None, 400, '任务仍在运行，完成后才能确认'
    daoFundRefreshTask.acknowledge_task(task_id_int)
    return _serialize_task(daoFundRefreshTask.get_task(task_id_int)), 200, ''
