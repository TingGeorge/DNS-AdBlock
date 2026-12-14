from pathlib import Path

HOSTS_FILE = Path(__file__).parent.parent / "data" / "hosts"
BLOCK_ADDRESS = "0.0.0.0"


def load_rules() -> set[str]:
    rules = set()
    with HOSTS_FILE.open(encoding="utf-8") as hosts:
        for line in hosts:
            fields = line.partition("#")[0].split()
            is_rule = len(fields) >= 2 and fields[0] == BLOCK_ADDRESS and fields[1] != BLOCK_ADDRESS
            if is_rule:
                rules.add(fields[1].lower().rstrip("."))

    if not rules:
        raise ValueError(f"{HOSTS_FILE} 沒有可用規則")

    return rules


def is_blocked(domain: str, rules: set[str]) -> bool:
    domain = domain.lower().rstrip(".")
    while domain:
        if domain in rules:
            return True

        domain = domain.partition(".")[2]

    return False
