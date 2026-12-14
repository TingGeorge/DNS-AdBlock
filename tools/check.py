"""在 VM 2 測試過濾器：python3 tools/check.py <DNS 伺服器 IP> [port]（透明轉向測試用 53）。"""
import csv
import subprocess
import sys
from ipaddress import IPv4Address
from pathlib import Path

ADS = """
doubleclick.net googleadservices.com googlesyndication.com adservice.google.com
securepubads.g.doubleclick.net pagead2.googlesyndication.com ad.doubleclick.net
ads.pubmatic.com adserver.adtech.de ads.yahoo.com ads.twitter.com
ads.linkedin.com ads.reddit.com ads.youtube.com ads.facebook.com static.ads-twitter.com
adclick.g.doubleclick.net googleads.g.doubleclick.net ad.doubleclick.com adform.net
""".split()
NORMAL = """
example.com www.google.com www.wikipedia.org github.com www.python.org
www.apple.com www.microsoft.com www.mozilla.org www.cloudflare.com www.bbc.com
www.cna.com.tw udn.com news.ltn.com.tw www.youtube.com www.nytimes.com
www.reddit.com www.amazon.com www.yahoo.com www.kernel.org www.ubuntu.com
""".split()

DEFAULT_PORT = "5453"
ROUNDS = 3
BLOCKED_ANSWER = "0.0.0.0"
RESULT_FILE = Path("data/block_test.csv")


def main() -> None:
    server = str(IPv4Address(sys.argv[1]))
    port = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_PORT
    domains = ADS + NORMAL
    assert len(ADS) == len(NORMAL) == 20
    assert len(set(domains)) == 40

    failures = 0
    with RESULT_FILE.open("w", newline="") as output:
        rows = csv.writer(output)
        rows.writerow(["round", "category", "domain", "answer", "result"])
        for trial in range(1, ROUNDS + 1):
            for domain in domains:
                answer = query(server, domain, port)
                outcome = classify(answer)
                category = "ad" if domain in ADS else "normal"
                rows.writerow([trial, category, domain, answer, outcome])

                is_wrong = outcome == "error" or (outcome == "blocked") != (category == "ad")
                if is_wrong:
                    print(trial, domain, outcome, answer)
                    failures += 1

    total = ROUNDS * len(domains)
    print(f"{total - failures}/{total}")
    sys.exit(int(failures > 0))


def query(server: str, domain: str, port: str) -> str:
    result = subprocess.run(
        ["dig", f"@{server}", "-p", port, "+time=5", "+tries=1", "+short", domain, "A"],
        capture_output=True,
        text=True,
        timeout=8,
    )
    if result.returncode:
        return "ERROR"

    return " ".join(result.stdout.splitlines())


def classify(answer: str) -> str:
    try:
        IPv4Address(answer.split()[-1])
    except (ValueError, IndexError):
        return "error"

    if answer == BLOCKED_ANSWER:
        return "blocked"

    return "allowed"


if __name__ == "__main__":
    main()
