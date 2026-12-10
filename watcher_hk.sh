#!/bin/bash
# 等us批完成后自动跑hk批
cd /home/user/Doubao/chats/38455377455168258/tvboard
while true; do
  if ps aux | grep python3 | grep -v grep | grep -q "fetch_all.py us"; then
    sleep 120
  else
    break
  fi
done
sleep 10
python3 fetch_all.py hk > fa_hk.log 2>&1
