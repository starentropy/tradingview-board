#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全市场数据下载: 美股普通股(腾讯直连) + 美股ETF(nasdaq) + 港股(腾讯直连)
输出分片 js: tvdata_us_0.js ... 每片 TVBD["<id>"]="<gzip+b64>"
断点续传: progress.json 记录 {key: shard}
"""
import json, os, time, datetime, subprocess, sys, gzip, base64

D = os.path.dirname(os.path.abspath(__file__))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
KEEP = 500   # 每标的保留最近K线数
SHARD_BUDGET = 14e6  # 每片b64字节数预算

PROG = os.path.join(D, "progress.json")
prog = json.load(open(PROG)) if os.path.exists(PROG) else {}

def curl(url, noproxy=False, gbk=False):
    cmd = ["curl","-s","-m","15",url] + (["--noproxy","*"] if noproxy else [])
    r = subprocess.run(cmd, capture_output=True, timeout=20)
    return r.stdout.decode("gbk" if gbk else "utf-8", errors="ignore")

def tx_fetch(code, fq):
    url = f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={code},day,,,{KEEP},{fq}"
    for w in [1, 2.5, 5, 10]:
        try:
            txt = curl(url, noproxy=True)
            d = json.loads(txt)
            k = (d.get("data") or {}).get(code)
            if not k: return None
            arr = k.get("qfqday") or k.get("day")
            if arr is None: return None
            return arr
        except Exception:
            time.sleep(w)
    return None

def nd_fetch(sym):
    url = f"https://api.nasdaq.com/api/quote/{sym}/historical?assetclass=etf&fromdate=2023-01-01&todate=2030-01-01&limit=9999"
    for w in [2, 5, 10]:
        try:
            txt = curl(url)
            d = json.loads(txt)
            tbl = ((d.get("data") or {}).get("tradesTable") or {})
            return tbl.get("rows") or []
        except Exception:
            time.sleep(w)
    return []

def exchange_map():
    """nasdaqtrader官方文件 -> {SYMBOL: suffix}"""
    m = {}
    try:
        txt = curl("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt")
        for line in txt.split("\n")[1:]:
            f = line.split("|")
            if len(f) > 2 and f[0] and f[0] != "File Creation Time":
                m[f[0]] = ".OQ"
    except Exception: pass
    try:
        txt = curl("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt")
        for line in txt.split("\n")[1:]:
            f = line.split("|")
            if len(f) > 3 and f[0] and f[0] != "File Creation Time":
                if f[2] == "N": m[f[0]] = ".N"
                elif f[0] not in m: m[f[0]] = ".N"
    except Exception: pass
    print("交易所映射:", len(m))
    return m

def norm_tx(arr):
    """腾讯 [date,o,c,h,l,v] -> {t,o,h,l,c,v} 最近KEEP根"""
    rows = {}
    for r in arr:
        try:
            rows[r[0]] = [float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])]
        except Exception: pass
    dates = sorted(rows)[-KEEP:]
    if len(dates) < 30: return None
    return {"t": dates, "o":[round(rows[d][0],4) for d in dates], "c":[round(rows[d][1],4) for d in dates],
            "h":[round(rows[d][2],4) for d in dates], "l":[round(rows[d][3],4) for d in dates],
            "v":[round(rows[d][4]) for d in dates]}

def norm_nd(rows):
    m = {}
    for r in rows:
        try:
            mth, dd, y = r["date"].split("/")
            dt = f"{y}-{mth}-{dd}"
            o=float(r["open"].replace("$","").replace(",","")); c=float(r["close"].replace("$","").replace(",",""))
            h=float(r["high"].replace("$","").replace(",","")); l=float(r["low"].replace("$","").replace(",",""))
            v=float(r["volume"].replace(",",""))
            m[dt] = [o,c,h,l,v]
        except Exception: pass
    dates = sorted(m)[-KEEP:]
    if len(dates) < 30: return None
    return {"t": dates, "o":[round(m[d][0],4) for d in dates], "c":[round(m[d][1],4) for d in dates],
            "h":[round(m[d][2],4) for d in dates], "l":[round(m[d][3],4) for d in dates],
            "v":[round(m[d][4]) for d in dates]}

class Shards:
    def __init__(self):
        self.data = {}      # sid -> {key: obj}
        self.size = {}      # sid -> 累计b64长度估算
        self.order = []
    def put(self, sid, key, obj, namelen):
        if sid not in self.data:
            self.data[sid] = {}; self.size[sid] = 0; self.order.append(sid)
        self.data[sid][key] = obj
        self.size[sid] += namelen
    def flush(self):
        """把完成的片写成 js 文件; 返回 {key: sid} 映射"""
        mapping = {}
        for sid in self.order:
            obj = self.data[sid]
            if not obj: continue
            raw = json.dumps(obj, ensure_ascii=False, separators=(",",":")).encode()
            b64 = base64.b64encode(gzip.compress(raw, 6)).decode()
            fp = os.path.join(D, f"tvdata_{sid}.js")
            with open(fp, "w") as f:
                f.write('window.TVBD=window.TVBD||{};TVBD["%s"]="%s";' % (sid, b64))
            print(f"[SHARD] {sid}: {len(obj)}标的 {os.path.getsize(fp)/1e6:.1f}MB", flush=True)
            for k in obj: mapping[k] = sid
        return mapping

def main():
    only = sys.argv[1] if len(sys.argv) > 1 else "all"
    uni = json.load(open(os.path.join(D, "universe.json")))
    exmap = exchange_map()
    shards = Shards()
    done_keys = set(k for k, v in prog.items() if v != "FAIL")
    # 分片序号接着已有进度
    sid_seq = len(set(prog.values()))
    cur_sid = f"{only}_0" if sid_seq == 0 else None
    fails = []

    def budget_key(name_len):
        nonlocal cur_sid
        if cur_sid is None:
            cur_sid = f"{only}_{len([s for s in shards.order if s.startswith(only+'_')])}"
        if shards.size.get(cur_sid, 0) + name_len > SHARD_BUDGET:
            cur_sid = None
            return budget_key(name_len)
        return cur_sid

    def save_progress():
        json.dump(prog, open(PROG, "w"))

    items = []
    if only in ("us", "all"):
        for r in uni["us"]:
            s = r["c"]
            key = "us" + s.replace(".", "_")
            items.append(("tx", key, s + exmap.get(s, ".OQ"), r["n"], "qfq"))
    if only in ("hk", "all"):
        for r in uni["hk"]:
            key = "hk" + r["c"]
            items.append(("tx", key, "hk" + r["c"], r["n"], "qfq"))
    if only in ("etf", "all"):
        for r in uni["usetf"]:
            key = "us" + r["c"].replace(".", "_")
            items.append(("nd", key, r["c"], r["n"] or r["c"], None))

    n = len(items)
    print(f"待处理 {n} (已完成跳过 {len([1 for _,k,_,_,_ in items if k in done_keys])})")
    ok = 0
    for i, (src, key, qqcode, name, fq) in enumerate(items):
        if key in done_keys:
            continue
        obj = None
        if src == "tx":
            arr = tx_fetch(qqcode, fq)
            if arr: obj = norm_tx(arr)
            time.sleep(0.8)
        else:
            rows = nd_fetch(qqcode)
            if rows: obj = norm_nd(rows)
            time.sleep(1.2)
        if not obj:
            fails.append(key); prog[key] = "FAIL"
            if len(fails) % 15 == 0:
                print(f"\n[WARN] 连续失败{len(fails)} 最近:{fails[-3:]}", flush=True)
                time.sleep(45)
            continue
        fails = []  # 成功即重置连续失败计数
        sid = budget_key(len(json.dumps(obj)) * 0.45)
        obj["name"] = name
        d2 = qqcode[2:]
        if d2.endswith(".OQ") or d2.endswith(".N"): d2 = d2[:-3]
        obj["disp"] = d2.replace("_",".")
        obj["group"] = {"us":"美股","hk":"港股","etf":"美股ETF"}[only if only!="all" else ("us" if key.startswith("us") and src=="tx" else ("hk" if key.startswith("hk") else "etf"))]
        shards.put(sid, key, obj, len(json.dumps(obj))*0.45)
        prog[key] = sid; ok += 1
        if ok % 20 == 0:
            save_progress()
            print(f"\r[{i+1}/{n}] 完成{ok} 失败{len(fails)}", end="", flush=True)
    save_progress()
    mapping = shards.flush()
    # 合并映射到 progress
    for k, v in mapping.items(): prog[k] = v
    save_progress()
    print(f"\n完成: 成功{ok} 失败{len(fails)}")

if __name__ == "__main__":
    main()
