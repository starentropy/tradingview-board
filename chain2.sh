#!/bin/bash
cd /home/user/Doubao/chats/38455377455168258/tvboard
# 等 etf 三进程全部完成
while true; do
  done_cnt=0
  for f in fa_etf8a.log fa_etf8b.log fa_etf8c.log; do
    grep -q "全部完成" $f 2>/dev/null && done_cnt=$((done_cnt+1))
  done
  [ $done_cnt -eq 3 ] && break
  sleep 60
done
echo "etf完成, 启动us nd 3进程"
nohup python3 -u fetch_all.py us nd 0/3 > fa_us13a.log 2>&1 &
nohup python3 -u fetch_all.py us nd 1/3 > fa_us13b.log 2>&1 &
nohup python3 -u fetch_all.py us nd 2/3 > fa_us13c.log 2>&1 &
# hk 等40分钟(腾讯冷却)后启动
sleep 2400
echo "启动hk批"
python3 -u fetch_all.py hk > fa_hk5.log 2>&1
echo "chain2全部结束"
