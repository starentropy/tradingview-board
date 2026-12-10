#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""统一打包器: progress.json + cache/*.json -> tvdata_<sid>.js (覆盖fetch_all的flush, 全量重组)"""
import json, os, gzip, base64, sys
from collections import defaultdict

D = os.path.dirname(os.path.abspath(__file__))
KEEP = 500
SHARD_BUDGET = 14e6

prog = json.load(open(os.path.join(D, "progress.json")))

# 先从已有分片文件回填cache(etf批旧逻辑无cache, 数据在flush产物里)
import re
for fp in [f for f in os.listdir(D) if f.startswith("tvdata_") and f.endswith(".js")]:
    try:
        m = re.match(r'tvdata_([a-z]+_\d+)\.js', fp)
        if not m: continue
        sid = m.group(1)
        txt = open(os.path.join(D, fp), encoding="utf-8").read()
        mm = re.search(r'TVBD\["[^"]+"\]="([^"]+)"', txt)
        if not mm: continue
        obj = json.loads(gzip.decompress(base64.b64decode(mm.group(1))).decode())
        for k, v in obj.items():
            cp = os.path.join(D, "cache", k + ".json")
            if not os.path.exists(cp):
                json.dump(v, open(cp, "w"))
        print(f"回填 {fp}: {len(obj)}标的")
    except Exception as e:
        print(f"回填失败 {fp}: {e}")

# 收集全部数据
by_sid = defaultdict(dict)
n_cache = 0
for k, sid in prog.items():
    if sid == "FAIL" or sid == "PENDING": continue
    fp = os.path.join(D, "cache", k + ".json")
    if os.path.exists(fp):
        obj = json.load(open(fp))
        by_sid[sid][k] = obj
        n_cache += 1
print(f"cache命中 {n_cache}/{len([v for v in prog.values() if v not in ('FAIL','PENDING')])}")

# 重打包: 按预算滚动分片(继承原sid序号结构)
mapping = {}
shard_seq = {}   # group -> 当前序号
cur = {}         # group -> [sid, size, dict]
groups_order = []
def flush_one(g):
    sid, _, obj = cur[g]
    if not obj:
        return
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()
    b64 = base64.b64encode(gzip.compress(raw, 6)).decode()
    fp = os.path.join(D, f"tvdata_{sid}.js")
    with open(fp, "w") as f:
        f.write('window.TVBD=window.TVBD||{};TVBD["%s"]="%s";' % (sid, b64))
    print(f"[SHARD] {sid}: {len(obj)}标的 {os.path.getsize(fp)/1e6:.1f}MB", flush=True)
    for k in obj: mapping[k] = sid

# 排序保证稳定: etf在前 us hk在后, key字典序
all_keys = sorted(k for k in prog if prog[k] not in ("FAIL", "PENDING") and os.path.exists(os.path.join(D, "cache", k + ".json")))
for k in all_keys:
    g = "etf" if k.startswith("etf") else k[:2] if k.startswith("hk") else "us"
    if g not in cur:
        seq = shard_seq.get(g, 0)
        cur[g] = [f"{g}_{seq}", 0, {}]
        groups_order.append(g)
    obj = json.load(open(os.path.join(D, "cache", k + ".json")))
    est = len(json.dumps(obj, ensure_ascii=False)) // 3
    sid, size, _ = cur[g]
    if size + est > SHARD_BUDGET and cur[g][2]:
        flush_one(g)
        seq = shard_seq.get(g, 0) + 1
        shard_seq[g] = seq
        cur[g] = [f"{g}_{seq}", 0, {}]
    cur[g][2][k] = obj
    cur[g][1] = cur[g][1] + est
for g in groups_order:
    flush_one(g)

# 更新progress映射
prog.update(mapping)
json.dump(prog, open(os.path.join(D, "progress.json"), "w"))
print(f"打包完成: {len(mapping)}标的 -> {len(groups_order)}组")
