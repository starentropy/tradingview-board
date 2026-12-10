#!/bin/bash
# 数据齐后: 构建 -> headless验证 -> 输出报告
cd /home/user/Doubao/chats/38455377455168258/tvboard
set -e
echo "=== 1. 构建最终版 ==="
python3 build_tvboard.py

echo "=== 2. 产物清单 ==="
ls -la TradingView行情看板.html tvdata_*.js | head -20
echo "分片文件数: $(ls tvdata_*.js | wc -l)"

echo "=== 3. INDEX完整性 ==="
python3 - <<'EOF'
import json, gzip, base64, re
html = open("TradingView行情看板.html", encoding="utf-8").read()
m = re.search(r'const IDXGZ = "((?:"\n\?"[^"]*")+)";', html)
raw = m.group(1).replace('"\n+"', '').replace('"', '')
idx = json.loads(gzip.decompress(base64.b64decode(raw)).decode())
from collections import Counter
c = Counter(v[2].split('_')[0] if v[2] not in ('', 'PENDING') else ('emb' if v[2]=='' else 'none') for v in idx.values())
print(f"INDEX共 {len(idx)} 条: 内嵌精选 {c.get('emb',0)}, 分片美股 {c.get('us',0)}, 分片ETF {c.get('etf',0)}, 分片港股 {c.get('hk',0)}, 无数据 {c.get('none',0)}")
EOF

echo "=== 4. headless截图验证 ==="
chromium --headless --disable-gpu --no-sandbox --window-size=1600,900 --screenshot=/tmp/final_check.png "file://$(pwd)/TradingView行情看板.html" 2>/dev/null || google-chrome --headless --disable-gpu --no-sandbox --window-size=1600,900 --screenshot=/tmp/final_check.png "file://$(pwd)/TradingView行情看板.html" 2>/dev/null || echo "chrome不可用,跳过截图"
ls -la /tmp/final_check.png 2>/dev/null
echo "=== 完成 ==="
