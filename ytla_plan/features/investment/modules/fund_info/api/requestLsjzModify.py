# coding=utf-8

# 选择调用
import json
from ..dao import daoFundHistory
"""
数据处理部分
"""


def _parse_jsonp(res):
    """解析 JSONP 响应并返回 JSON 字典，格式异常时抛出明确的 ValueError。"""
    try:
        data_string = res.content.decode("UTF-8")
    except Exception as e:
        raise ValueError(f'基金净值接口响应无法解码: {e}')
    start = data_string.find('(')
    end = data_string.rfind(')')
    if start == -1 or end == -1 or end <= start:
        raise ValueError('基金净值接口返回格式异常')
    inner = data_string[start + 1:end]
    try:
        payload = json.loads(inner)
    except Exception as e:
        raise ValueError(f'基金净值接口返回 JSON 解析失败: {e}')
    if not isinstance(payload, dict):
        raise ValueError('基金净值接口返回数据结构异常')
    return payload


def _to_float(value, default=0.0):
    if value is None or value == '':
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def parse_page(res):
    """解析一页净值响应，返回 (rows, total_count)。

    rows 中每项为 (日期, 单位净值, 累计净值, 涨跌幅, 份额变动比率, 份额变动备注)。
    任何解析错误都会向上抛出，不再静默吞掉。
    """
    payload = _parse_jsonp(res)
    if 'TotalCount' not in payload:
        err = payload.get('ErrMsg') or payload.get('ErrorMessage') or '缺少 TotalCount'
        raise ValueError(f'基金净值接口返回异常: {err}')
    total_count = int(payload.get('TotalCount') or 0)
    data = payload.get('Data')
    if not isinstance(data, dict):
        err = payload.get('ErrMsg') or payload.get('ErrorMessage') or '缺少 Data'
        raise ValueError(f'基金净值接口返回异常: {err}')
    dic = data.get('LSJZList')
    if dic is None:
        raise ValueError('基金净值接口缺少 LSJZList')
    rows = []
    for item in dic:
        if not isinstance(item, dict):
            raise ValueError('基金净值数据项格式异常')
        d = item.get('FSRQ')
        if not d:
            raise ValueError('基金净值数据缺少日期')
        p1 = item.get('DWJZ')
        p2 = item.get('LJJZ')
        if not p1:
            p1 = p2
        if not p2:
            p2 = p1
        p1 = _to_float(p1)
        p2 = _to_float(p2)
        f = _to_float(item.get('JZZZL'), 0.0)
        sc = _to_float(item.get('FHFCZ'), 0.0)
        note = item.get('FHSP')
        if note is None:
            note = ''
        rows.append((d, p1, p2, f, sc, note))
    return rows, total_count


def parse_rows(res):
    rows, _ = parse_page(res)
    return rows


def modify(res, code):
    """解析并幂等写入净值记录，返回写入/更新的记录数。"""
    rows = parse_rows(res)
    if rows:
        daoFundHistory.fund_history_upsert_many(code, rows)
    return len(rows)


def modify_total_count(res):
    _, total_count = parse_page(res)
    return total_count
