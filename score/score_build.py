import json, datetime as dt
import numpy as np, pandas as pd

def fred(i):
    d = pd.read_csv(f"{i}.csv", na_values=["."])
    d.columns = ["date", "v"]
    d["date"] = pd.to_datetime(d["date"])
    return d.dropna().set_index("date")["v"]

def yahoo(f):
    j = json.load(open(f))["chart"]["result"][0]
    s = pd.Series(j["indicators"]["quote"][0]["close"], index=pd.to_datetime(j["timestamp"], unit="s").normalize())
    return s.dropna()[~s.dropna().index.duplicated()]

spx = yahoo("gspc.json"); vix = yahoo("vix.json")
idx = spx.index
D = pd.DataFrame(index=idx)
D["spx"] = spx
D["vix"] = vix.reindex(idx).ffill()
def asof(s, lag_days=0):
    s = s.copy(); s.index = s.index + pd.Timedelta(days=lag_days)  # 公表遅れを考慮
    return s.reindex(idx.union(s.index)).ffill().reindex(idx)
D["curve"] = asof(fred("T10Y2Y"), 1)
D["sahm"] = asof(fred("SAHMREALTIME"), 7)       # 月次は公表が翌月第1金曜ごろ
icsa = fred("ICSA"); ic4 = icsa.rolling(4).mean()
icratio = ic4 / ic4.rolling(52).min()
D["claims"] = asof(icratio, 5)
baa = fred("BAA10Y")
D["credit"] = asof(baa - baa.rolling(126).min(), 1)   # 半年内の最低からの拡大幅
D["nfci"] = asof(fred("NFCI"), 5)
mg = pd.read_excel("margin.xlsx").iloc[:, :2]
mg.columns = ["ym", "debit"]
mg["date"] = pd.to_datetime(mg["ym"].astype(str) + "-01") + pd.offsets.MonthEnd(0) + pd.Timedelta(days=21)  # 公表は翌月第3週ごろ
mg = mg.dropna().sort_values("date").set_index("date")["debit"].astype(float)
mgyoy = (mg / mg.shift(12) - 1) * 100
D["margin"] = asof(mgyoy)
D["ma200"] = D.spx.rolling(200).mean()
D["ma50"] = D.spx.rolling(50).mean()
D = D.loc["1990-01-01":]

# 信号: 0=青(平常) 1=黄(注意) 2=赤(警戒)
def sig(s, y, r, hi=True):
    if hi: return np.where(s.isna(), np.nan, np.where(s >= r, 2, np.where(s >= y, 1, 0)))
    return np.where(s.isna(), np.nan, np.where(s <= r, 2, np.where(s <= y, 1, 0)))
S = pd.DataFrame(index=D.index)
S["curve"] = sig(D.curve, 0.5, 0.0, hi=False)
S["sahm"] = sig(D.sahm, 0.3, 0.5)
S["claims"] = sig(D.claims, 1.15, 1.30)
S["margin"] = sig(D.margin, 30, 50)
S["credit"] = sig(D.credit, 0.5, 1.0)
S["nfci"] = sig(D.nfci, -0.3, -0.1)
S["vix"] = sig(D.vix, 22, 30)
S["trend"] = np.where(D.ma200.isna(), np.nan, np.where(D.spx < D.ma200, 2, np.where(D.ma50 < D.ma200, 1, 0)))
W = {"margin": 1, "curve": 1, "sahm": 1, "claims": 1, "credit": 1, "nfci": 1, "vix": 1, "trend": 1}
S = S.dropna()
score = sum(S[k] * w for k, w in W.items()) / (2 * sum(W.values())) * 100
D = D.loc[S.index]
D["score"] = score

# 先の値動き: 252営業日以内の最大下落率
px = D.spx.values; n = len(px); fwd = np.full(n, np.nan)
for i in range(n - 60):
    seg = px[i + 1:i + 253]
    fwd[i] = seg.min() / px[i] - 1
D["fwd"] = fwd
dd_high = D.spx / D.spx.cummax() - 1

# 区分別の確率
def bucket(s):
    return "低(0-24)" if s < 25 else "中(25-44)" if s < 45 else "高(45以上)"
ok = D.dropna(subset=["fwd"])
tab = []
for b in ["低(0-24)", "中(25-44)", "高(45以上)"]:
    m = ok[ok.score.map(bucket) == b]
    tab.append(dict(b=b, days=int(len(m)), share=round(len(m) / len(ok) * 100, 1),
                    p10=round((m.fwd <= -0.10).mean() * 100, 1), p20=round((m.fwd <= -0.20).mean() * 100, 1),
                    med=round(m.fwd.median() * 100, 1)))
base = dict(p10=round((ok.fwd <= -0.10).mean() * 100, 1), p20=round((ok.fwd <= -0.20).mean() * 100, 1), med=round(ok.fwd.median() * 100, 1))

# 20%以上の下落局面(高値→安値)
ev = []; peak_i = 0; i = 0; pk = px[0]; pk_d = D.index[0]
cur_pk, cur_pd = px[0], D.index[0]
for j in range(1, n):
    if px[j] > cur_pk: cur_pk, cur_pd = px[j], D.index[j]
    # 谷の判定: 高値から20%下落した時点で局面成立
    if px[j] / cur_pk - 1 <= -0.20 and (not ev or ev[-1]["peak"] != cur_pd):
        k = D.index.get_loc(cur_pd)
        trough_j = j
        while trough_j + 1 < n and px[trough_j + 1] / cur_pk - 1 <= px[trough_j] / cur_pk - 1 + 1e-12 or (trough_j + 1 < n and px[trough_j + 1] < px[trough_j]):
            trough_j += 1
            if px[trough_j] > cur_pk * 0.9999: break
        # 谷=その後に高値を更新するまでの最安値
        end = j
        while end + 1 < n and px[end + 1] < cur_pk: end += 1
        tj = j + int(np.argmin(px[j:end + 1]))
        ev.append(dict(peak=cur_pd, trough=D.index[tj], dd=px[tj] / cur_pk - 1, k=k))
for e in ev:
    k = e["k"]
    pre = D.score.iloc[max(0, k - 126):k + 1]
    e["score_peak"] = round(float(D.score.iloc[k]), 0)
    e["max6m"] = round(float(pre.max()), 0)
    hi = D.score.iloc[max(0, k - 252):k + 1]
    first = hi[hi >= 45]
    e["lead"] = (e["peak"] - first.index[0]).days if len(first) else None
    e["after"] = round(float(D.score.iloc[min(n - 1, D.index.get_loc(e["trough"]))]), 0)

# 誤警報: スコア45以上が続いた期間 → その後12か月で-20%に達したか
hi = (D.score >= 45).astype(int)
runs = []; start = None
for t, v in hi.items():
    if v and start is None: start = t
    if (not v) and start is not None:
        runs.append((start, prev)); start = None
    prev = t
if start is not None: runs.append((start, D.index[-1]))
runs = [(a, b) for a, b in runs if (b - a).days >= 14]
rr = []
for a, b in runs:
    seg = D.loc[a:b]
    f = D.fwd.loc[a]
    rr.append(dict(a=str(a.date()), b=str(b.date()), days=(b - a).days, mx=round(float(seg.score.max()), 0),
                   fwd=None if np.isnan(f) else round(float(f) * 100, 1),
                   hit=None if np.isnan(f) else bool(f <= -0.20)))

# 現在
last = D.index[-1]
names = {"curve": "長短金利差(10年-2年)", "sahm": "サーム・ルール(失業率の急上昇)", "claims": "新規失業保険申請(4週平均/52週最低)",
         "credit": "社債スプレッド拡大(Baa-10年国債)", "nfci": "金融環境指数 NFCI", "vix": "VIX(恐怖指数)", "trend": "S&P500の長期トレンド(50/200日線)", "margin": "信用取引残高の前年比(FINRA)"}
vals = {"curve": D.curve.iloc[-1], "sahm": D.sahm.iloc[-1], "claims": D.claims.iloc[-1], "credit": D.credit.iloc[-1],
        "nfci": D.nfci.iloc[-1], "vix": D.vix.iloc[-1], "trend": D.spx.iloc[-1] / D.ma200.iloc[-1] - 1, "margin": D.margin.iloc[-1]}
cur = [dict(k=k, name=names[k], val=round(float(vals[k]), 3), sig=int(S[k].iloc[-1])) for k in names]

# チャート用(週次)
Wk = D.resample("W-FRI").last().dropna(subset=["spx", "score"])
out = dict(
    asof=str(last.date()), score=round(float(D.score.iloc[-1]), 0), spx=round(float(D.spx.iloc[-1]), 2),
    ddhigh=round(float(dd_high.iloc[-1]) * 100, 1), cur=cur, tab=tab, base=base,
    events=[dict(peak=str(e["peak"].date()), trough=str(e["trough"].date()), dd=round(e["dd"] * 100, 1), score_peak=e["score_peak"],
                 max6m=e["max6m"], lead=e["lead"], after=e["after"]) for e in ev],
    runs=rr,
    chart=dict(d=[str(x.date()) for x in Wk.index], spx=[round(float(x), 1) for x in Wk.spx], sc=[round(float(x), 0) for x in Wk.score]),
    n=len(ok), start=str(D.index[0].date()))
out["built"] = dt.date.today().isoformat()
json.dump(out, open("result.json", "w", encoding="utf-8"), ensure_ascii=False)
print(json.dumps({k: out[k] for k in ["asof", "score", "spx", "ddhigh", "tab", "base", "events", "runs"]}, ensure_ascii=False, indent=1))
print(cur)
