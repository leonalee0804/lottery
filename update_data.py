#!/usr/bin/env python3
"""台彩開獎資料更新。
- 第一次（沒有 data.json 或是空的）：抓近 37 個月，多執行緒加速。
- 之後每次：只抓「本月＋上月」，與既有資料合併（以期別去重），並刪掉超過約三年的舊資料。
"""
import json, os, ssl, sys, time, datetime as dt, urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = "https://api.taiwanlottery.com/TLCAPIWeB/Lottery/"
PAGE = 10
KEEP_DAYS = 1130  # 約 37 個月
GAMES = {  # key: (API 名稱, 主區個數, 是否有特別號/第二區)
    "lotto649": ("Lotto649Result", 6, True),
    "super638": ("SuperLotto638Result", 6, True),
    "daily539": ("Daily539Result", 5, False),
}

def months_back(n):
    t = dt.date.today(); y, m = t.year, t.month; out = []
    for _ in range(n):
        out.append(f"{y}-{m:02d}"); m -= 1
        if m == 0: y, m = y - 1, 12
    return out

_UNVERIFIED = ssl._create_unverified_context()
_warned = False

def get(url):
    global _warned
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*", "Accept-Language": "zh-TW,zh;q=0.9",
        "Origin": "https://www.taiwanlottery.com", "Referer": "https://www.taiwanlottery.com/"})
    last = None
    for _ in range(2):
        for ctx in (None, _UNVERIFIED):  # 先正常驗證憑證；台彩憑證鏈不完整時改用不驗證（僅讀取公開開獎資料）
            try:
                with urllib.request.urlopen(req, timeout=30, context=ctx) as r:
                    return json.load(r)
            except Exception as e:
                last = e
                if "CERTIFICATE_VERIFY_FAILED" in str(e) and ctx is None:
                    if not _warned:
                        print("  注意：台彩憑證鏈不完整，改用不驗證憑證模式（只讀取公開開獎號碼）", flush=True); _warned = True
                    continue
                break
        time.sleep(1)
    print("  失敗:", url, last, flush=True)
    return None

def fetch_month(args):
    name, nmain, has_sp, ym = args
    out, page = [], 1
    while True:
        j = get(f"{BASE}{name}?period&month={ym}&endMonth={ym}&pageNum={page}&pageSize={PAGE}")
        if not j or not j.get("content"): return out, j is None
        c = j["content"]
        for r in next((v for v in c.values() if isinstance(v, list)), []):
            nums = r["drawNumberSize"]  # 已排序，最後一個為特別號/第二區
            out.append({"p": r["period"], "d": r["lotteryDate"][:10], "n": nums[:nmain],
                        "o": (r.get("drawNumberAppear") or nums)[:nmain],  # 抽出順序
                        "s": nums[nmain] if has_sp and len(nums) > nmain else None})
        if page * PAGE >= c.get("totalSize", 0): return out, False
        page += 1

old = {}
if os.path.exists("data.json"):
    try: old = json.load(open("data.json", encoding="utf-8")).get("games", {})
    except Exception: old = {}

cutoff = (dt.date.today() - dt.timedelta(days=KEEP_DAYS)).isoformat()
result = {"updated": dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"), "games": {}}
bad = []
for key, (name, nmain, has_sp) in GAMES.items():
    have = {r["p"]: r for r in old.get(key, [])}
    full = len(have) == 0 or any("o" not in r for r in have.values())  # 舊資料缺抽出順序時重抓一次
    months = months_back(37 if full else 2)
    print(f"{key}: {'完整抓取 37 個月' if full else '增量更新 2 個月'}（既有 {len(have)} 期）", flush=True)
    jobs = [(name, nmain, has_sp, ym) for ym in months]
    fails = 0
    with ThreadPoolExecutor(8 if full else 1) as ex:
        for rows, failed in ex.map(fetch_month, jobs):
            fails += failed
            for r in rows: have[r["p"]] = r
    lst = sorted((r for r in have.values() if r["d"] >= cutoff), key=lambda x: (x["d"], x["p"]), reverse=True)
    result["games"][key] = lst
    print(f"  → {len(lst)} 期，最新 {lst[0]['d'] if lst else '無'}，失敗請求 {fails}", flush=True)
    if not lst: bad.append(key)

if bad:  # 抓不到資料就紅叉，且不覆蓋舊的 data.json
    print("沒抓到資料的遊戲:", bad); sys.exit(1)
with open("data.json", "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, separators=(",", ":"))
