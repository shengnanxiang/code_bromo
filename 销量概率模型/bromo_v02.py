# -*- coding: utf-8 -*-
"""
Bromo 销量概率分布模型 v0.2 —— 基于 AiKen v0.5 参数体系（核心对标带校准版）
==========================================================
移植原则（2026-11-30，任务 bromo-sales-model-v02）：
  [1] 结构严格忠于 prototype_v05.py 五段：RCF+漏斗先验 → Bass 拼接 → 财务层 → 杠杆 → Checkpoint
  [2] 采用 AiKen v0.5 参数体系（m=9.5万/σ0.80 核心对标带校准）作为 Bromo 基线
  [3] Bromo 参数调整：
      · m 先验：基于 ¥1299 价位渗透比重新推导（v0.5 基线 9.5万 × 渗透比 0.41 ≈ 3.9万，σ 合成 0.82）
      · q 先验：硬件质感晒点更强，中心 +0.04（沿用 v0.1 口径，硬件定义未变）
      · BOM：1/1.28" 路线 A 口径，2026-11-30 用户确认中值 450（原建模中值 400）
      · 漏斗/预算：继承 v0.5（同一投放团队、同类受众）
  [4] 每处偏离 v0.5 的参数均有业务依据，详见《bromo_v02_结果摘要.md》参数审计表
  [5] 2026-11-30 更新（leader 指令·用户确认口径）：BOM 三角中值 400→450，
      上限相应调整为 550（下限 349 不变），m/q/漏斗/销量分布完全不变，
      仅财务读数随 BOM 上移——对比表见结果摘要末尾附录
财务口径：
  ASP = 1299 × 0.975 = 1266.5（含税，渠道混合折算，同 AiKen 487.3/499 之法）
  BOM = 三角(349, 450, 550)（用户确认中值 450，2026-11-30）
        下限 349 沿用供应链路线 A 下限（AiKen 250 + sensor 30 + 其他 69）
        上限 550 = 路线 A 上限 462 + 预览屏 30 + NRE 摊销 8 + 机动 50（覆盖未计价项）
        原建模口径三角(349, 400, 462)（供应链路线 A，未含屏幕/NRE 摊销）
  销售费用率双口径：30%（AiKen 对照）vs 25%（Bromo 财务拐点新口径）
  NRE = 三角(75, 177.06, 216) 万（模式 B 区间，模式点锚 Budget.xlsx estimate-261104）
"""
import sys
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np

rng = np.random.default_rng(20261130)
N_SIM = 8000
T_MONTHS = 36

# ============ [1] RCF + 实测先验（Bromo v0.2 口径） ============
# m：基于 AiKen v0.5 核心对标带校准基线（9.5万/σ0.80），按 ¥1299 价位渗透比推导
#    ¥1299 价位带对标：
#    · Kodak Mini Shot 3 Retro（¥1269）：年销 1-3 万台 → m 下界证据（v0.5 已降为观察证据）
#    · instax mini 90 高端线（¥1100-1400）：年销估 8-15 万台 → m 上界证据【行业观察】
#    · 松典白牌 1000-1500 元档：年销 1.5-4 万 → m 中位附近证据【行业观察，待电商数据核验】
#    · X100VI 京东预约 100 万+ 说明上探需求存在但 4k+ 客单才承接（v0.1 已引）
#    渗透比沿用 v0.1 口径 0.41（0.30-0.50 带内中值附近，instax mini 高低价款分层
#    + 松典白牌对标带交叉验证）；仅切换基线：9.5万 × 0.41 ≈ 3.9万
#    σ 合成推导：AiKen v0.5 基线 σ0.80 + 渗透比换算不确定性（0.30-0.50 带，
#    对数 σ≈0.16），方差合成 σ = sqrt(0.80²+0.16²) ≈ 0.82
#    （比 v0.1 的 σ0.85 收窄——v0.5 基线证据密度传导；比机械继承 0.80 略宽——
#     Bromo ¥1299 对标带证据稀疏于 AiKen 核心带，渗透比换算本身有不确定性）
m_prior = rng.lognormal(mean=np.log(39_000), sigma=0.82, size=N_SIM)

# q：v0.5 基线 0.42/σ0.10 → Bromo 硬件质感晒点更强（金属机身、氙灯、旁轴形态）
#    上调幅度沿用 v0.1 口径（中心 +0.04，σ +0.01）：
#    · 依据：CCD 复古潮小红书 165 万+ 笔记、抖音复古器材年销 7500 万 +170% 同比
#      持续验证品类传染强度；AiKen 先行上市 6-12 个月建立品类认知，Bromo 继承声量
#    · 不再进一步上调的原因：v0.1 与 v0.2 之间 Bromo 硬件定义未变（同样的氙灯/
#      旁轴/金属质感），且任务输入明确「影像有升级但非质的飞跃」——q 是产品属性
#      参数，属性未变则不漂移；无新增依据的参数上调在评审中不可辩护
q_prior = np.clip(rng.normal(0.46, 0.11, size=N_SIM), 0.20, 0.72)

# 预算：财务拐点纪律 + 阵列联合投放摊薄 → P50 155万→120万（-23%）【假设】
#       与 v0.1 保持一致
B_budget = rng.triangular(600_000, 1_200_000, 2_000_000, size=N_SIM)  # 6 个月

# 漏斗三参数整体继承 v0.5（同一投放团队/同类受众；S1 ￥1799 实测锚定对 ￥1299 品仍偏保守）
CPM = rng.triangular(38, 45, 65, size=N_SIM)
CTR = rng.triangular(0.018, 0.023, 0.030, size=N_SIM)
CVR = rng.triangular(0.009, 0.014, 0.022, size=N_SIM)

exposure = B_budget / CPM * 1000
clicks = exposure * CTR
s6_raw = clicks * CVR
s6 = np.minimum(s6_raw, m_prior * 0.55)

# ============ [2] Bass 拼接（结构同 v0.5） ============
def bass_cum_year(m, p, q, t_year):
    t = np.asarray(t_year, dtype=float)
    denom = 1 + (q / p) * np.exp(-(p + q) * t)
    return m * (1 - np.exp(-(p + q) * t)) / denom

def solve_p(m, q, s6_target):
    lo = np.full_like(m, 1e-5)
    hi = np.full_like(m, 1.2)
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        too_small = bass_cum_year(m, mid, q, 0.5) < s6_target
        lo = np.where(too_small, mid, lo)
        hi = np.where(too_small, hi, mid)
    return 0.5 * (lo + hi)

p_solved = solve_p(m_prior, q_prior, s6)
t_year = np.arange(1, T_MONTHS + 1) / 12.0
paths = bass_cum_year(m_prior[:, None], p_solved[:, None], q_prior[:, None], t_year[None, :])
y1 = paths[:, 11]
y3 = paths[:, 35]

pct = lambda a, q_: float(np.percentile(a, q_))
prob = lambda a, th: float((a >= th).mean())

print("=" * 66)
print("Bromo 销量概率分布模型 v0.2（1299 定价 · 基于 AiKen v0.5 参数体系）· %d 次模拟" % N_SIM)
print("=" * 66)
print(f"\n【漏斗参数 v0.2（继承 v0.5）】")
print(f"  CPM: 三角(38,45,65) P50={pct(CPM,50):.0f}  ← 继承 v0.5（同投放团队/受众）")
print(f"  CTR: 三角(1.8%,2.3%,3.0%) P50={pct(CTR,50)*100:.2f}%  ← 继承")
print(f"  CVR: 三角(0.9%,1.4%,2.2%) P50={pct(CVR,50)*100:.2f}%  ← 继承（S1 ￥1799 实测锚定对 1299 仍保守）")
print(f"  预算(6月): 三角(60,120,200)万 P50={pct(B_budget,50)/1e4:.0f}万  ← 财务拐点纪律下修 23%【假设】")
print(f"  m 先验: lognormal(3.9万, σ0.82)  ← AiKen v0.5 基线 9.5万 × 渗透比 0.41【假设】")
print(f"  q 先验: N(0.46,0.11) clip[0.20,0.72]  ← v0.5 中心 +0.04【假设】")

print(f"\n【首年销量分布】")
print(f"  P5={pct(y1,5):,.0f}  P10={pct(y1,10):,.0f}  P20={pct(y1,20):,.0f}  P25={pct(y1,25):,.0f}  P50={pct(y1,50):,.0f}  P75={pct(y1,75):,.0f}  P90={pct(y1,90):,.0f}  P95={pct(y1,95):,.0f}")
print(f"\n【三年累计】")
print(f"  P5={pct(y3,5):,.0f}  P10={pct(y3,10):,.0f}  P20={pct(y3,20):,.0f}  P25={pct(y3,25):,.0f}  P50={pct(y3,50):,.0f}  P75={pct(y3,75):,.0f}  P90={pct(y3,90):,.0f}  P95={pct(y3,95):,.0f}")

print(f"\n【三档锚（P20/P50/P90 · 正式口径 · 2026-11-30 用户裁决调整）】")
print(f"  Worst=P20: 首年 {pct(y1,20):,.0f}（月销≈{pct(y1,20)/12:,.0f}）  三年 {pct(y3,20):,.0f}")
print(f"  Normal=P50: 首年 {pct(y1,50):,.0f}（月销≈{pct(y1,50)/12:,.0f}）  三年 {pct(y3,50):,.0f}")
print(f"  Best=P90: 首年 {pct(y1,90):,.0f}（月销≈{pct(y1,90)/12:,.0f}）  三年 {pct(y3,90):,.0f}")
print(f"\n【P10 参考读数（原 v0.2 正式锚位，供保守参考）】")
print(f"  Worst=P10: 首年 {pct(y1,10):,.0f}（月销≈{pct(y1,10)/12:,.0f}）  三年 {pct(y3,10):,.0f}")

print(f"\n【关键概率】")
for th in [5_000, 10_000, 30_000]:
    print(f"  P(首年≥{th:,})={prob(y1,th)*100:.1f}%")
for th in [30_000, 50_000, 100_000]:
    print(f"  P(三年≥{th:,})={prob(y3,th)*100:.1f}%")

# ============ [3] 财务层（双口径：30% 对照 vs 25% 财务拐点） ============
ASP_TAXINC = 1266.5          # 1299 × 0.975（官旗/渠道/线下混合折算，同 AiKen 487.3/499 之法）
ASP_NOTAX = ASP_TAXINC / 1.13

# BOM 分布：基于 1/1.28" 路线 A 口径
# AiKen 250 + 1/1.28" sensor 增量 30-80 + 其他硬件增量 69-132
# 其他硬件增量来源（供应链评估报告 §4.2，路线 A 口径）：
#   镜头本体（轻定制 10mm 焦距/像圈≥12.4mm）：+10-25
#   近拍镜片 + 位移机构：+5-10
#   镜头环三档机构：+4.9-8.7
#   框线显示模块：+4-8
#   取景器本体（玻塑混合）：+8-25
#   氙灯总成（灯管+升压+触发+电容+反光罩+弹出结构）：+6-11
#   氙灯驱动电路：+3-5
#   机械结构件（拨杆+M3锥螺纹+冷靴+金属件）：+8-20
#   双仓电源增量：+4-16
#   ISP/SoC 匹配 50MP 数据流余量：+5-15
#   其他硬件合计：≈ +69-132（下限取保守值，上限取供应链报告上限）
# 注意：供应链评估后路线已调整为 B（1/1.56"），sensor 增量降至 15-30，BOM 可下修
# 2026-11-30 用户确认 BOM 中值 450（原建模中值 400）→ 三角(349, 450, 550)
#   下限 349 沿用供应链路线 A 下限（AiKen 250 + sensor 30 + 其他 69）
#   上限 550 = 路线 A 上限 462 + 预览屏 30 + NRE 摊销 8 + 机动 50（覆盖未计价项）
#   原建模口径三角(349, 400, 462)（供应链路线 A，未含屏幕/NRE 摊销）
BOM_TRI = rng.triangular(349.0, 450.0, 550.0, size=N_SIM)

# NRE 分布：【假设】模式 B 区间 75-216 万（任务口径 75-470 万弹性区间按模式 B 下限建模），
#           模式点锚 Budget.xlsx 177.06 万（estimate-261104）
NRE_TRI = rng.triangular(750_000.0, 1_770_600.0, 2_160_000.0, size=N_SIM)

cm_a = ASP_NOTAX * (1 - 0.30) - BOM_TRI   # 口径 A：AiKen 30% 对照
cm_b = ASP_NOTAX * (1 - 0.25) - BOM_TRI   # 口径 B：Bromo 财务拐点 25%【假设】

print(f"\n【财务层 v0.2（ASP 含税 1266.5 / 不含税 {ASP_NOTAX:.1f} · BOM 三角(349,450,550)（用户确认中值 450，2026-11-30）· NRE 三角(75,177,216)万【假设】）】")
print(f"  原建模口径: BOM 三角(349,400,462)（供应链路线 A，未含屏幕/NRE 摊销）")
for tag, cm in [("口径A·30%费用率（AiKen 对照）", cm_a), ("口径B·25%费用率（财务拐点）【假设】", cm_b)]:
    y1_cm = y1 * cm
    inv_cov = y1_cm / NRE_TRI
    y3_cm = y3 * cm
    pnl3 = y3_cm - NRE_TRI
    print(f"\n  -- {tag} --")
    print(f"  单台净贡献: P50={pct(cm,50):.0f} 元（P10-P90: {pct(cm,10):.0f} ~ {pct(cm,90):.0f}）")
    print(f"  首年NRE覆盖率三档: Worst {pct(inv_cov,20)*100:.0f}% | Normal {pct(inv_cov,50)*100:.0f}% | Best {pct(inv_cov,90)*100:.0f}%")
    print(f"  P(首年覆盖≥100%)={prob(inv_cov,1.0)*100:.1f}%  P(三年转正)={prob(pnl3,0)*100:.1f}%")

# ============ [3b] 月度分位数表（P20/P50/P90）===========
# 月度销量 = Bass 累计销量路径差分（第1月直接用累计，其余=当月-上月）
monthly = np.zeros((N_SIM, T_MONTHS), dtype=float)
monthly[:, 0] = paths[:, 0]
monthly[:, 1:] = np.diff(paths, axis=1)

monthly_p20 = np.percentile(monthly, 20, axis=0)
monthly_p50 = np.percentile(monthly, 50, axis=0)
monthly_p90 = np.percentile(monthly, 90, axis=0)

# 年度累计（独立分位，非月销可加）
def year_cum(months_slice):
    year_sum = np.sum(monthly[:, months_slice], axis=1)
    return np.percentile(year_sum, 20), np.percentile(year_sum, 50), np.percentile(year_sum, 90)

y1_p20, y1_p50, y1_p90 = year_cum(slice(0, 12))
y2_p20, y2_p50, y2_p90 = year_cum(slice(12, 24))
y3_p20, y3_p50, y3_p90 = year_cum(slice(24, 36))

csv_path = r"C:\Users\Nan\Documents\GitHub\code_bromo\销量概率模型\bromo_v02_monthly.csv"
with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
    import csv as _csv
    writer = _csv.writer(f)
    writer.writerow(["月份", "P20_月销", "P50_月销", "P90_月销", "年度", "P20_年累计", "P50_年累计", "P90_年累计"])
    for t in range(T_MONTHS):
        year = t // 12 + 1
        month_in_year = t % 12 + 1
        if (t + 1) % 12 == 0:
            if year == 1:
                writer.writerow([f"第{year}年第{month_in_year}月", f"{monthly_p20[t]:.0f}", f"{monthly_p50[t]:.0f}", f"{monthly_p90[t]:.0f}",
                                f"第{year}年累计", f"{y1_p20:.0f}", f"{y1_p50:.0f}", f"{y1_p90:.0f}"])
            elif year == 2:
                writer.writerow([f"第{year}年第{month_in_year}月", f"{monthly_p20[t]:.0f}", f"{monthly_p50[t]:.0f}", f"{monthly_p90[t]:.0f}",
                                f"第{year}年累计", f"{y2_p20:.0f}", f"{y2_p50:.0f}", f"{y2_p90:.0f}"])
            else:
                writer.writerow([f"第{year}年第{month_in_year}月", f"{monthly_p20[t]:.0f}", f"{monthly_p50[t]:.0f}", f"{monthly_p90[t]:.0f}",
                                f"第{year}年累计", f"{y3_p20:.0f}", f"{y3_p50:.0f}", f"{y3_p90:.0f}"])
        else:
            writer.writerow([f"第{year}年第{month_in_year}月", f"{monthly_p20[t]:.0f}", f"{monthly_p50[t]:.0f}", f"{monthly_p90[t]:.0f}",
                            "", "", "", ""])

print(f"\n[Saved] {csv_path}")

print(f"\n【月度分位数表（P20/P50/P90 · 36 个月逐月）】")
print(f"  前 6 个月 P20/P50/P90:")
for t in range(6):
    print(f"    第{t+1}月: {monthly_p20[t]:.0f} / {monthly_p50[t]:.0f} / {monthly_p90[t]:.0f}")
print(f"  第 7-12 个月 P20/P50/P90:")
for t in range(6, 12):
    print(f"    第{t+1}月: {monthly_p20[t]:.0f} / {monthly_p50[t]:.0f} / {monthly_p90[t]:.0f}")

print(f"\n【年度累计分位数（P20/P50/P90）】")
print(f"  第一年: {y1_p20:.0f} / {y1_p50:.0f} / {y1_p90:.0f}")
print(f"  第二年: {y2_p20:.0f} / {y2_p50:.0f} / {y2_p90:.0f}")
print(f"  第三年: {y3_p20:.0f} / {y3_p50:.0f} / {y3_p90:.0f}")

# 验证：P50 中位数近似可加
print(f"\n【验证：年度 P50 累计 ≈ 月销 P50 累加】")
for yr, s, e, yp50 in [(1, 0, 12, y1_p50), (2, 12, 24, y2_p50), (3, 24, 36, y3_p50)]:
    diff = yp50 - np.sum(monthly_p50[s:e])
    print(f"  第{yr}年 P50 累计: {yp50:.0f}  ≈  月销 P50 累加: {np.sum(monthly_p50[s:e]):.0f}  (差异: {diff:.0f})")
print(f"  注：P20/P90 分位数不满足可加性，P50（中位数）近似可加，差异为正常。")

# BOM 敏感性（用户确认口径 450 vs 原建模口径 400 vs 路线 B 口径 380，三方对比）
print(f"\n【BOM 敏感性（用户确认 450 vs 原建模 400 vs 路线 B 380）】")
print(f"  用户确认口径: BOM 三角(349, 450, 550)（中值 450，2026-11-30 用户确认）")
print(f"    30%口径: 单台净贡献 {ASP_NOTAX*0.70-550:.0f} ~ {ASP_NOTAX*0.70-349:.0f} 元")
print(f"    25%口径: 单台净贡献 {ASP_NOTAX*0.75-550:.0f} ~ {ASP_NOTAX*0.75-349:.0f} 元")
print(f"  原建模口径: BOM 三角(349, 400, 462)（供应链路线 A，未含屏幕/NRE 摊销）")
print(f"    30%口径: 单台净贡献 {ASP_NOTAX*0.70-462:.0f} ~ {ASP_NOTAX*0.70-349:.0f} 元")
print(f"    25%口径: 单台净贡献 {ASP_NOTAX*0.75-462:.0f} ~ {ASP_NOTAX*0.75-349:.0f} 元")
print(f"  路线 B 口径: BOM 三角(339, 380, 432)（1/1.56\"，供应链评估后调整口径）")
print(f"    30%口径: 单台净贡献 {ASP_NOTAX*0.70-432:.0f} ~ {ASP_NOTAX*0.70-339:.0f} 元")
print(f"    25%口径: 单台净贡献 {ASP_NOTAX*0.75-432:.0f} ~ {ASP_NOTAX*0.75-339:.0f} 元")
print(f"  中值上移影响（400→450）: 净贡献中值下降 50 元/台（30%口径 {ASP_NOTAX*0.70-450:.0f} vs {ASP_NOTAX*0.70-400:.0f} 元）")

# ============ [4] 杠杆（预算 ×1.5） ============
s6_b = np.minimum(s6_raw * 1.5, m_prior * 0.55)
p_b = solve_p(m_prior, q_prior, s6_b)
paths_b = bass_cum_year(m_prior[:, None], p_b[:, None], q_prior[:, None], t_year[None, :])
y1_b = paths_b[:, 11]
y3_b = paths_b[:, 35]
best_line = pct(y1, 90)
print(f"\n【杠杆：预算 ×1.5（P50 120万→180万）】")
print(f"  首年 P50 {pct(y1,50):,.0f}→{pct(y1_b,50):,.0f}  P(≥Best {best_line:,.0f}) {prob(y1,best_line)*100:.0f}%→{prob(y1_b,best_line)*100:.0f}%")
print(f"  P(首年≥1万) {prob(y1,10_000)*100:.0f}%→{prob(y1_b,10_000)*100:.0f}%  P(三年≥5万) {prob(y3,50_000)*100:.0f}%→{prob(y3_b,50_000)*100:.0f}%")

# 与 AiKen v0.5 对照
print(f"\n【AiKen v0.5 对照】")
print(f"  首年 P50: 21,827 → {pct(y1,50):,.0f}（{pct(y1,50)/21827:.2f}×）")
print(f"  首年 P10: 14,391 → {pct(y1,10):,.0f}（{pct(y1,10)/14391:.2f}×）")
print(f"  首年 P90: 32,307 → {pct(y1,90):,.0f}（{pct(y1,90)/32307:.2f}×）")
print(f"  三年 P50: 59,832 → {pct(y3,50):,.0f}（{pct(y3,50)/59832:.2f}×）")

# 与 Bromo v0.1 对照
print(f"\n【Bromo v0.1 对照】")
print(f"  首年 P50: 15,820 → {pct(y1,50):,.0f}（{pct(y1,50)/15820:.2f}×）")
print(f"  首年 P10: 9,516 → {pct(y1,10):,.0f}（{pct(y1,10)/9516:.2f}×）")
print(f"  首年 P90: 23,996 → {pct(y1,90):,.0f}（{pct(y1,90)/23996:.2f}×）")
print(f"  三年 P50: 36,000 → {pct(y3,50):,.0f}（{pct(y3,50)/36000:.2f}×）")

# ============ [5] Checkpoint 演示 ============
print(f"\n【Checkpoint 收窄演示（30 天观测 = Normal 月销）】")
s30_obs = pct(y1, 50) / 12
p_hat, q_hat = pct(p_solved, 50), pct(q_prior, 50)
m_grid = np.linspace(10_000, 200_000, 300)
f1 = bass_cum_year(1.0, p_hat, q_hat, 1.0 / 12.0)
mu = m_grid * f1
like = np.exp(-0.5 * ((s30_obs - mu) / (0.35 * mu + 30)) ** 2)
prior_pdf = np.exp(-0.5 * (np.log(m_grid / 39_000) / 0.82) ** 2) / m_grid
post = prior_pdf * like
post /= np.trapezoid(post, m_grid)
prior_n = prior_pdf / np.trapezoid(prior_pdf, m_grid)

def grid_stats(pdf, g):
    cdf = np.cumsum(pdf) * (g[1] - g[0])
    cdf /= cdf[-1]
    qv = lambda q_: float(g[np.searchsorted(cdf, q_)])
    return qv(0.10), qv(0.5), qv(0.90)

pre = grid_stats(prior_n, m_grid)
post_s = grid_stats(post, m_grid)
print(f"  观测首月 {s30_obs:,.0f} 台 → m 区间 P10-P90: {pre[0]/1e4:.1f}万-{pre[2]/1e4:.1f}万 → {post_s[0]/1e4:.1f}万-{post_s[2]/1e4:.1f}万（宽度收窄 {(1-(post_s[2]-post_s[0])/(pre[2]-pre[0]))*100:.0f}%）")

np.savez(
    r"C:\Users\Nan\Documents\GitHub\code_bromo\销量概率模型\bromo_v02_results.npz",
    y1=y1, y3=y3, paths=paths, m_prior=m_prior, q_prior=q_prior, p_solved=p_solved,
    s6=s6, y1_b=y1_b, y3_b=y3_b, BOM_TRI=BOM_TRI, NRE_TRI=NRE_TRI,
    cm_a=cm_a, cm_b=cm_b, best_line=best_line,
)
print("\n[Saved] bromo_v02_results.npz")
