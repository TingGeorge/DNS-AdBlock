from dnslib import DNSError, DNSRecord

UPSTREAM_TIMEOUT = 3


def ask_upstream(request: DNSRecord, upstream: str) -> DNSRecord | None:
    use_ipv6 = ":" in upstream  # 上游 DNS 是 IPv6 時改用 v6 socket
    try:
        raw_answer = request.send(upstream, timeout=UPSTREAM_TIMEOUT, ipv6=use_ipv6)
        answer = DNSRecord.parse(raw_answer)
    except (OSError, DNSError) as error:
        print(f"上游查詢失敗 {error}", flush=True)
        return None

    is_matching_reply = (
        answer.header.qr
        and answer.header.id == request.header.id
        and answer.questions == request.questions
    )
    if not is_matching_reply:
        return None

    return answer
