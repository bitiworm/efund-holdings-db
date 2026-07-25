# 易方达基金持仓数据库

基于上海证券交易所（www.sse.com.cn）基金公告自动采集的易方达基金公司股票型/偏股型基金季度持仓数据。

## 数据来源

- 上海证券交易所基金公告页面：http://www.sse.com.cn/disclosure/fund/announcement/
- 数据采集日期：2026-07-25
- 基金公司：易方达基金管理有限公司

## 数据库结构（SQLite）

### 表：funds — 基金基本信息

| 字段 | 类型 | 说明 |
|------|------|------|
| fund_code | TEXT (PK) | 基金代码 |
| fund_name | TEXT | 基金全称 |
| fund_company | TEXT | 基金管理公司 |
| fund_type | TEXT | 基金类型（可扩展） |
| created_at / updated_at | TEXT | 时间戳 |

### 表：quarterly_reports — 季度报告

| 字段 | 类型 | 说明 |
|------|------|------|
| fund_code | TEXT (FK) | 基金代码 |
| report_period | TEXT | 报告期（2026Q2 / 2026Q1 / 2025Q4） |
| nav | REAL | 基金资产净值（元） |
| return_q | REAL | 当季净值增长率（%） |
| return_half_year | REAL | 近半年净值增长率（%） |
| return_full_year | REAL | 近一年净值增长率（%） |
| return_since_inception | REAL | 成立以来收益率（%） |

### 表：stock_holdings — 持仓明细

| 字段 | 类型 | 说明 |
|------|------|------|
| fund_code | TEXT (FK) | 基金代码 |
| report_period | TEXT | 报告期 |
| stock_code | TEXT | 股票代码 |
| stock_name | TEXT | 股票名称 |
| market_value | REAL | 持仓市值（元） |
| weight_pct | REAL | 占基金资产净值比例（%） |
| rank_in_fund | INTEGER | 在基金持仓中排名 |

### 表：stocks — 股票信息（可扩展）

| 字段 | 类型 | 说明 |
|------|------|------|
| stock_code | TEXT (PK) | 股票代码 |
| stock_name | TEXT | 股票名称 |
| market | TEXT | 市场（A股/港股/美股） |
| sector | TEXT | 行业分类 |

### 表：stock_price_changes — 股价变动（预留）

用于记录各股票在不同报告期的价格变动率，后续可结合行情数据填充。

## 当前数据概况

| 指标 | 数值 |
|------|------|
| 基金数量 | 22 只 |
| 季报记录 | 42 条（2026Q2 + 2026Q1） |
| 持仓记录 | 313 条 |
| 涉及股票 | 114 只 |

## 使用示例

```python
import sqlite3

conn = sqlite3.connect("efund_holdings.db")

# 查询某基金各期收益率
conn.execute("""
    SELECT report_period, nav, return_q, return_half_year
    FROM quarterly_reports
    WHERE fund_code = '510310'
    ORDER BY report_period DESC
""").fetchall()

# 查询某季度所有基金的重仓股
conn.execute("""
    SELECT f.fund_name, s.stock_name, s.weight_pct
    FROM stock_holdings s
    JOIN funds f ON s.fund_code = f.fund_code
    WHERE s.report_period = '2026Q2' AND s.rank_in_fund <= 5
    ORDER BY f.fund_code, s.rank_in_fund
""").fetchall()
```

## 更新数据

运行 `update_db.py` 可从最新 JSON 数据刷新数据库（支持增量更新，不会覆盖已有数据）。

```bash
python3 update_db.py
```

## 已知限制

1. **2025Q4 季报缺失**：上交所公告翻页限制，暂未采集该期数据
2. **港股/QDII 持仓**：部分港股 ETF 持仓表格格式不同，提取不够完整
3. **股价变动率**：需接入行情数据 API 后填充 stock_price_changes 表

## 许可

数据仅供研究参考，不构成投资建议。
