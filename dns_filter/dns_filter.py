from ipaddress import IPv4Address

from dnslib import A, AAAA, CLASS, OPCODE, QTYPE, RCODE, RR, DNSRecord
from dnslib.server import BaseResolver, DNSHandler

from dns_filter.rules import is_blocked, load_rules
from dns_filter.upstream import ask_upstream

BLOCKED_IPV4 = "0.0.0.0"
BLOCKED_IPV6 = "::"


class AdFilter(BaseResolver):
    def __init__(self, client: IPv4Address, upstream: str = "8.8.8.8") -> None:
        self.client = str(client)
        self.upstream = upstream
        self.rules = load_rules()

    def resolve(self, request: DNSRecord, handler: DNSHandler) -> DNSRecord:
        reply = request.reply(aa=0)
        question = request.q

        if handler.client_address[0] != self.client:
            reply.header.rcode = RCODE.REFUSED
            return reply

        is_plain_query = (
            request.header.opcode == OPCODE.QUERY
            and len(request.questions) == 1
            and question.qclass == CLASS.IN
        )
        if not is_plain_query:
            reply.header.rcode = RCODE.FORMERR
            return reply

        if is_blocked(str(question.qname), self.rules):
            print(f"已阻擋 {question.qname}", flush=True)
            if question.qtype == QTYPE.A:
                reply.add_answer(RR(question.qname, QTYPE.A, rdata=A(BLOCKED_IPV4)))
            elif question.qtype == QTYPE.AAAA:
                reply.add_answer(RR(question.qname, QTYPE.AAAA, rdata=AAAA(BLOCKED_IPV6)))

            return reply

        answer = ask_upstream(request, self.upstream)
        if answer:
            return answer

        reply.header.rcode = RCODE.SERVFAIL
        return reply
