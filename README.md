# ARP 透明式 Adblock 雙機實驗

VM 1（過濾器）用 ARP 偽造把自己插入 VM 2 的流量路徑。
VM 2 不改任何設定，向閘道查詢的 DNS（UDP 53）會被透明攔截：
廣告網域回 `0.0.0.0`，其他網域轉給上游 DNS。
另外保留 DNS-only 模式（不碰 ARP，VM 2 明確指定 DNS 伺服器）。

架構圖與每個函式的說明見 [architecture.html](architecture.html)。

```text
啟用後：  VM 2 ──（ARP 偽造，以為閘道是 VM 1）──►  VM 1
                                                ├─ block ──► 0.0.0.0 / ::
                                                └─ allow ──► 上游 DNS

DNS-only：VM 2 ── dig / UDP 5453 ──►  VM 1 ── allow ──► 上游 DNS
                                         │
                                       block
                                         ▼
                                    0.0.0.0 / ::
```

## 檔案結構

每個模組資料夾只有一個主檔，輔助檔只給同模組呼叫，其他程式只透過 `__init__.py` 匯入主檔。

```text
main.py              進入點：參數、啟動 DNS、ARP 模式的啟停與恢復
dns_filter/
    dns_filter.py    主檔：AdFilter（回答每一筆 DNS 查詢）
    rules.py         載入 data/hosts、比對網域與父網域
    upstream.py      轉問上游 DNS 並檢查回覆
arp/
    arp.py           主檔：ArpSpoofer（偽造、停止、恢復）、scan()
    packets.py       送出偽造或正確的 ARP reply
    __main__.py      單獨使用：python3 -m arp scan / spoof
redirect/
    start.sh         開 IP 轉送與 UDP 53 → 5453 轉向
    stop.sh          關閉上面的設定（可重複執行）
tools/
    check.py         在 VM 2 跑 120 筆測試，寫入 data/block_test.csv
    self_check.py    不連網的快速自檢（擋 A / AAAA / MX、REFUSED、FORMERR）
data/                hosts 規則與測試結果
```

| 角色 | 位址 | 需要的檔案 |
| --- | --- | --- |
| VM 1 過濾器 | 192.168.128.2 | main.py、dns_filter/、arp/、redirect/、data/hosts、vendor/ |
| VM 2 被保護裝置 | 192.168.128.5 | tools/check.py、data/ |
| 閘道（VMPal 橋接） | 192.168.128.1 | — |

## ARP 透明模式（一鍵啟停）

在 VM 1 執行（需要 sudo）。Ctrl+C 或 SIGTERM 都會走完整的恢復流程：

```sh
cd ~/dns-adblock
sudo env PYTHONPATH=vendor python3 main.py \
    --target 192.168.128.5 --gateway 192.168.128.1
```

- 啟動時自動：開 IP 轉送、UDP 53 透明轉向（iptables REDIRECT → 本機 5453）、
  雙向 ARP 偽造（每 2 秒一次）。
- 停止時自動：送出正確的 ARP reply 恢復兩邊 ARP 表、移除 iptables 規則、關閉轉送。
- `--upstream`：預設 `8.8.8.8`，也可給 IPv6（例如 `2001:4860:4860::8888`）。
- VM 有兩張網卡（實驗橋接 enp0s2、Wi-Fi 橋接 enp0s1）時，ARP 封包一律從「路由表通往 target 的那張」送出，
  不會跑到 Wi-Fi 網路上。

在 VM 2 驗證（免設定，查詢對象是閘道）：

```sh
ip neigh show 192.168.128.1                  # 偽造中：閘道 MAC 變成 VM 1 的 52:54:00:27:97:34
dig @192.168.128.1 doubleclick.net +short    # 0.0.0.0
dig @192.168.128.1 www.cna.com.tw +short     # 正常 IP
python3 tools/check.py 192.168.128.1 53      # 透明路徑完整 120 筆測試
```

單獨使用（都在 VM 1）：

```sh
sudo env PYTHONPATH=vendor python3 -m arp scan 192.168.128.0/24
sudo env PYTHONPATH=vendor python3 -m arp spoof --target 192.168.128.5 --gateway 192.168.128.1
sudo bash redirect/start.sh 192.168.128.5    # 手動開：IP 轉送 + DNS 轉向
sudo bash redirect/stop.sh 192.168.128.5     # 手動關（可重複執行）
```

## DNS-only 模式

VM 1 在前景執行，按 Ctrl+C 停止。只接受指定來源的查詢：

```sh
cd ~/dns-adblock
PYTHONPATH=vendor python3 main.py --listen 192.168.128.2 --client 192.168.128.5
```

VM 2 用 `dig @192.168.128.2 -p 5453` 測試，或 `python3 tools/check.py 192.168.128.2`。

## 從零安裝

VM 1 需要 Python 3.14、dig（dnsutils）與兩個套件（裝到 `vendor/`）：

```sh
python3 -m pip install --target vendor dnslib==0.9.26 scapy
```

改完程式先跑不連網自檢：`PYTHONPATH=vendor python3 -m tools.self_check`。

VM 2 只需要 Python 標準函式庫和 dig。單機可用 `uv run main.py`，
另開終端機以 `dig @127.0.0.1 -p 5453 +short doubleclick.net` 測試。
ARP 模式需要 root（scapy 送封包與 iptables 都要）。

## 結果如何解讀

- 2026-12-14 重構後在兩台 VM 重測：DNS-only 117/120（[data/refactor_dns_test.csv](data/refactor_dns_test.csv)）、
  透明路徑 117/120（[data/refactor_arp_test.csv](data/refactor_arp_test.csv)），
  ARP 表偽造中 / 恢復後見 [data/refactor_arp_during.txt](data/refactor_arp_during.txt)、[data/refactor_arp_after.txt](data/refactor_arp_after.txt)。
- 2026-12-13 兩種模式各測同一批 40 個網域 3 輪：直連 5453 與透明路徑（經閘道 UDP 53）
  都是 117/120 符合預期，結果見 [data/block_test.csv](data/block_test.csv) 與 [data/arp_test.csv](data/arp_test.csv)。
- 每輪廣告樣本命中 19/20，一般樣本誤擋 0/20。
  `ads.facebook.com` 三輪均指向 www.facebook.com，決定維持不阻擋。
- ARP 表對照：[data/arp_during.txt](data/arp_during.txt)（偽造中，閘道 MAC = VM 1）、
  [data/arp_after.txt](data/arp_after.txt)（停止後，已恢復閘道真實 MAC 5e:e9:1e:1c:3f:65）。
- 封包證據：[data/arp_dns_capture.pcap](data/arp_dns_capture.pcap)（可用 Wireshark 開啟截圖），
  含偽造的 ARP reply、DNS 查詢被攔回 `0.0.0.0`、停止時的恢復 reply。
- 執行紀錄：[data/arp_adblock.log](data/arp_adblock.log)。
- [StevenBlack hosts](https://github.com/StevenBlack/hosts) 使用 2026-12-09 版本，讀入 87,679 條規則。
  比對完整網域或父網域。命中時 A 回 0.0.0.0、AAAA 回 ::，其他類型回空答案。
  未命中時轉上游 DNS，逾時回 SERVFAIL。只支援 UDP，未實作 TCP 重試。

## 已知限制

- IPv6 與加密 DNS（DoH、Private Relay）不經 ARP，攔不到。實機 Demo 前要先關掉。
- 若閘道主動廣播正確 ARP，偽造會被蓋掉；程式每 2 秒重送一次。
- YouTube 這類廣告與內容同網域的擋不了。
