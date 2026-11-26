"""Exécuter une seule requête du projet, par numéro (1 à 10).

Usage :
    python queries/run_one.py mongo simple 2
    python queries/run_one.py mongo advanced 1
    python queries/run_one.py elastic simple 2
    python queries/run_one.py elastic advanced 1
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUERIES = ROOT / "queries"
ES_URL = "http://localhost:9200/ecommerce_orders/_search"


def mongo_expression(group: str, number: int) -> str:
    script = (QUERIES / f"mongodb_{group}_queries.js").read_text(encoding="utf-8")
    pattern = re.compile(
        r'^print\("(\d+)\.\s*(.*?)"\);\s*\n(.*?)(?=^print\("|\Z)',
        re.MULTILINE | re.DOTALL,
    )
    for match in pattern.finditer(script):
        if int(match.group(1)) != number:
            continue
        body = match.group(3)
        start = body.index("printjson(") + len("printjson(")
        expression = body[start:].strip()
        if expression.endswith(");"):
            expression = expression[:-2]
        return expression
    raise ValueError(f"Requête {number} introuvable dans mongodb_{group}_queries.js")


def run_mongo(group: str, number: int) -> None:
    expression = mongo_expression(group, number)
    evaluation = (
        'db=db.getSiblingDB("ecommerce_analytics"); printjson('
        + expression
        + ")"
    )
    result = subprocess.run(
        ["docker", "compose", "exec", "-T", "mongodb", "mongosh", "--quiet",
         "-u", "admin", "-p", "admin", "--authenticationDatabase", "admin",
         "--eval", evaluation],
        capture_output=True, text=True, timeout=300,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr[-500:])
    print(result.stdout)


def run_elastic(group: str, number: int) -> None:
    items = json.loads(
        (QUERIES / f"elasticsearch_{group}_queries.json").read_text(encoding="utf-8")
    )
    if not 1 <= number <= len(items):
        raise ValueError(f"Requête {number} introuvable (1 à {len(items)})")
    item = items[number - 1]
    request = urllib.request.Request(
        ES_URL,
        data=json.dumps(item["body"]).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        data = json.loads(response.read().decode("utf-8"))
    print(f"# {item['name']} — {item['description']}")
    print(json.dumps(data, indent=2, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", choices=("mongo", "elastic"))
    parser.add_argument("group", choices=("simple", "advanced"))
    parser.add_argument("number", type=int, help="numéro de 1 à 10")
    args = parser.parse_args()
    if not 1 <= args.number <= 10:
        parser.error("le numéro doit être compris entre 1 et 10")
    if args.engine == "mongo":
        run_mongo(args.group, args.number)
    else:
        run_elastic(args.group, args.number)


if __name__ == "__main__":
    main()
