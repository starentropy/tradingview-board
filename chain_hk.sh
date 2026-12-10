#!/bin/bash
cd /home/user/Doubao/chats/38455377455168258/tvboard
while true; do
  if grep -q "全部完成" fa_us10.log 2>/dev/null; then
    echo "us批完成, 启动hk批" 
    python3 -u fetch_all.py hk > fa_hk3.log 2>&1
    break
  fi
  sleep 60
done
