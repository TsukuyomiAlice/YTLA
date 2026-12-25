# encode = utf-8

import math
import time
import datetime
from ..dao import daoFundHistory
from ..api import requestLsjz, requestLsjzModify

# 东方财富 lsjz 接口每页记录数与翻页间隔
PAGE_SIZE = 20
PAGE_SLEEP_SECONDS = 2


def _today_string():
    return time.strftime("%Y-%m-%d", time.localtime())


def _fetch_pages(code, start_date, end_date):
    """按页抓取指定日期区间的全部净值记录，返回 (rows, total_count)。

    第一页同时读取 TotalCount，任何一页请求或解析失败都会向上抛出异常。
    """
    first_res = requestLsjz.request(code, 1, PAGE_SIZE, start_date, end_date)
    rows, total_count = requestLsjzModify.parse_page(first_res)
    if total_count <= 0:
        return [], total_count
    total_pages = math.ceil(total_count / PAGE_SIZE)
    for page in range(2, total_pages + 1):
        time.sleep(PAGE_SLEEP_SECONDS)
        res = requestLsjz.request(code, page, PAGE_SIZE, start_date, end_date)
        page_rows, _ = requestLsjzModify.parse_page(res)
        rows.extend(page_rows)
    return rows, total_count


def get_history(code):
    """
    增量获取基金历史记录。
    - 没有历史时：抓取全部历史；
    - 已有历史时：按「最新日期 + 1 天」到今天的日期区间分页抓取并幂等写入。
    @param code: 基金代码
    @return count: 写入/更新的记录数
    """
    last_date = daoFundHistory.fund_history_select_latest_date(code)
    today_string = _today_string()
    if len(last_date):
        last_date_string = last_date[0]['TRANSACTION_DATE']
        try:
            start_date = (
                datetime.datetime.strptime(str(last_date_string), "%Y-%m-%d")
                + datetime.timedelta(days=1)
            ).strftime("%Y-%m-%d")
        except (TypeError, ValueError):
            start_date = "1989-01-01"
        if start_date > today_string:
            return 0
        rows, total_count = _fetch_pages(code, start_date, today_string)
    else:
        rows, total_count = _fetch_pages(code, "", "")
    if total_count <= 0 or not rows:
        return 0
    daoFundHistory.fund_history_upsert_many(code, rows)
    return len(rows)


def refresh_full_history(code):
    """
    重新拉取指定基金的全部历史净值。
    所有分页成功收齐后，才在单个事务中按 CODE 替换旧记录；
    任何一页失败都会抛出异常并保留原历史。
    @param code: 基金代码
    @return count: 写入的记录数
    """
    rows, total_count = _fetch_pages(code, "", "")
    if total_count <= 0:
        # 接口未返回任何历史时保留原有数据，避免异常响应清空历史
        return 0
    daoFundHistory.fund_history_replace(code, rows)
    return len(rows)
