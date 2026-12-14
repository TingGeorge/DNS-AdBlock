#!/bin/bash
# 關閉 start.sh 的設定。可重複執行
set -e
target="$1"
port="${2:-5453}"

if [ -z "$target" ]; then
    echo "用法：sudo bash redirect/stop.sh <被保護裝置 IP> [DNS port]" >&2
    exit 1
fi
if [ "$(id -u)" != 0 ]; then
    echo "請用 sudo 執行" >&2
    exit 1
fi

uplink="$(ip route show default | awk '{print $5; exit}')"

# 規則不存在也照常結束，方便手動清理
iptables -t nat -D PREROUTING -s "$target" -p udp --dport 53 -j REDIRECT --to-ports "$port" 2>/dev/null || true
if [ -n "$uplink" ]; then
    iptables -t nat -D POSTROUTING -o "$uplink" -j MASQUERADE 2>/dev/null || true
fi
sysctl -w net.ipv4.ip_forward=0
echo "已關閉 IP 轉送與 DNS 轉向"
