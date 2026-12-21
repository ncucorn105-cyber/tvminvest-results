"""非農公布日對個股、科技股、科技指標與大盤的影響（2016/12～2026/11，日資料）。

只用標準函式庫。輸入：
  data/stock-daily/<TICKER>.json   Yahoo Finance chart API 日線
  data/employment-releases.csv     BLS 公布日
  data/analysis/release-events.csv 共識差、2 年債變化、政策階段
輸出：
  data/analysis/nfp-stock-reaction.csv
"""
import csv, json, math, random, statistics as st, sys
from datetime import datetime, timezone
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent
START, END = "2016-12-01", "2026-11-30"
GROUPS = [
    ("大盤", ["SPY", "IWM"]),
    ("科技指標", ["QQQ", "XLK", "SOXX", "IGV"]),
    ("大型科技股", ["AAPL", "MSFT", "GOOGL", "AMZN", "META", "AVGO"]),
    ("觀察個股", ["NVDA", "AMD", "TSM", "MRVL", "INTC", "NET", "BE", "MRNA", "SOXL"]),
]
random.seed(20261204)


def load_prices(t):
    j = json.loads((ROOT / "stock-daily" / f"{t}.json").read_text(encoding="utf-8"))
    r = j["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    adj = r["indicators"]["adjclose"][0]["adjclose"]
    rows = []
    for i, ts in enumerate(r["timestamp"]):
        o, c, a = q["open"][i], q["close"][i], adj[i]
        if None in (o, c, a) or c == 0:
            continue
        d = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")
        rows.append((d, o * a / c, a))  # 調整後開盤、調整後收盤
    rows.sort()
    out = {}
    for k in range(1, len(rows)):
        d, o, c = rows[k]
        pc = rows[k - 1][2]
        if START <= d <= END:
            out[d] = {"cc": c / pc - 1, "gap": o / pc - 1, "oc": c / o - 1}
    return out


def read_csv(p):
    with open(p, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


releases = [r["date"] for r in read_csv(ROOT / "employment-releases.csv") if START <= r["date"] <= END]
events = {r["release_date"]: r for r in read_csv(ROOT / "analysis" / "release-events.csv")}


def tcdf(t, df):
    x = df / (df + t * t)
    a, b = df / 2, 0.5

    def cf(a, b, x):
        c, d = 1.0, 1 - (a + b) * x / (a + 1)
        d = 1 / (d or 1e-300); h = d
        for m in range(1, 300):
            m2 = 2 * m
            for aa in (m * (b - m) * x / ((a - 1 + m2) * (a + m2)),
                       -(a + m) * (a + b + m) * x / ((a + m2) * (a + 1 + m2))):
                d = 1 + aa * d; d = 1 / (d or 1e-300)
                c = 1 + aa / c; c = c or 1e-300
                h *= d * c
            if abs(d * c - 1) < 1e-12:
                break
        return h
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    I = bt * cf(a, b, x) / a if x < (a + 1) / (a + b + 2) else 1 - bt * cf(b, a, 1 - x) / b
    return 1 - 0.5 * I if t > 0 else 0.5 * I


def corr(x, y):
    n = len(x)
    if n < 8:
        return float("nan"), float("nan"), n
    r = st.correlation(x, y)
    t = r * math.sqrt((n - 2) / max(1e-12, 1 - r * r))
    return r, 2 * (1 - tcdf(abs(t), n - 2)), n


def perm_p(ev, pool, reps=10000):
    """事件日平均絕對報酬是否大於隨機抽同樣天數的一般日（單尾）。"""
    obs = st.mean(ev); k = len(ev); hit = 0
    for _ in range(reps):
        if st.mean(random.sample(pool, k)) >= obs:
            hit += 1
    return (hit + 1) / (reps + 1)


def beta(y, x):
    mx, my = st.mean(x), st.mean(y)
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / sum((a - mx) ** 2 for a in x)


qqq = load_prices("QQQ")
results = []
for gname, tickers in GROUPS:
    for t in tickers:
        P = load_prices(t)
        ev_d = [d for d in releases if d in P]
        non_d = [d for d in P if d not in set(releases)]
        absev = [abs(P[d]["cc"]) for d in ev_d]; absnon = [abs(P[d]["cc"]) for d in non_d]
        gapev = [abs(P[d]["gap"]) for d in ev_d]; gapnon = [abs(P[d]["gap"]) for d in non_d]
        res = {"group": gname, "ticker": t, "first_date": min(P), "n_release_days": len(ev_d),
               "abs_ret_release_pct": 100 * st.mean(absev), "abs_ret_other_pct": 100 * st.mean(absnon),
               "abs_ret_ratio": st.mean(absev) / st.mean(absnon), "abs_ret_perm_p": perm_p(absev, absnon),
               "abs_gap_release_pct": 100 * st.mean(gapev), "abs_gap_other_pct": 100 * st.mean(gapnon),
               "abs_gap_ratio": st.mean(gapev) / st.mean(gapnon), "abs_gap_perm_p": perm_p(gapev, gapnon),
               "mean_ret_release_pct": 100 * st.mean(P[d]["cc"] for d in ev_d),
               "up_share_release": sum(P[d]["cc"] > 0 for d in ev_d) / len(ev_d)}
        # 方向：共識差與當日報酬
        sd = [d for d in ev_d if d in events]
        for key, col in [("payroll", "payroll_surprise_k"), ("unemp", "unemployment_surprise_pp"),
                         ("wage", "wage_surprise_pp"), ("yield", "yield_change_bp")]:
            pairs = [(float(events[d][col]), P[d]["cc"]) for d in sd if events[d][col] not in ("", None)]
            r, p, n = corr([a for a, _ in pairs], [b for _, b in pairs])
            res[f"corr_{key}"], res[f"p_{key}"], res[f"n_{key}"] = r, p, n
        # 三分位：共識差最高 1/3 與最低 1/3 的平均報酬
        srt = sorted(sd, key=lambda d: float(events[d]["payroll_surprise_k"]))
        k = len(srt) // 3
        res["ret_low_third_pct"] = 100 * st.mean(P[d]["cc"] for d in srt[:k]) if k else float("nan")
        res["ret_high_third_pct"] = 100 * st.mean(P[d]["cc"] for d in srt[-k:]) if k else float("nan")
        # 開盤跳空與盤中：延續或反轉
        for lab, ds in [("release", ev_d), ("other", non_d)]:
            g = [P[d]["gap"] for d in ds]; o = [P[d]["oc"] for d in ds]
            res[f"gap_oc_corr_{lab}"] = st.correlation(g, o)
            big = [d for d in ds if abs(P[d]["gap"]) >= 0.005]
            res[f"gap_continue_share_{lab}"] = (sum(P[d]["gap"] * P[d]["oc"] > 0 for d in big) / len(big)) if big else float("nan")
        # 對 QQQ 的 beta 與超額報酬
        if t != "QQQ":
            e2 = [d for d in ev_d if d in qqq]; n2 = [d for d in non_d if d in qqq]
            res["beta_qqq_release"] = beta([P[d]["cc"] for d in e2], [qqq[d]["cc"] for d in e2])
            res["beta_qqq_other"] = beta([P[d]["cc"] for d in n2], [qqq[d]["cc"] for d in n2])
            exev = [abs(P[d]["cc"] - qqq[d]["cc"]) for d in e2]; exnon = [abs(P[d]["cc"] - qqq[d]["cc"]) for d in n2]
            res["abs_excess_ratio"] = st.mean(exev) / st.mean(exnon)
            res["abs_excess_perm_p"] = perm_p(exev, exnon)
        # 政策階段
        for ph in ["pre_zero", "zero", "hikes", "after_cut"]:
            ds = [d for d in sd if events[d]["policy_phase"] == ph]
            r, p, n = corr([float(events[d]["payroll_surprise_k"]) for d in ds], [P[d]["cc"] for d in ds])
            res[f"corr_payroll_{ph}"], res[f"n_{ph}"] = r, n
            r2, _, _ = corr([float(events[d]["yield_change_bp"]) for d in ds if events[d]["yield_change_bp"]],
                            [P[d]["cc"] for d in ds if events[d]["yield_change_bp"]])
            res[f"corr_yield_{ph}"] = r2
        results.append(res)

out = ROOT / "analysis" / "nfp-stock-reaction.csv"
keys = list(results[0].keys()) + [k for r in results for k in r if k not in results[0]]
keys = list(dict.fromkeys(keys))
with open(out, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(results)

f2 = lambda v, d=2: "  nan" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:.{d}f}"
print("phases:", {ph: sum(1 for e in events.values() if e["policy_phase"] == ph) for ph in ["pre_zero", "zero", "hikes", "after_cut"]})
print("\n[1] 波動：公布日 vs 一般日（收盤對收盤、開盤跳空）")
print("ticker  first      N   |ret|ev |ret|ot ratio  p     |gap|ev |gap|ot ratio  p     mean  up%")
for r in results:
    print(f"{r['ticker']:6} {r['first_date']} {r['n_release_days']:3}  {f2(r['abs_ret_release_pct'])}  {f2(r['abs_ret_other_pct'])}  {f2(r['abs_ret_ratio'])} {f2(r['abs_ret_perm_p'],3)}  {f2(r['abs_gap_release_pct'])}  {f2(r['abs_gap_other_pct'])}  {f2(r['abs_gap_ratio'])} {f2(r['abs_gap_perm_p'],3)} {f2(r['mean_ret_release_pct'])} {100*r['up_share_release']:.0f}")
print("\n[2] 方向：當日報酬與共識差 / 2 年債變化的相關")
print("ticker  n  payroll(p)     unemp(p)       wage(p)        yield(p)       low1/3  high1/3")
for r in results:
    print(f"{r['ticker']:6} {r['n_payroll']:3} {f2(r['corr_payroll'])}({f2(r['p_payroll'],3)})  {f2(r['corr_unemp'])}({f2(r['p_unemp'],3)})  {f2(r['corr_wage'])}({f2(r['p_wage'],3)})  {f2(r['corr_yield'])}({f2(r['p_yield'],3)})  {f2(r['ret_low_third_pct'])}  {f2(r['ret_high_third_pct'])}")
print("\n[3] 跳空 → 盤中：相關與延續比例（跳空 ≥0.5%）")
print("ticker  corr_ev corr_ot  cont_ev cont_ot | beta_ev beta_ot exRatio p")
for r in results:
    print(f"{r['ticker']:6} {f2(r['gap_oc_corr_release'])}   {f2(r['gap_oc_corr_other'])}    {f2(r['gap_continue_share_release'])}    {f2(r['gap_continue_share_other'])}  | {f2(r.get('beta_qqq_release'))}  {f2(r.get('beta_qqq_other'))}  {f2(r.get('abs_excess_ratio'))} {f2(r.get('abs_excess_perm_p'),3)}")
print("\n[4] 政策階段：當日報酬與非農共識差相關 / 與 2 年債變化相關")
print("ticker  pre_zero      zero          hikes         after_cut")
for r in results:
    print(f"{r['ticker']:6} " + "  ".join(f"{f2(r['corr_payroll_'+ph])}/{f2(r['corr_yield_'+ph])}(n{r['n_'+ph]})" for ph in ["pre_zero", "zero", "hikes", "after_cut"]))
print("\nsaved", out)
