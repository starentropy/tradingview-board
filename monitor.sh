#!/bin/bash
cd /home/user/Doubao/chats/38455377455168258/tvboard
while true; do
  python3 - <<'PYEOF' >> dl_status.log 2>&1
import json, time, os
try:
    p = json.load(open('progress.json'))
    from collections import Counter
    c = Counter(('etf' if k.startswith('etf') else ('hk' if k.startswith('hk') else 'us'), 'OK' if v!='FAIL' else 'FAIL') for k,v in p.items())
    shards = len([f for f in os.listdir('.') if f.startswith('tvdata_')])
    print(f"{time.strftime('%H:%M')} etf:{c[('etf','OK')]}+{c[('etf','FAIL')]}f us:{c[('us','OK')]}+{c[('us','FAIL')]}f hk:{c[('hk','OK')]}+{c[('hk','FAIL')]}f shards:{shards}")
except Exception as e:
    print(f"{time.strftime('%H:%M')} ERR {e}")
PYEOF
  sleep 600
done
