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

def curl(url, noproxy=False, gbk=False, plain=False):
    cmd = ["curl","-s","-m","20",url] + (["--noproxy","*"] if noproxy else [])
    if not plain:
        cmd += ["-H","User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36","-H","Accept: application/json","-H","Referer: https://www.nasdaq.com/"]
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

def nd_fetch(sym, cls="etf"):
    url = f"https://api.nasdaq.com/api/quote/{sym}/historical?assetclass={cls}&fromdate=2023-01-01&todate=2030-01-01&limit=9999"
    for w in [0, 1]:
        try:
            txt = curl(url, noproxy=True)
            d = json.loads(txt)
            tbl = ((d.get("data") or {}).get("tradesTable") or {})
            rows = tbl.get("rows") or []
            if not rows and d.get("data") is None:
                return []   # 确认无数据, 不重试
            return rows
        except Exception:
            time.sleep(w)
    return []

def exchange_map():
    """nasdaqtrader官方文件 -> {SYMBOL: suffix}"""
    m = {}
    try:
        txt = open("nasdaqlisted.txt", encoding="utf-8").read()
        for line in txt.split("\n")[1:]:
            f = line.split("|")
            if len(f) > 2 and f[0] and f[0] != "File Creation Time":
                m[f[0]] = ".OQ"
    except Exception as e: print("nasdaqlisted读取失败:", e)
    try:
        txt = open("otherlisted.txt", encoding="utf-8").read()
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
    mode = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] in ("nd", "tx") else ""
    slice_arg = sys.argv[3] if len(sys.argv) > 3 else (sys.argv[2] if len(sys.argv) > 2 and "/" in sys.argv[2] else "")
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
        # 多批并发: 先读磁盘最新, 合并本批进度再写回, 避免互相覆盖
        try:
            cur = json.load(open(PROG)) if os.path.exists(PROG) else {}
        except Exception:
            cur = {}
        cur.update(prog)
        json.dump(cur, open(PROG, "w"))

    items = []
    if only in ("us", "all"):
        for r in uni["us"]:
            s = r["c"]
            key = "us" + s.replace(".", "_")
            if key in done_keys: continue
            qq = "us" + s + exmap.get(s, ".OQ")
            items.append((key, qq, s, r["n"], "nd" if mode == "nd" else "tx"))
    if only in ("etf", "all"):
        for r in uni["usetf"]:
            s = r["c"]
            key = "etf" + s.replace(".", "_")
            if key in done_keys: continue
            items.append((key, s, s, r["n"], "nd"))
    if only in ("hk", "all"):
        for r in uni["hk"]:
            s = r["c"]
            key = "hk" + s
            if key in done_keys: continue
            items.append((key, "hk" + s, s, r["n"], "tx"))
    # 切片并行: fetch_all.py etf nd 1/2 表示处理 items[1::2]
    if slice_arg and "/" in slice_arg:
        a, b = slice_arg.split("/")
        items = items[int(a)::int(b)]
    print(f"待处理 {len(items)} (已完成跳过 {len(done_keys)})", flush=True)

    GROUP = {"us": "美股", "etf": "美股ETF", "hk": "港股"}
    ok = 0
    for i, (key, code, disp, name, src) in enumerate(items):
        obj = None
        if src == "tx":
            arr = tx_fetch(code, "qfq")
            if arr: obj = norm_tx(arr)
            if not obj and key.startswith("us"):
                rows = nd_fetch(disp, "stocks")
                if rows: obj = norm_nd(rows)
            time.sleep(2.2)
        else:
            rows = nd_fetch(disp, "etf" if key.startswith("etf") else "stocks")
            if rows: obj = norm_nd(rows)
            time.sleep(1.0)
        gkey = "etf" if key.startswith("etf") else key[:2]
        if obj:
            obj["name"] = name
            obj["disp"] = disp
            obj["group"] = GROUP[gkey]
            est = len(json.dumps(obj, ensure_ascii=False)) // 3
            sid = budget_key(est)
            shards.put(sid, key, obj, est)
            try:
                json.dump(obj, open(os.path.join(D, "cache", key + ".json"), "w"))
            except Exception: pass
            prog[key] = sid
            ok += 1
            if ok % 20 == 0:
                save_progress()
                print(f"[{ok}/{len(items)}] 完成{ok} 失败{len(fails)}", flush=True)
        else:
            fails.append(key)
            prog[key] = "FAIL"
            if len(fails) >= 25 and fails[-1] == key:
                print(f"连续失败{len(fails)}, 冷却10s", flush=True)
                time.sleep(10)
    save_progress()
    mapping = shards.flush()
    prog.update(mapping)
    save_progress()
    print(f"全部完成: 成功{ok} 失败{len(fails)}", flush=True)

if __name__ == "__main__":
    main()
