import argparse
import os
import signal
import subprocess
import threading
from ipaddress import IPv4Address
from pathlib import Path
from types import FrameType

from dnslib.server import DNSLogger, DNSServer

from dns_filter import AdFilter

DNS_PORT = 5453
LOCALHOST = "127.0.0.1"
ALL_INTERFACES = "0.0.0.0"
REDIRECT_DIR = Path(__file__).parent / "redirect"


def main() -> None:
    args = parse_args()
    client = args.client or args.target or IPv4Address(LOCALHOST)
    listen = args.listen or (ALL_INTERFACES if args.target else LOCALHOST)
    signal.signal(signal.SIGTERM, raise_keyboard_interrupt)

    resolver = AdFilter(client, args.upstream)
    server = DNSServer(resolver, address=str(listen), port=DNS_PORT, logger=DNSLogger("error"))
    print(f"DNS {listen}:{DNS_PORT} | client {client} | {len(resolver.rules)} rules", flush=True)

    spoofer = None
    if args.target:
        from arp import ArpSpoofer

        spoofer = ArpSpoofer(str(args.target), str(args.gateway))

    # start.sh 放在 try 裡：中途失敗也會走 finally，不會留下開著的轉送或 iptables 規則
    try:
        if spoofer:
            run_redirect_script("start.sh", args.target)
            threading.Thread(target=spoofer.run, daemon=True).start()
            print(f"ARP 偽造 {args.target} ↔ {args.gateway}，Ctrl+C 停止並恢復", flush=True)

        server.start()
    except KeyboardInterrupt:
        print("DNS 已停止")
    finally:
        server.server.server_close()
        if spoofer:
            spoofer.stop()
            spoofer.restore()
            run_redirect_script("stop.sh", args.target)
            print("已恢復 ARP 表並關閉轉送", flush=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--listen", type=IPv4Address, help="沒給時：ARP 模式用 0.0.0.0，其他用 127.0.0.1")
    parser.add_argument("--client", type=IPv4Address, help="允許的查詢來源，沒給時同 --target")
    parser.add_argument("--target", type=IPv4Address, help="被保護裝置 IP。有給才做 ARP 偽造＋透明轉向")
    parser.add_argument("--gateway", type=IPv4Address, help="閘道（Router）IP")
    parser.add_argument("--upstream", default="8.8.8.8", help="上游 DNS，可用 IPv4 或 IPv6")
    args = parser.parse_args()

    if args.target and not args.gateway:
        parser.error("--target 需要 --gateway")
    if args.target and os.geteuid() != 0:
        parser.error("ARP 模式需要 root，請用 sudo 執行")

    return args


def raise_keyboard_interrupt(signum: int, frame: FrameType | None) -> None:
    raise KeyboardInterrupt  # SIGTERM 走與 Ctrl+C 相同的收拾流程


def run_redirect_script(script: str, target: IPv4Address) -> None:
    command = ["bash", str(REDIRECT_DIR / script), str(target), str(DNS_PORT)]
    subprocess.run(command, check=True)


if __name__ == "__main__":
    main()
