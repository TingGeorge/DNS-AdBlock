#!/bin/bash
# 開啟 IP 轉送，把來自 $1（被保護裝置）的 DNS（UDP 53）轉到本機 $2（預設 5453）。
# 另外在上聯網卡做 MASQUERADE，讓被保護裝置的流量可以經本機上網
set -e
target="$1"
port="${2:-5453}"

if [ -z "$target" ]; then
    echo "用法：sudo bash redirect/start.sh <被保護裝置 IP> [DNS port]" >&2
    exit 1
fi
if [ "$(id -u)" != 0 ]; then
    echo "請用 sudo 執行" >&2
    exit 1
fi

uplink="$(ip route show default | awk '{print $5; exit}')"
sysctl -w net.ipv4.ip_forward=1
iptables -t nat -A PREROUTING -s "$target" -p udp --dport 53 -j REDIRECT --to-ports "$port"
if [ -n "$uplink" ]; then
    iptables -t nat -A POSTROUTING -o "$uplink" -j MASQUERADE
fi
echo "已開啟 IP 轉送與 DNS 轉向（來自 $target 的 UDP 53 → 本機 $port），上聯 ${uplink:-無}"
