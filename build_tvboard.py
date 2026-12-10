#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建 TradingView 风格看板单文件 HTML：数据 gzip+base64 内嵌"""
import json, os, gzip, base64, sys

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
from fetch_tv_data import STOCKS

def build_index(data):
    """INDEX: key -> [disp, name, shard]  (''=内嵌精选, 'PENDING'=无数据)"""
    prog = {}
    pf = os.path.join(D, "progress.json")
    if os.path.exists(pf):
        prog = json.load(open(pf))
    uni = json.load(open(os.path.join(D, "universe.json")))
    idx = {}
    for k in data:
        idx[k] = [data[k]["disp"], data[k]["name"], ""]
    for r in uni["us"]:
        key = "us" + r["c"].replace(".", "_")
        if key in idx: continue
        sid = prog.get(key, "PENDING")
        idx[key] = [r["c"], r["n"], "" if sid == "PENDING" or sid == "FAIL" else sid]
    for r in uni["usetf"]:
        code = r["c"]
        key = "etf" + code.replace(".", "_")
        if key in idx: continue
        # 精选内已含同代码ETF(us前缀全历史内嵌), 不重复列出
        if ("us" + code.replace(".", "_")) in data: continue
        sid = prog.get(key, "PENDING")
        idx[key] = [code, r["n"], "" if sid == "PENDING" or sid == "FAIL" else sid]
    for r in uni["hk"]:
        key = "hk" + r["c"]
        if key in idx: continue
        sid = prog.get(key, "PENDING")
        idx[key] = [r["c"], r["n"], "" if sid == "PENDING" or sid == "FAIL" else sid]
    raw = json.dumps(idx, ensure_ascii=False, separators=(",",":")).encode("utf-8")
    b64 = base64.b64encode(gzip.compress(raw, 8)).decode()
    print(f"INDEX: {len(idx)}条 b64 {len(b64)/1e6:.2f}MB")
    chunks = [b64[i:i+120] for i in range(0, len(b64), 120)]
    return '"\n+"'.join(chunks)

def main():
    with open(os.path.join(D,"tv_template.html"), encoding="utf-8") as f:
        tpl = f.read()
    with open(os.path.join(D,"..","echarts.min.js"), encoding="utf-8") as f:
        ech = f.read()

    data = {}
    used = []
    for (key, code, disp, name, group, ndsym, sy) in STOCKS:
        fp = os.path.join(D, "tv_data", key + ".json")
        if not os.path.exists(fp):
            print("[MISS]", key); continue
        with open(fp, encoding="utf-8") as f:
            obj = json.load(f)
        if obj["t"][-1] < "2025-01-01":
            print("[DEAD]", key, "数据止于", obj["t"][-1], "剔除"); continue
        with open(fp, encoding="utf-8") as f:
            obj = json.load(f)
        data[key] = {"name":name,"disp":disp,"group":group,
                     "t":obj["t"],"o":obj["o"],"h":obj["h"],"l":obj["l"],"c":obj["c"],"v":obj["v"]}
        used.append(key)

    raw = json.dumps(data, ensure_ascii=False, separators=(",",":")).encode("utf-8")
    gz = gzip.compress(raw, 9)
    b64 = base64.b64encode(gz).decode()
    # 分块拼接避免超长行
    chunks = [b64[i:i+120] for i in range(0, len(b64), 120)]
    b64w = '"\n+"'.join(chunks)
    print(f"标的 {len(used)} 个, 原始 {len(raw)/1e6:.1f}MB, gzip {len(gz)/1e6:.1f}MB, b64 {len(b64)/1e6:.1f}MB")

    out = tpl.replace('/*__ECHARTS__*/\n/*__PakoNotNeed__*/', ech)
    out = out.replace('__DATA_B64__', b64w)
    ib64 = build_index(data)
    out = out.replace('__INDEX_B64__', ib64)
    assert '/*__ECHARTS__*/' not in out and '__DATA_B64__' not in out and '__INDEX_B64__' not in out
    fp = os.path.join(D, "TradingView行情看板.html")
    with open(fp, "w", encoding="utf-8") as f:
        f.write(out)
    print("输出:", fp, f"{os.path.getsize(fp)/1e6:.2f}MB")

if __name__ == "__main__":
    main()
