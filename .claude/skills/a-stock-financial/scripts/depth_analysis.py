# -*- coding: utf-8 -*-
"""郭永清五维深度分析 — 通用版

基于郭永清《财务报表分析与股票估值》框架，对任意A股公司进行五维深度分析。

Usage:
    python depth_analysis.py <symbol> [--last N]

Examples:
    python depth_analysis.py 600519          # 贵州茅台，最近5年
    python depth_analysis.py 600519 --last 3  # 最近3年
    python depth_analysis.py 000858          # 五粮液
"""

import sys
import argparse
sys.stdout.reconfigure(encoding='utf-8')

import akshare as ak
import pandas as pd
import numpy as np

pd.set_option('display.max_columns', None)
pd.set_option('display.width', 400)
pd.set_option('display.max_colwidth', 50)
pd.set_option('display.float_format', '{:.2f}'.format)

parser = argparse.ArgumentParser(description='郭永清五维深度分析')
parser.add_argument('symbol', help='6位股票代码')
parser.add_argument('--last', type=int, default=5, help='分析年数 (默认: 5)')
args = parser.parse_args()

symbol = args.symbol
last_n = args.last
indicator = '按年度'

# ── 公司名称查询 ──
company_name = symbol
# 方法1: East Money API (可能被网络屏蔽)
try:
    import os as _os
    saved_proxy = {}
    for k in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy']:
        saved_proxy[k] = _os.environ.pop(k, None)
    info = ak.stock_individual_info_em(symbol)
    for k, v in saved_proxy.items():
        if v is not None:
            _os.environ[k] = v
    company_name = info[info['item'] == '公司名称']['value'].values[0]
except Exception:
    pass
# 方法2: 上交所列表
if company_name == symbol:
    try:
        sh = ak.stock_info_sh_name_code()
        if '600519' <= symbol <= '699999':
            match = sh[sh['证券代码'] == symbol]
            if not match.empty:
                company_name = match['证券简称'].values[0]
    except Exception:
        pass
# 方法3: 深交所列表
if company_name == symbol:
    try:
        sz = ak.stock_info_sz_name_code()
        match = sz[sz['A股代码'] == symbol]
        if not match.empty:
            company_name = match['A股简称'].values[0]
    except Exception:
        pass

# ── 数据获取 ──
income = ak.stock_financial_benefit_ths(symbol=symbol, indicator=indicator)
balance = ak.stock_financial_debt_ths(symbol=symbol, indicator=indicator)
cashflow = ak.stock_financial_cash_ths(symbol=symbol, indicator=indicator)

for df in [income, balance, cashflow]:
    if '报告期' in df.columns:
        df.sort_values('报告期', inplace=True)
        df.reset_index(drop=True, inplace=True)

income = income.tail(last_n).reset_index(drop=True)
balance = balance.tail(last_n).reset_index(drop=True)
cashflow = cashflow.tail(last_n).reset_index(drop=True)

years = [str(income.loc[i, '报告期'])[:4] for i in range(last_n)]
n = last_n

# ── 数据提取工具 ──
def to_num(v):
    if v is None or isinstance(v, (int, float)):
        return float(v) if v is not None else None
    s = str(v).strip().replace(',', '')
    if s in ('', '--', 'False', 'nan', 'None'):
        return None
    if s.endswith('\u4ebf'):
        return float(s[:-1])
    if s.endswith('\u4e07'):
        return float(s[:-1]) / 10000
    try:
        return float(s)
    except:
        return None

def ec(df, cols):
    for c in cols:
        if c in df.columns:
            return [to_num(df.loc[i, c]) for i in range(n)]
    return [None] * n

# ── 利润表 ──
rev = ec(income, ['一、营业总收入', '*营业总收入'])
cost = ec(income, ['其中：营业成本', '营业成本'])
tax = ec(income, ['营业税金及附加'])
sell = ec(income, ['销售费用'])
admin = ec(income, ['管理费用'])
rd = ec(income, ['研发费用'])
fin = ec(income, ['财务费用'])
impair = ec(income, ['资产减值损失', '信用减值损失'])
parent_np = ec(income, ['归属于母公司所有者的净利润', '*归属于母公司所有者的净利润'])
deducted = ec(income, ['扣除非经常性损益后的净利润', '*扣除非经常性损益后的净利润'])
net_p = ec(income, ['五、净利润', '净利润', '*净利润'])
fair = ec(income, ['公允价值变动收益'])
inv_inc = ec(income, ['投资收益'])
int_inc = ec(income, ['利息收入'])

# ── 资产负债表 ──
total_assets = ec(balance, ['*资产合计', '资产合计'])
total_liab = ec(balance, ['*负债合计', '负债合计'])
parent_eq = ec(balance, ['*归属于母公司所有者权益合计'])
cash_eq = ec(balance, ['货币资金'])
trading = ec(balance, ['交易性金融资产'])
other_fin = ec(balance, ['其他非流动金融资产'])
notes_recv = ec(balance, ['其中：应收票据', '应收票据'])
ar = ec(balance, ['应收账款'])
prepay = ec(balance, ['预付款项'])
inv = ec(balance, ['存货'])
fa = ec(balance, ['固定资产', '固定资产合计', '其中：固定资产'])
cip = ec(balance, ['在建工程合计', '在建工程', '其中：在建工程'])
intang = ec(balance, ['无形资产'])
gw = ec(balance, ['商誉'])
long_inv = ec(balance, ['长期股权投资'])
ap = ec(balance, ['应付账款'])
contract = ec(balance, ['合同负债'])
tax_pay = ec(balance, ['应交税费'])
emp = ec(balance, ['应付职工薪酬'])
short_loan = ec(balance, ['短期借款'])
long_loan = ec(balance, ['长期借款'])
bonds = ec(balance, ['应付债券'])

# ── 现金流量表 ──
op_cf = ec(cashflow, ['*经营活动产生的现金流量净额'])
inv_cf = ec(cashflow, ['*投资活动产生的现金流量净额'])
fin_cf = ec(cashflow, ['*筹资活动产生的现金流量净额'])
capex = ec(cashflow, ['购建固定资产、无形资产和其他长期资产支付的现金'])
depr = ec(cashflow, ['固定资产折旧、油气资产折耗、生产性生物资产折旧'])
amort_int = ec(cashflow, ['无形资产摊销'])
amort_lta = ec(cashflow, ['长期待摊费用摊销'])

# 补None为0
for arr in [short_loan, long_loan, bonds, gw, impair, fair, inv_inc, int_inc, other_fin, long_inv, prepay, emp, notes_recv, ar, tax, contract, tax_pay, fin, rd, admin, sell]:
    for i in range(n):
        if arr[i] is None:
            arr[i] = 0

# ════════════════════════════════════════
# 计算指标
# ════════════════════════════════════════

rev_gr = [None] + [(rev[i] / rev[i - 1] - 1) * 100 for i in range(1, n)]
cagr_r = [None] * min(3, n) + [((rev[i] / rev[i - 3]) ** (1 / 3) - 1) * 100 for i in range(3, n)]

period_sum = []
op_profit = []
for i in range(n):
    s = sell[i] + admin[i] + rd[i] + fin[i]
    period_sum.append(s)
    op = rev[i] - cost[i] - tax[i] - s - impair[i]
    op_profit.append(op)

np_gr = [None] + [(parent_np[i] / parent_np[i - 1] - 1) * 100 for i in range(1, n)]
cagr_np = [None] * min(3, n) + [((parent_np[i] / parent_np[i - 3]) ** (1 / 3) - 1) * 100 for i in range(3, n)]

fin_income = [fair[i] + inv_inc[i] + int_inc[i] for i in range(n)]

gm = [(rev[i] - cost[i]) / rev[i] * 100 for i in range(n)]
npm = [net_p[i] / rev[i] * 100 for i in range(n)]
core_m = [op_profit[i] / rev[i] * 100 for i in range(n)]
sell_r = [sell[i] / rev[i] * 100 for i in range(n)]
admin_r = [admin[i] / rev[i] * 100 for i in range(n)]
rd_r = [rd[i] / rev[i] * 100 for i in range(n)]
fin_r = [fin[i] / rev[i] * 100 for i in range(n)]
pe_r = [period_sum[i] / rev[i] * 100 for i in range(n)]

fin_assets = [cash_eq[i] + trading[i] + other_fin[i] for i in range(n)]
long_op = [fa[i] + cip[i] + intang[i] + gw[i] for i in range(n)]
op_asset_list = [notes_recv[i] + ar[i] + prepay[i] + inv[i] for i in range(n)]
op_liab_list = [ap[i] + contract[i] + tax_pay[i] + emp[i] for i in range(n)]
ti = [op_asset_list[i] - op_liab_list[i] for i in range(n)]
interest_debt = [short_loan[i] + long_loan[i] + bonds[i] for i in range(n)]
id_rate = [interest_debt[i] / total_assets[i] * 100 if total_assets[i] else 0 for i in range(n)]

total_ops = [long_op[i] + op_asset_list[i] for i in range(n)]
avg_ops = [total_ops[0]] + [(total_ops[i - 1] + total_ops[i]) / 2 for i in range(1, n)]
avg_inv = [inv[0]] + [(inv[i - 1] + inv[i]) / 2 for i in range(1, n)]
avg_ar = [ar[0]] + [(ar[i - 1] + ar[i]) / 2 for i in range(1, n)]
avg_fin = [fin_assets[0]] + [(fin_assets[i - 1] + fin_assets[i]) / 2 for i in range(1, n)]

op_roi = [op_profit[i] / avg_ops[i] * 100 if avg_ops[i] else 0 for i in range(n)]
fin_roi = [fin_income[i] / avg_fin[i] * 100 if avg_fin[i] else 0 for i in range(n)]
roe = [parent_np[i] / parent_eq[i] * 100 if parent_eq[i] else 0 for i in range(n)]

maint = [depr[i] + amort_int[i] + amort_lta[i] for i in range(n)]
expand = [capex[i] - maint[i] if capex[i] is not None and maint[i] is not None else 0 for i in range(n)]
fcf = [op_cf[i] - maint[i] for i in range(n)]
cf_ratio = [op_cf[i] / net_p[i] if net_p[i] else 0 for i in range(n)]

# ── 现金流模式判定 ──
def cashflow_pattern(op, inv, finv):
    """判定标准：经营+/投资-/筹资-(分红)为最佳模式"""
    if op and op > 0 and inv and inv < 0 and finv and finv < 0:
        return "成熟金牛"
    elif op and op > 0 and inv and inv < 0 and finv and finv > 0:
        return "成长融资"
    elif op and op < 0 and inv and inv > 0 and finv and finv > 0:
        return "困境重组"
    elif op and op > 0 and inv and inv > 0 and finv and finv < 0:
        return "收缩变现"
    return "混合"
cf_patterns = [cashflow_pattern(op_cf[i], inv_cf[i], fin_cf[i]) for i in range(n)]

# ════════════════════════════════════════
# 输出报告
# ════════════════════════════════════════

B = '=' * 108
L = '-' * 108

print(B)
print(f'  {company_name}({symbol}) \u2014 郭永清五维深度分析报告')
print(B)

# ─── 一、盈利质量与成长性 ───
print()
print(L)
print('  一、盈利质量与成长性')
print(L)
print(f'  {"年份":<6} {"营收(亿)":<12} {"增长率":<10} {"3年CAGR":<10} {"经营利润(亿)":<14} {"归母净利(亿)":<14} {"扣非(亿)":<12} {"净利增长率":<12}')
for i in range(n):
    rg = f'{rev_gr[i]:.1f}%' if rev_gr[i] else 'N/A'
    cg = f'{cagr_r[i]:.1f}%' if i >= 3 else 'N/A'
    ng = f'{np_gr[i]:.1f}%' if np_gr[i] else 'N/A'
    print(f'  {years[i]:<6} {rev[i]:<12.1f} {rg:<10} {cg:<10} {op_profit[i]:<14.1f} {parent_np[i]:<14.1f} {deducted[i]:<12.1f} {ng:<12}')

print()
print('  利润结构分析（经营利润 vs 金融收益占比）：')
print(f'  {"年份":<6} {"经营利润(亿)":<14} {"占比":<10} {"金融收益(亿)":<14} {"占比":<10}')
for i in range(n):
    total = op_profit[i] + fin_income[i] + long_inv[i]
    op_pct = op_profit[i] / total * 100 if total > 0 else 0
    fpct = fin_income[i] / total * 100 if total > 0 else 0
    print(f'  {years[i]:<6} {op_profit[i]:<14.1f} {op_pct:<10.1f} {fin_income[i]:<14.1f} {fpct:<10.1f}')

# ─── 二、竞争壁垒 ───
print()
print(L)
print('  二、竞争壁垒与成本管控')
print(L)
print(f'  {"年份":<6} {"毛利率":<10} {"净利率":<10} {"核心利润率":<12} {"销售费":<10} {"管理费":<10} {"研发费":<10} {"财务费":<10} {"期间费用率":<12}')
for i in range(n):
    print(f'  {years[i]:<6} {gm[i]:<10.2f} {npm[i]:<10.2f} {core_m[i]:<12.2f} {sell_r[i]:<10.2f} {admin_r[i]:<10.2f} {rd_r[i]:<10.2f} {fin_r[i]:<10.2f} {pe_r[i]:<10.2f}')

# ─── 三、资产资本结构 ───
print()
print(L)
print('  三、资产资本结构与风险')
print(L)
print(f'  {"年份":<6} {"金融资产":<12} {"长期经营":<12} {"营运资产":<12} {"营运负债":<12} {"周转投入":<12} {"有息负债率":<12} {"存货/营运资产":<14}')
for i in range(n):
    inv_pct = inv[i] / op_asset_list[i] * 100 if op_asset_list[i] else 0
    print(f'  {years[i]:<6} {fin_assets[i]:<12.1f} {long_op[i]:<12.1f} {op_asset_list[i]:<12.1f} {op_liab_list[i]:<12.1f} {ti[i]:<12.1f} {id_rate[i]:<12.1f} {inv_pct:<13.1f}%')

# ─── 四、营运效率 ───
print()
print(L)
print('  四、投入产出与营运效率')
print(L)
print(f'  {"年份":<6} {"经营资产收益率":<18} {"金融资产收益率":<18} {"ROE":<10} {"存货周转":<10} {"每元销售投入":<14}')
for i in range(n):
    print(f'  {years[i]:<6} {op_roi[i]:<18.2f} {fin_roi[i]:<18.2f} {roe[i]:<10.2f} {cost[i]/avg_inv[i]:<10.2f} {ti[i]/rev[i]:<14.4f}')

# ─── 五、现金流 ───
print()
print(L)
print('  五、现金流验证')
print(L)
print(f'  {"年份":<6} {"经营CF(亿)":<12} {"投资CF(亿)":<12} {"筹资CF(亿)":<12} {"FCF(亿)":<12} {"净现比":<10} {"资本支出":<10} {"保全性":<10} {"扩张性":<10} {"模式":<10}')
for i in range(n):
    print(f'  {years[i]:<6} {op_cf[i]:<12.1f} {inv_cf[i]:<12.1f} {fin_cf[i]:<12.1f} {fcf[i]:<12.1f} {cf_ratio[i]:<10.2f} {capex[i]:<10.1f} {maint[i]:<10.1f} {expand[i]:<10.1f} {cf_patterns[i]:<10}')

# ════════════════════════════════════════
# 深度分析文本 — 数据驱动
# ════════════════════════════════════════

print()
print(B)
print(f'  一、盈利质量分析 — {company_name}')
print(B)
print()

# ── 1.1 营收趋势 ──
print('  1.1 营收趋势')
print('  ' + '-' * 80)
cum_rev = (rev[n-1] / rev[0] - 1) * 100
print(f'  近{n}年营收从{rev[0]:.0f}亿增至{rev[n-1]:.0f}亿，累计增长{cum_rev:.1f}%。')
if rev_gr[n-1] is not None:
    if rev_gr[n-1] > 0:
        print(f'  最新年份({years[n-1]})营收增长{rev_gr[n-1]:.1f}%，保持增长态势。')
    else:
        print(f'  最新年份({years[n-1]})营收增长{rev_gr[n-1]:.1f}%，出现下滑需关注。')
if n >= 4 and cagr_r[n-1] is not None:
    print(f'  3年CAGR为{cagr_r[n-1]:.1f}%，反映中期增长动力。')
print()

# ── 1.2 利润结构纯度 ──
print('  1.2 利润结构纯度（郭永清核心关注）')
print('  ' + '-' * 80)
recent_op_pcts = []
recent_fin_pcts = []
for i in range(max(0, n-3), n):
    total = op_profit[i] + fin_income[i] + long_inv[i]
    if total > 0:
        recent_op_pcts.append(op_profit[i] / total * 100)
        recent_fin_pcts.append(fin_income[i] / total * 100)
avg_op_pct = np.mean(recent_op_pcts) if recent_op_pcts else 0
avg_fin_pct = np.mean(recent_fin_pcts) if recent_fin_pcts else 0
print(f'  近3年经营利润占比均值{avg_op_pct:.1f}%，金融收益占比均值{avg_fin_pct:.1f}%。')
if avg_op_pct > 90:
    print(f'  利润高度集中于主业，是"纯粹"的利润结构。')
elif avg_op_pct > 70:
    print(f'  利润主要来自主业，结构较为健康。')
else:
    print(f'  金融收益占比偏高，需关注利润来源的可持续性。')
# 归母 vs 扣非差异
np_diffs = []
for i in range(n):
    if parent_np[i] and deducted[i] and parent_np[i] != 0:
        np_diffs.append(abs(parent_np[i] - deducted[i]) / parent_np[i] * 100)
avg_diff = np.mean(np_diffs) if np_diffs else 0
if avg_diff < 1:
    print(f'  归母净利润与扣非净利润高度一致(差异<1%)，无调节利润嫌疑。')
elif avg_diff < 5:
    print(f'  归母净利润与扣非净利润差异{avg_diff:.1f}%，处于合理范围。')
else:
    print(f'  归母净利润与扣非净利润差异{avg_diff:.1f}%，需关注非经常性损益影响。')
print()

# ── 1.3 经营利润计算 ──
print('  1.3 经营利润计算（郭永清式）')
print('  ' + '-' * 80)
print(f'  经营利润 = 营收 - 成本 - 税金 - 期间费用 - 资产减值损失')
for i in range(n):
    print(f'  {years[i]}: {rev[i]:.1f} - {cost[i]:.1f} - {tax[i]:.1f} - {period_sum[i]:.1f} - {impair[i]:.1f} = {op_profit[i]:.1f}亿')
print()
avg_core = np.mean(core_m[-(min(3,n)):])
print(f'  核心利润率(经营利润率)近{min(3,n)}年均值{avg_core:.1f}%，', end='')
if avg_core > 40:
    print(f'盈利能力极强。')
elif avg_core > 20:
    print(f'盈利能力良好。')
elif avg_core > 10:
    print(f'盈利能力一般。')
else:
    print(f'盈利能力偏弱，需关注成本管控。')
print(f'  这意味着每100元收入中约有{avg_core:.0f}元是经营利润。')

print()
print(B)
print(f'  二、竞争壁垒与护城河分析 — {company_name}')
print(B)
print()

# ── 2.1 毛利率分析 ──
print('  2.1 毛利率分析')
print('  ' + '-' * 80)
latest_gm = gm[-1]
avg_gm = np.mean(gm)
print(f'  毛利率近{n}年均值{avg_gm:.1f}%，最新为{latest_gm:.2f}%。')
if latest_gm > 40:
    print(f'  毛利率>40%，符合郭永清"强品牌溢价"标准，具备深厚护城河。')
elif latest_gm > 25:
    print(f'  毛利率在25%-40%之间，具备一定差异化优势。')
elif latest_gm > 15:
    print(f'  毛利率在15%-25%之间，可能属于成本领先型行业。')
else:
    print(f'  毛利率低于15%，竞争激烈或行业特性使然，需关注持续盈利能力。')
cost_ratios = [cost[i]/rev[i]*100 for i in range(n)]
cost_range = max(cost_ratios) - min(cost_ratios)
if cost_range < 3:
    print(f'  营业成本占比稳定在{cost_ratios[-1]:.1f}%±{cost_range:.1f}%，成本控制良好。')
else:
    print(f'  营业成本占比在{cost_ratios[-1]:.1f}%左右，{n}年波动{cost_range:.1f}%，需关注成本变化趋势。')
print()

# ── 2.2 费用结构 ──
print('  2.2 费用结构')
print('  ' + '-' * 80)
pe_recent = pe_r[-1]
print(f'  期间费用率{pe_recent:.1f}%，', end='')
if pe_recent < 15:
    print(f'属于"低费用"水平，成本管控能力强。')
elif pe_recent < 30:
    print(f'属于"中等费用"水平。')
else:
    print(f'属于"高费用"水平，需关注费用管控。')
if sell_r[-1] > 0:
    trend = '需关注推广效率' if sell_r[-1] > 15 else '处于合理水平'
    print(f'  销售费用率{sell_r[-1]:.1f}%，{trend}。')
if admin_r[-1] > 0:
    mark = '管理效率持续提升' if admin_r[-1] < admin_r[0] else ''
    print(f'  管理费用率{admin_r[-1]:.1f}%，{mark}。')
if rd_r[-1] > 0:
    print(f'  研发费用率{rd_r[-1]:.1f}%，体现企业研发投入特征。')
if fin_r[-1] < 0:
    print(f'  财务费用率为负（{fin_r[-1]:.1f}%），利息收入>利息支出，资金充裕。')
elif fin_r[-1] > 0:
    print(f'  财务费用率{fin_r[-1]:.1f}%，存在一定融资成本。')
print()

# ── 2.3 护城河判定 ──
print('  2.3 护城河判定')
print('  ' + '-' * 80)
if latest_gm > 40 and pe_recent < 15:
    print('  \u2713 高毛利率(>40%) + 低费用率(<15%) → 典型差异化护城河')
    print('  \u2713 公司具备品牌溢价或技术壁垒，竞争对手难以在价格上挑战')
elif latest_gm > 25:
    print('  \u2713 毛利率>25%，具有一定的差异化优势')
    print('  \u2713 需结合行业地位和竞争格局综合判断护城河深度')
else:
    print('  \u2713 毛利率偏低，可能属于成本领先型竞争策略')
    print('  \u2713 护城河取决于规模效应、技术壁垒或行业准入条件')
if avg_op_pct > 90:
    print('  \u2713 经营利润占比高，主业聚焦度强')
if id_rate[-1] < 10:
    print('  \u2713 低负债运营，财务稳健')

print()
print(B)
print(f'  三、资产资本结构与财务风险分析 — {company_name}')
print(B)
print()

# ── 3.1 资本结构特征 ──
print('  3.1 资本结构特征')
print('  ' + '-' * 80)
latest_idr = id_rate[-1]
print(f'  有息负债率为{latest_idr:.1f}%', end='')
if latest_idr < 1:
    print('——几乎没有银行借款或应付债券。')
elif latest_idr < 20:
    print('，杠杆水平较低。')
elif latest_idr < 50:
    print('，杠杆水平适中。')
else:
    print('，杠杆水平较高需关注。')
print(f'  金融资产从{fin_assets[0]:.0f}亿至{fin_assets[-1]:.0f}亿', end='')
if fin_assets[-1] > fin_assets[0]:
    print('，呈增长趋势。')
else:
    print('。')
if cash_eq[-1] is not None:
    print(f'  货币资金{cash_eq[-1]:.0f}亿，保持高位。')
print()

# ── 3.2 周转性经营投入 ──
print('  3.2 周转性经营投入分析')
print('  ' + '-' * 80)
for i in range(n):
    inv_pct = inv[i] / op_asset_list[i] * 100 if op_asset_list[i] else 0
    print(f'  {years[i]}: 存货{inv[i]:.1f}亿 = 营运资产的{inv_pct:.0f}%')
print()
latest_ti = ti[-1]
if latest_ti > 0:
    inv_share = inv[-1] / op_asset_list[-1] * 100 if op_asset_list[-1] else 0
    print(f'  周转性经营投入为正({latest_ti:+.0f}亿)', end='')
    if inv_share > 50:
        print(f'，存货占营运资产{inv_share:.0f}%为主因。')
        if latest_gm > 40:
            print(f'  高毛利率行业特性：存货通常为可售商品/在产品，并非资金占用风险。')
        else:
            print(f'  存货占比较高，需关注存货周转和跌价风险。')
    else:
        print(f'，为正常经营投入。')
elif latest_ti < 0:
    print(f'  周转性经营投入为负({latest_ti:+.0f}亿)，占用上下游资金，体现供应链议价能力。')
else:
    print(f'  周转性经营投入接近为零。')
# 营运负债分析
latest_op_liab = op_liab_list[-1]
print(f'  营运负债{latest_op_liab:.0f}亿（应付+合同负债+应交税费+应付薪酬），体现经营议价能力。')
print()

# ── 3.3 偿债风险 ──
print('  3.3 真实偿债风险')
print('  ' + '-' * 80)
latest_assets = total_assets[-1]
latest_liab = total_liab[-1]
liab_ratio = latest_liab / latest_assets * 100 if latest_assets else 0
print(f'  有息负债率{latest_idr:.1f}% + 资产负债率{liab_ratio:.1f}%', end='')
if latest_idr < 10:
    print('（主要为无息负债）')
else:
    print()
cash_cover = cash_eq[-1] / latest_liab if cash_eq[-1] and latest_liab else 0
if latest_idr < 1 and cash_cover > 0.5:
    print(f'  货币资金{cash_eq[-1]:.0f}亿可覆盖全部负债{latest_liab:.0f}亿(覆盖率{cash_cover:.2f}倍)')
    print(f'  结论：零偿债风险，财务状况极其稳健')
elif latest_idr < 20 and cash_cover > 0.3:
    print(f'  货币资金{cash_eq[-1]:.0f}亿对负债覆盖率{cash_cover:.2f}倍，偿债风险较低')
    print(f'  结论：偿债能力良好')
elif latest_idr < 50:
    print(f'  结论：偿债风险总体可控，需关注现金流对利息的覆盖能力')
else:
    print(f'  结论：负债水平较高，需密切关注偿债能力')

print()
print(B)
print(f'  四、营运效率分析 — {company_name}')
print(B)
print()

# ── 4.1 经营资产收益率 ──
print('  4.1 经营资产收益率（核心引擎）')
print('  ' + '-' * 80)
latest_op_roi = op_roi[-1]
first_op_roi = op_roi[0]
print(f'  经营资产收益率从{first_op_roi:.1f}%至{latest_op_roi:.1f}%', end='')
if latest_op_roi > first_op_roi:
    print('，呈上升趋势。')
else:
    print('。')
print(f'  每100元经营资产能创造约{latest_op_roi:.0f}元经营利润。')
if latest_op_roi > 20:
    print(f'  这是极高的资产效率——一般优秀制造业企业为10-20%。')
elif latest_op_roi > 10:
    print(f'  资产效率处于良好水平，接近或超过一般制造业优秀标准(10-20%)。')
elif latest_op_roi > 5:
    print(f'  资产效率一般，需要提升经营资产利用效率。')
else:
    print(f'  资产效率偏低，需优化资产配置或审视业务模式。')
print()

# ── 4.2 金融资产收益率 ──
print('  4.2 金融资产收益率')
print('  ' + '-' * 80)
latest_fin_roi = fin_roi[-1]
print(f'  金融资产收益率{latest_fin_roi:.1f}%。')
if latest_op_roi > latest_fin_roi * 2:
    print(f'  经营资产收益率({latest_op_roi:.1f}%)远超金融资产收益率({latest_fin_roi:.1f}%)，')
    print(f'  说明资金应优先投入经营而非金融理财。')
elif latest_op_roi > latest_fin_roi:
    print(f'  经营回报({latest_op_roi:.1f}%)高于金融回报({latest_fin_roi:.1f}%)，经营仍是主要价值来源。')
else:
    print(f'  金融回报({latest_fin_roi:.1f}%)甚至高于经营回报({latest_op_roi:.1f}%)，需关注主业盈利能力。')
print()

# ── 4.3 周转效率 ──
print('  4.3 周转效率')
print('  ' + '-' * 80)
avg_inv_turn = np.mean([cost[i]/avg_inv[i] for i in range(n) if avg_inv[i]])
inv_years = avg_inv_turn / 1 if avg_inv_turn > 0 else 0
if inv_years > 0:
    print(f'  存货周转率{avg_inv_turn:.2f}次/年', end='')
    if inv_years < 1:
        print(f' ≈ {1/avg_inv_turn:.1f}年周转一次', end='')
    print('。')
# 应收账款分析
ar_ratio = ar[-1] / rev[-1] * 100 if ar[-1] and rev[-1] else 0
if ar_ratio < 0.5:
    print(f'  应收账款几乎为零(占营收{ar_ratio:.2f}%)，回款模式极佳。')
else:
    print(f'  应收账款{ar[-1]:.1f}亿(占营收{ar_ratio:.1f}%)，需关注回收风险。')
latest_roe = roe[-1]
first_roe = roe[0]
print(f'  ROE从{first_roe:.1f}%至{latest_roe:.1f}%', end='')
if latest_roe > first_roe:
    if latest_idr < 5:
        print(f'，在低杠杆下实现——盈利能力驱动。')
    else:
        print(f'，盈利能力良好。')
else:
    print(f'。')

print()
print(B)
print(f'  五、现金流分析 — {company_name}')
print(B)
print()

# ── 5.1 现金流特征 ──
print('  5.1 现金流特征')
print('  ' + '-' * 80)
for i in range(n):
    print(f'  {years[i]}: 经营CF={op_cf[i]:.1f}亿  投资CF={inv_cf[i]:.1f}亿  筹资CF={fin_cf[i]:.1f}亿')
print()
op_cf_sum = sum(filter(None, op_cf))
fcf_sum = sum(filter(None, fcf))
capex_sum = sum(filter(None, capex))
print(f'  {n}年累计经营现金流：{op_cf_sum:.0f}亿')
print(f'  {n}年累计自由现金流(FCF)：{fcf_sum:.0f}亿')
if op_cf_sum > 0:
    print(f'  {n}年累计资本支出：{capex_sum:.0f}亿（占经营CF的{capex_sum/op_cf_sum*100:.1f}%）')
print()

# ── 5.2 净现比分析 ──
print('  5.2 净现比分析')
print('  ' + '-' * 80)
for i in range(n):
    print(f'  {years[i]}: 净利润{net_p[i]:.1f}亿 vs 经营CF{op_cf[i]:.1f}亿 = 净现比{cf_ratio[i]:.2f}')
print()
mean_cf = np.mean([v for v in cf_ratio if v is not None])
cf_gt1 = sum(1 for v in cf_ratio if v is not None and v > 1)
print(f'  净现比{n}年均值为{mean_cf:.2f}，{cf_gt1}/{n}年>1。')
if mean_cf > 1:
    print(f'  经营现金流充裕，利润质量高。')
elif mean_cf > 0.7:
    print(f'  经营现金流与利润基本匹配。')
else:
    print(f'  净现比偏低，需关注利润的现金实现能力。')
print()

# ── 5.3 现金流模式 ──
print('  5.3 现金流模式')
print('  ' + '-' * 80)
print(f'  近{n}年现金流模式分布：')
mode_counts = {}
for p in cf_patterns:
    mode_counts[p] = mode_counts.get(p, 0) + 1
for mode, cnt in sorted(mode_counts.items(), key=lambda x: -x[1]):
    print(f'    {mode}: {cnt}/{n}年')
print()
# 描述最新模式
latest_mode = cf_patterns[-1]
op_pos = sum(1 for v in op_cf if v and v > 0)
inv_neg = sum(1 for v in inv_cf if v and v < 0)
fin_neg = sum(1 for v in fin_cf if v and v < 0)
print(f'  经营CF：{op_pos}/{n}年为正（主业造血能力{"强劲" if op_pos == n else "一般"}）')
print(f'  投资CF：{inv_neg}/{n}年为负（再投资需求{"持续" if inv_neg == n else "波动"}）')
print(f'  筹资CF：{fin_neg}/{n}年为负（分回报股东趋势{"明显" if fin_neg == n else "不明确"}）')
print(f'  \u2192 最新模式：{latest_mode}')
if latest_mode == '成熟金牛':
    print(f'    最优现金流组合：经营造血+投资扩张+回报股东')

print()
print(B)
print(f'  扫雷四步法验证 — {company_name}')
print(B)
print()

# ── 第一步：自由现金流验金石 ──
fcf_pos = sum(1 for v in fcf if v is not None and v > 0)
print(f'  [第一步] 自由现金流验金石')
print(f'  {n}年中{fcf_pos}年FCF>0(累计{fcf_sum:.0f}亿) 净现比均值{mean_cf:.2f}，{cf_gt1}/{n}年>1')
if fcf_pos == n and mean_cf > 0.8:
    print(f'  \u2192 通过。FCF持续为正，利润质量高。')
elif fcf_pos >= n // 2:
    print(f'  \u2192 基本通过。多数年份FCF为正。')
else:
    print(f'  \u2192 需关注。FCF多数年份为负，现金流状况需改善。')
print()

# ── 第二步：周转性经营投入 ──
if latest_ti < 0:
    print(f'  [第二步] 供应链霸权检验')
    print(f'  周转性经营投入{latest_ti:+.0f}亿(负值=占用上下游资金)')
    print(f'  \u2192 供应链议价能力强，占用供应商/客户资金。')
else:
    print(f'  [第二步] 周转性经营投入检验')
    ti_note = f'存货占比{inv_share:.0f}%' if inv_share > 50 else ''
    print(f'  周转性经营投入{latest_ti:+.0f}亿({"主因：" + ti_note if ti_note else "正常经营投入"})')
    if inv_share > 50:
        print(f'  \u2192 需结合行业特性解读。存货占比高不代表弱势，需看存货性质(产成品/原材料/在产品)。')
    else:
        print(f'  \u2192 需结合行业特性综合评估。')
print()

# ── 第三步：护城河检验 ──
print(f'  [第三步] 护城河检验')
print(f'  经营资产收益率{latest_op_roi:.1f}% vs 有息负债率{latest_idr:.1f}%')
if latest_idr < 5 and latest_op_roi > 20:
    print(f'  \u2192 低负债+超高回报率=极深护城河')
elif latest_idr < 5:
    print(f'  \u2192 低负债运营，财务安全。')
elif latest_op_roi > latest_idr * 2:
    print(f'  \u2192 经营回报({latest_op_roi:.1f}%)远高于债务成本({latest_idr:.1f}%)，杠杆运用有效。')
else:
    print(f'  \u2192 需关注偿债能力与回报率的匹配关系。')
print()

# ── 第四步：差异化战略验证 ──
print(f'  [第四步] 差异化战略验证')
if latest_gm > 40:
    gm_verdict = '强品牌溢价 ✓'
elif latest_gm > 25:
    gm_verdict = '差异化优势 ✓'
else:
    gm_verdict = '成本领先/需关注'
print(f'  毛利率{latest_gm:.1f}%({gm_verdict})', end='')
if pe_recent < 15:
    print(f' + 期间费用率{pe_recent:.1f}%(<15%费用控制优秀)', end='')
elif pe_recent < 30:
    print(f' + 期间费用率{pe_recent:.1f}%(费用合理)', end='')
else:
    print(f' + 期间费用率{pe_recent:.1f}%(费用偏高)', end='')
print()
if latest_gm > 40 and pe_recent < 15:
    print(f'  \u2192 教科书级差异化成功案例')
elif latest_gm > 25:
    print(f'  \u2192 差异化战略基本成型')
else:
    print(f'  \u2192 需审视竞争战略与行业定位')
print()

# ════════════════════════════════════════
# 动态星级评分
# ════════════════════════════════════════
STAR_F = "\u2605"
STAR_E = "\u2606"

def rating_str(n_stars):
    return STAR_F * n_stars + STAR_E * (5 - n_stars)

# 维度1: 盈利质量
score_1 = 0
if avg_core > 30: score_1 += 2
elif avg_core > 15: score_1 += 1
if cum_rev > 20: score_1 += 1
if rev_gr[-1] is not None and rev_gr[-1] > 0: score_1 += 1
if avg_diff < 2: score_1 += 1
s1 = min(5, score_1 + 1)  # base 1 star

# 维度2: 竞争壁垒
score_2 = 0
if latest_gm > 40: score_2 += 3
elif latest_gm > 25: score_2 += 2
elif latest_gm > 15: score_2 += 1
if pe_recent < 10: score_2 += 2
elif pe_recent < 20: score_2 += 1
s2 = min(5, score_2)

# 维度3: 资产资本结构
score_3 = 0
if latest_idr < 1: score_3 += 3
elif latest_idr < 20: score_3 += 2
elif latest_idr < 50: score_3 += 1
if cash_cover > 0.5: score_3 += 1
if latest_idr < 30: score_3 += 1
s3 = min(5, score_3)

# 维度4: 投入产出效率
score_4 = 0
if latest_op_roi > 20: score_4 += 3
elif latest_op_roi > 10: score_4 += 2
elif latest_op_roi > 5: score_4 += 1
if latest_op_roi > latest_fin_roi * 3: score_4 += 1
if latest_roe > 15: score_4 += 1
s4 = min(5, score_4)

# 维度5: 现金流验证
score_5 = 0
if fcf_pos == n: score_5 += 2
elif fcf_pos >= n // 2: score_5 += 1
if mean_cf > 1: score_5 += 2
elif mean_cf > 0.7: score_5 += 1
if latest_mode == '成熟金牛': score_5 += 1
s5 = min(5, score_5)

total_score = (s1 + s2 + s3 + s4 + s5) / 5
total_stars = round(total_score)

# 维度说明
desc_1 = f'核心利润率{avg_core:.0f}%' + (f'，营收{"增长" if rev_gr[-1] and rev_gr[-1] > 0 else "下滑"}中' if rev_gr[-1] else '')
desc_2 = f'{latest_gm:.0f}%毛利率+{pe_recent:.1f}%费用率'
desc_3 = f'有息负债率{latest_idr:.1f}%' + (f'，现金覆盖{cash_cover:.2f}倍' if cash_eq[-1] else '')
desc_4 = f'{latest_op_roi:.1f}%经营资产收益率'
desc_5 = f'FCF{fcf_pos}/{n}年为正' + (f'，净现比{mean_cf:.2f}' if mean_cf else '')

print(B)
print(f'  综合评价：{company_name} \u2014 郭永清框架评分')
print(B)
print(f'  {"维度":<20} {"评分":<10} {"说明"}')
print(f'  {"":-<80}')
print(f'  {"盈利质量与成长性":<20} {rating_str(s1):<10} {desc_1}')
print(f'  {"竞争壁垒与成本管控":<20} {rating_str(s2):<10} {desc_2}')
print(f'  {"资产资本结构":<20} {rating_str(s3):<10} {desc_3}')
print(f'  {"投入产出效率":<20} {rating_str(s4):<10} {desc_4}')
print(f'  {"现金流验证":<20} {rating_str(s5):<10} {desc_5}')
print()
half_star = STAR_F * total_stars + (STAR_E * (5 - total_stars) if total_stars < 5 else '')
print(f'  {STAR_F * 5} 综合评级：{rating_str(total_stars)}（{total_score:.1f}/5.0星）')
print()
print(f'  核心结论：')
print(f'  {company_name}在郭永清五维框架下整体表现', end='')
if total_score >= 4.5:
    print(f'极为优秀，是A股中符合"好公司"标准的典范。')
elif total_score >= 4:
    print(f'优秀，各项指标均较为出色。')
elif total_score >= 3:
    print(f'良好，多数维度表现稳健。')
elif total_score >= 2:
    print(f'一般，部分维度存在改进空间。')
else:
    print(f'偏弱，需全面审视经营战略和财务状况。')
# 亮点与关注点
highlights = []
concerns = []
if s1 >= 4: highlights.append('盈利质量优秀')
elif s1 <= 2: concerns.append('盈利质量需改善')
if s2 >= 4: highlights.append('护城河深厚')
elif s2 <= 2: concerns.append('竞争优势待加强')
if s3 >= 4: highlights.append('财务结构稳健')
elif s3 <= 2: concerns.append('财务风险偏高')
if s4 >= 4: highlights.append('运营效率突出')
elif s4 <= 2: concerns.append('运营效率偏低')
if s5 >= 4: highlights.append('现金流充裕')
elif s5 <= 2: concerns.append('现金流需关注')
if highlights:
    print(f'  \u2713 亮点：{"、".join(highlights)}')
if concerns:
    print(f'  \u25B3 关注：{"、".join(concerns)}')
