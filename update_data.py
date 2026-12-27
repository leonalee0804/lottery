#!/usr/bin/env python3
"""從台彩 API 抓近三年開獎資料，輸出 data.json（每天由 GitHub Actions 自動執行）"""
import json, time, datetime as dt, urllib.request

BASE = "https://api.taiwanlottery.com/TLCAPIWeB/Lottery/"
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
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:
            print("retry", url, e); time.sleep(2)
    return None

result = {"updated": dt.datetime.utcnow().isoformat() + "Z", "games": {}}
for key, (name, nmain, has_sp) in GAMES.items():
    draws = {}
    for ym in months_back(37):
        j = get(f"{BASE}{name}?period&month={ym}&endMonth={ym}&pageNum=1&pageSize=60")
        if not j or not j.get("content"): continue
        # 自動找出資料陣列（lotto649Res / superLotto638Res / daily539Res）
        rows = next((v for v in j["content"].values() if isinstance(v, list)), [])
        for r in rows:
            nums = r["drawNumberSize"]  # 已由小到大排序，最後一個為特別號/第二區
            draws[r["period"]] = {
                "p": r["period"], "d": r["lotteryDate"][:10],
                "n": nums[:nmain], "s": nums[nmain] if has_sp and len(nums) > nmain else None,
            }
    result["games"][key] = sorted(draws.values(), key=lambda x: x["d"] + str(x["p"]), reverse=True)
    print(key, len(draws), "期")

with open("data.json", "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, separators=(",", ":"))
