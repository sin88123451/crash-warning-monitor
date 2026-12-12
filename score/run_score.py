"""米国株暴落スコア（検証付き）を更新する。
  python score/run_score.py
FRED(CSV)とYahoo Financeから取得 → 警戒度と過去検証を計算 → ../score.html と ../score.json を作る。
標準ライブラリ + pandas/numpy。取得に失敗したら例外で止める（前回のページを壊さない）。
"""
import os, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WORK = HERE / "work"
WORK.mkdir(exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0"}

FRED = ["T10Y2Y", "SAHMREALTIME", "ICSA", "BAA10Y", "NFCI"]
YAHOO = {"gspc.json": ("%5EGSPC", -630000000), "vix.json": ("%5EVIX", 600000000)}


def fetch(url):
    """curl があれば curl（このPCではPythonの直接取得がFREDで止まるため）。なければ urllib。"""
    if shutil.which("curl"):
        r = subprocess.run(["curl", "--http1.1", "-s", "-S", "-L", "-m", "25", "-A", UA["User-Agent"], url], capture_output=True)
        if r.returncode != 0:
            raise RuntimeError(r.stderr.decode("utf-8", "replace")[:200])
        return r.stdout
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25).read()


def get(url, dest, tries=4):
    for k in range(tries):
        try:
            data = fetch(url)
            if len(data) < 200:
                raise ValueError("短すぎる応答")
            Path(dest).write_bytes(data)
            return
        except Exception as e:
            try:  # curl で失敗したら urllib でも試す
                data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25).read()
                if len(data) >= 200:
                    Path(dest).write_bytes(data)
                    return
            except Exception:
                pass
            print(f"取得失敗 {dest} ({k + 1}/{tries}): {e}", file=sys.stderr)
            time.sleep(5 * (k + 1))
    raise SystemExit(f"{dest} を取得できませんでした")


NOFETCH = "--no-fetch" in sys.argv   # 手元の work/ にあるデータで計算だけ試す
def fred_get(i):
    """FRED。APIキー(FRED_API_KEY)があればAPI、なければCSV（2種のURLを順に）。"""
    dest = WORK / f"{i}.csv"
    key = os.environ.get("FRED_API_KEY")
    if key:
        import json
        raw = fetch(f"https://api.stlouisfed.org/fred/series/observations?series_id={i}&api_key={key}&file_type=json")
        obs = json.loads(raw)["observations"]
        dest.write_text("observation_date,v\n" + "\n".join(f"{o['date']},{o['value']}" for o in obs), encoding="utf-8")
        return
    last = None
    for base in ("https://fred.stlouisfed.org/graph/fredgraph.csv?id=", "https://fred.stlouisfed.org/graphs/fredgraph.csv?id="):
        try:
            data = fetch(base + i)
            if len(data) > 200:
                dest.write_bytes(data)
                return
        except Exception as e:
            last = e
            print(f"FRED取得失敗 {i} {base}: {e}", file=sys.stderr)
    raise SystemExit(f"FRED {i} を取得できませんでした: {last}")


for i in ([] if NOFETCH else FRED):
    fred_get(i)
end = int(time.time()) + 86400 * 2
for f, (sym, p1) in ({} if NOFETCH else YAHOO).items():
    get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?period1={p1}&period2={end}&interval=1d", WORK / f)

if not NOFETCH:
    get("https://www.finra.org/sites/default/files/2021-03/margin-statistics.xlsx", WORK / "margin.xlsx")
os.chdir(WORK)
exec(compile((HERE / "score_build.py").read_text(encoding="utf-8"), "score_build.py", "exec"))
exec(compile((HERE / "score_html.py").read_text(encoding="utf-8"), "score_html.py", "exec"))
shutil.copy("score.html", ROOT / "score.html")
shutil.copy("result.json", ROOT / "score.json")
print("score.html を更新しました（警戒度", out["score"], "／データ日", out["asof"], "）")
