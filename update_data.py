#!/usr/bin/env python3
"""從台彩 API 抓近三年開獎資料，輸出 data.json（每天由 GitHub Actions 自動執行）"""
import json, sys, time, datetime as dt, urllib.request

BASE = "https://api.taiwanlottery.com/TLCAPIWeB/Lottery/"
PAGE = 10  # 範例用 10，先不假設 API 允許更大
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

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    last = None
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:
            last = e; time.sleep(2)
    print("  失敗:", url, last)
    return None

result = {"updated": dt.datetime.utcnow().isoformat() + "Z", "games": {}}
bad = []
for key, (name, nmain, has_sp) in GAMES.items():
    draws = {}
    for ym in months_back(37):
        page = 1
        while True:
            url = f"{BASE}{name}?period&month={ym}&endMonth={ym}&pageNum={page}&pageSize={PAGE}"
            j = get(url)
            if not j or not j.get("content"): break
            c = j["content"]
            rows = next((v for v in c.values() if isinstance(v, list)), [])
            for r in rows:
                nums = r["drawNumberSize"]  # 已排序，最後一個為特別號/第二區
                draws[r["period"]] = {
                    "p": r["period"], "d": r["lotteryDate"][:10],
                    "n": nums[:nmain],
                    "s": nums[nmain] if has_sp and len(nums) > nmain else None,
                }
            if page * PAGE >= c.get("totalSize", 0): break
            page += 1
    lst = sorted(draws.values(), key=lambda x: (x["d"], x["p"]), reverse=True)
    result["games"][key] = lst
    print(f"{key}: {len(lst)} 期", "最新", lst[0]["d"] if lst else "無")
    if not lst: bad.append(key)

if bad:  # 有遊戲抓不到資料就讓 Actions 顯示紅叉，不覆蓋舊的 data.json
    print("沒抓到資料的遊戲:", bad); sys.exit(1)
with open("data.json", "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, separators=(",", ":"))
