#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成全市场标的清单: 美股普通股+ETF(nasdaq screener) + 港股枚举探测(qt.gtimg.cn)"""
import json, os, subprocess, sys

D = os.path.dirname(os.path.abspath(__file__))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

def nasdaq_list(kind):
    url = f"https://api.nasdaq.com/api/screener/{kind}?tableonly=true&limit=25&download=true"
    for w in [1,3,5]:
        try:
            r = subprocess.run(["curl","-s","-m","60","-H",f"User-Agent: {UA}","-H","Accept: application/json","-H","Referer: https://www.nasdaq.com/",url], capture_output=True, text=True, timeout=70)
            d = json.loads(r.stdout)
            rows = ((d.get("data") or {}).get("rows")) or []
            if rows: return rows
        except Exception: pass
        import time; time.sleep(w)
    return []

def hk_probe():
    """枚举 00001-09999, qt批量探测存在性+名称"""
    out = {}
    BATCH = 90
    codes = [f"hk{i:05d}" for i in range(1, 10000)]
    for bi in range(0, len(codes), BATCH):
        batch = codes[bi:bi+BATCH]
        q = ",".join(batch)
        for attempt in range(3):
            try:
                r = subprocess.run(["curl","-s","-m","15","--noproxy","*",f"https://qt.gtimg.cn/q={q}"], capture_output=True, timeout=20)
                txt = r.stdout.decode("gbk", errors="ignore")
                for line in txt.split(";"):
                    line = line.strip()
                    if not line.startswith("v_hk") or '="' not in line: continue
                    code = line.split("=")[0][2:]
                    f = line.split('="',1)[1].rstrip('"').split("~")
                    if len(f) > 45 and f[1] and f[3]:
                        try: px = float(f[3])
                        except: continue
                        if px <= 0: continue
                        out[code] = {"name": f[1], "en": f[44] if len(f)>44 else ""}
                break
            except Exception:
                import time; time.sleep(2)
        print(f"\r港股枚举 {bi+BATCH}/{len(codes)} 已发现 {len(out)}", end="", flush=True)
    print()
    return out

def main():
    uni = {"us": [], "usetf": [], "hk": []}
    rows = nasdaq_list("stocks")
    print("美股普通股:", len(rows))
    for r in rows:
        s = (r.get("symbol") or "").strip()
        if not s or "$" in s or ":" in s or "/" in s or " " in s: continue  # 权证/优先股等特殊代码跳过
        uni["us"].append({"c": s, "n": (r.get("name") or "")[:40], "cty": r.get("country") or ""})
    rows = nasdaq_list("etf")
    print("美股ETF:", len(rows))
    for r in rows:
        s = (r.get("symbol") or "").strip()
        if not s or "$" in s or ":" in s or "/" in s or " " in s: continue
        uni["usetf"].append({"c": s, "n": (r.get("name") or s)[:40]})
    print("港股枚举中...")
    hk = hk_probe()
    for code, v in sorted(hk.items()):
        # 跳过干壳权证段(1xxxx-7xxxx 5位数在00001-09999之外本就没有); 保留 00001-09999
        uni["hk"].append({"c": code[2:], "n": v["name"], "en": v["en"]})
    print("港股:", len(uni["hk"]))
    json.dump(uni, open(os.path.join(D, "universe.json"), "w"), ensure_ascii=False)
    print("总量:", sum(len(v) for v in uni.values()), "已写 universe.json")

if __name__ == "__main__":
    main()
