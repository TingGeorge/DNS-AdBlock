#!/bin/bash
# 開啟 IP 轉送，把來自 $1（被保護裝置）的 DNS（UDP 53）轉到本機 $2（預設 5453）。
# 另外在上聯網卡做 MASQUERADE，讓被保護裝置的流量可以經本機上網
set -e
target="$1"
port="${2:-5453}"
PF_ANCHOR="com.apple/arp-adblock"
FORWARDING_SAVE="/var/run/arp-adblock.forwarding"

if [ -z "$target" ]; then
    echo "用法：sudo bash redirect/start.sh <被保護裝置 IP> [DNS port]" >&2
    exit 1
fi
if [ "$(id -u)" != 0 ]; then
    echo "請用 sudo 執行" >&2
    exit 1
fi

# macOS：用 sysctl net.inet.* 與 pf，不需要 NAT（同一個區網，雙向偽造後回程也會經過本機）
if [ "$(uname)" = Darwin ]; then
    uplink="$(route -n get default | awk '/interface:/{print $2}')"
    # 記下原本的轉送設定，stop.sh 還原它（VMPal、網際網路共享可能本來就開著）
    sysctl -n net.inet.ip.forwarding > "$FORWARDING_SAVE"
    sysctl -w net.inet.ip.forwarding=1
    # 不送 ICMP redirect，否則被保護裝置會被告知「直接找 Router」而繞過本機
    sysctl -w net.inet.ip.redirect=0
    echo "rdr pass on $uplink inet proto udp from $target to any port 53 -> 127.0.0.1 port $port" \
        | pfctl -a "$PF_ANCHOR" -f -
    # ponytail: 已啟用時 pfctl -e 會回錯誤，直接忽略；stop.sh 只清自己的 anchor，不關 pf
    pfctl -e 2>/dev/null || true
    echo "已開啟 IP 轉送與 DNS 轉向（來自 $target 的 UDP 53 → 本機 ${port}），網卡 ${uplink}"
    exit 0
fi

uplink="$(ip route show default | awk '{print $5; exit}')"
sysctl -w net.ipv4.ip_forward=1
iptables -t nat -A PREROUTING -s "$target" -p udp --dport 53 -j REDIRECT --to-ports "$port"
if [ -n "$uplink" ]; then
    iptables -t nat -A POSTROUTING -o "$uplink" -j MASQUERADE
fi
echo "已開啟 IP 轉送與 DNS 轉向（來自 $target 的 UDP 53 → 本機 ${port}），上聯 ${uplink:-無}"
