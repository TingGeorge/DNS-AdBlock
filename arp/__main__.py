"""單獨使用 ARP 模組：python3 -m arp scan <網段> 或 python3 -m arp spoof --target … --gateway …"""
import argparse

from arp import ArpSpoofer, scan


def main() -> None:
    parser = argparse.ArgumentParser(prog="python3 -m arp", description="ARP 掃描與偽造（只在自有 VM 實驗）")
    commands = parser.add_subparsers(dest="command", required=True)

    scan_parser = commands.add_parser("scan", help="列出網段裝置的 IP 和 MAC")
    scan_parser.add_argument("network", help="網段，例如 192.168.128.0/24")

    spoof_parser = commands.add_parser("spoof", help="雙向 ARP 偽造，Ctrl+C 恢復")
    spoof_parser.add_argument("--target", required=True, help="被保護裝置 IP")
    spoof_parser.add_argument("--gateway", required=True, help="閘道（Router）IP")
    args = parser.parse_args()

    if args.command == "scan":
        hosts = scan(args.network)
        for ip, mac in hosts:
            print(f"{ip:<16} {mac}")

        print(f"共 {len(hosts)} 台裝置回應")
        return

    spoofer = ArpSpoofer(args.target, args.gateway)
    print(f"偽造中：{args.target} ↔ {args.gateway}，Ctrl+C 恢復", flush=True)
    try:
        spoofer.run()
    except KeyboardInterrupt:
        pass
    finally:
        spoofer.stop()
        spoofer.restore()
        print("ARP 表已恢復")


if __name__ == "__main__":
    main()
