#!/usr/bin/env python3
"""易方达基金数据库更新工具 —— 从原始JSON增量更新SQLite"""
import json
import sqlite3
import os
import sys

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "efund_holdings.db")
DEFAULT_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "efund_raw_data.json")

def update_database(json_path=None):
    """从JSON文件更新数据库，支持增量"""
    if json_path is None:
        json_path = DEFAULT_JSON

    if not os.path.exists(json_path):
        print(f"错误: JSON 文件不存在: {json_path}")
        sys.exit(1)

    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    c = conn.cursor()

    funds_data = data.get("funds", {})
    fund_count = 0
    report_count = 0
    holding_count = 0
    stock_set = set()

    for fund_code, fund_info in funds_data.items():
        c.execute("""
            INSERT OR REPLACE INTO funds (fund_code, fund_name, updated_at)
            VALUES (?, ?, datetime('now','localtime'))
        """, (fund_code, fund_info.get("fund_name")))
        fund_count += 1

        reports = fund_info.get("reports", {})
        for period, rpt in reports.items():
            nav = rpt.get("nav")
            if nav is None and rpt.get("return_q") is None:
                continue

            c.execute("""
                INSERT OR REPLACE INTO quarterly_reports
                    (fund_code, report_period, nav, return_q, return_half_year,
                     return_full_year, return_since_inception, note, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now','localtime'))
            """, (
                fund_code, period, nav,
                rpt.get("return_q"), rpt.get("return_half_year"),
                rpt.get("return_full_year"), rpt.get("return_since_inception"),
                rpt.get("note"),
            ))
            report_count += 1

            stocks_list = rpt.get("top_10_stocks", [])
            for rank, s in enumerate(stocks_list, 1):
                sc = s.get("stock_code", "")
                sn = s.get("stock_name", "")
                c.execute("""
                    INSERT OR REPLACE INTO stock_holdings
                        (fund_code, report_period, stock_code, stock_name,
                         market_value, weight_pct, rank_in_fund, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now','localtime'))
                """, (fund_code, period, sc, sn,
                      s.get("market_value"), s.get("weight_pct"), rank))
                holding_count += 1
                if sc:
                    stock_set.add((sc, sn))

    for sc, sn in stock_set:
        c.execute("""
            INSERT OR IGNORE INTO stocks (stock_code, stock_name, updated_at)
            VALUES (?, ?, datetime('now','localtime'))
        """, (sc, sn))

    conn.commit()

    # 统计
    total_funds = c.execute("SELECT COUNT(*) FROM funds").fetchone()[0]
    total_reports = c.execute("SELECT COUNT(*) FROM quarterly_reports").fetchone()[0]
    total_holdings = c.execute("SELECT COUNT(*) FROM stock_holdings").fetchone()[0]

    conn.close()

    print(f"数据库更新完成: {DB_PATH}")
    print(f"  基金: {total_funds} | 季报: {total_reports} | 持仓: {total_holdings}")
    return True

if __name__ == "__main__":
    json_path = sys.argv[1] if len(sys.argv) > 1 else None
    update_database(json_path)
