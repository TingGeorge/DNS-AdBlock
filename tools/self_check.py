"""不連網的快速自檢（在專案根目錄執行）：PYTHONPATH=vendor python3 -m tools.self_check"""
from ipaddress import IPv4Address
from types import SimpleNamespace

from dnslib import OPCODE, QTYPE, RCODE, DNSRecord

from dns_filter import AdFilter

CLIENT = "127.0.0.1"


def main() -> None:
    resolver = AdFilter(IPv4Address(CLIENT))
    assert len(resolver.rules) > 80_000, len(resolver.rules)

    a_reply = ask(resolver, "ads.x.doubleclick.net", "A")
    assert str(a_reply.rr[0].rdata) == "0.0.0.0", a_reply

    aaaa_reply = ask(resolver, "DoubleClick.net.", "AAAA")
    assert str(aaaa_reply.rr[0].rdata) == "::", aaaa_reply

    mx_reply = ask(resolver, "doubleclick.net", "MX")
    assert mx_reply.header.rcode == RCODE.NOERROR and not mx_reply.rr, mx_reply

    stranger_reply = ask(resolver, "doubleclick.net", "A", client="10.9.9.9")
    assert stranger_reply.header.rcode == RCODE.REFUSED, stranger_reply

    odd_request = DNSRecord.question("doubleclick.net", "A")
    odd_request.header.opcode = OPCODE.STATUS
    odd_reply = resolver.resolve(odd_request, SimpleNamespace(client_address=(CLIENT, 0)))
    assert odd_reply.header.rcode == RCODE.FORMERR, odd_reply

    print("self check ok: block A / AAAA / MX, REFUSED, FORMERR")


def ask(resolver: AdFilter, domain: str, qtype: str, client: str = CLIENT) -> DNSRecord:
    request = DNSRecord.question(domain, qtype)
    handler = SimpleNamespace(client_address=(client, 0))
    reply = resolver.resolve(request, handler)
    assert reply.q.qtype == QTYPE.reverse[qtype]
    return reply


if __name__ == "__main__":
    main()
