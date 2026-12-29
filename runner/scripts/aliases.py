"""Set brand and competitor aliases, preview what they match, and re-score stored answers.

No API calls: everything is recomputed from the answers already in the database.

    # Preview (changes nothing):
    python scripts/aliases.py --brand "Resolve Systems" \
        --alias "Resolve Systems=Resolve,resolve.io" --alias "ServiceNow=Service Now"

    # Save the aliases and re-score every run for the brand:
    python scripts/aliases.py --brand "Resolve Systems" \
        --alias "Resolve Systems=Resolve,resolve.io" --apply

Aliases match case-sensitively ("Resolve" counts, "resolve an incident" does not). Passing
--alias for an entity replaces its saved aliases; "Name=" clears them. Entities you don't
mention keep their saved aliases.
"""

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
load_dotenv()

from src.extractor import extract_mentions, find_alias_hits  # noqa: E402
from src.runner import parse_aliases  # noqa: E402


def connect():
    return psycopg2.connect(os.environ["DATABASE_URL"], cursor_factory=psycopg2.extras.RealDictCursor)


def ensure_columns(cur) -> None:
    # Older databases predate the aliases columns; adding them is harmless if they exist.
    cur.execute("ALTER TABLE brands ADD COLUMN IF NOT EXISTS aliases text")
    cur.execute("ALTER TABLE competitors ADD COLUMN IF NOT EXISTS aliases text")


def parse_alias_args(values: list[str]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for value in values:
        if "=" not in value:
            raise SystemExit(f'--alias must look like "Name=Alias1,Alias2", got: {value}')
        name, rest = value.split("=", 1)
        out[name.strip()] = [a.strip() for a in rest.split(",") if a.strip()]
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--brand", required=True, help="Brand name as created on the Setup page")
    ap.add_argument("--alias", action="append", default=[], help='"Entity=Alias1,Alias2" (repeatable)')
    ap.add_argument("--apply", action="store_true", help="Save aliases and rewrite mentions for all runs")
    ap.add_argument("--snippets", type=int, default=3, help="Example matches to show per alias")
    args = ap.parse_args()

    conn = connect()
    cur = conn.cursor()
    ensure_columns(cur)

    cur.execute("SELECT * FROM brands WHERE lower(name) = lower(%s) ORDER BY id LIMIT 1", (args.brand,))
    brand = cur.fetchone()
    if not brand:
        raise SystemExit(f"Brand '{args.brand}' not found")
    cur.execute("SELECT * FROM competitors WHERE brand_id = %s ORDER BY id", (brand["id"],))
    competitors = cur.fetchall()

    # Current saved aliases, overridden by anything passed on the command line.
    rows = {brand["name"]: ("brands", brand)} | {c["name"]: ("competitors", c) for c in competitors}
    requested = parse_alias_args(args.alias)
    unknown = [n for n in requested if n.lower() not in {r.lower() for r in rows}]
    if unknown:
        raise SystemExit(f"Not the brand or one of its competitors: {unknown}. Known: {list(rows)}")
    by_lower = {n.lower(): n for n in rows}
    aliases = {name: parse_aliases(row.get("aliases")) for name, (_, row) in rows.items()}
    for name, values in requested.items():
        aliases[by_lower[name.lower()]] = values
    entities = [(name, aliases[name]) for name in rows]

    cur.execute(
        """SELECT r.id, r.run_id, r.engine, r.answer_text, runs.label
           FROM responses r JOIN runs ON runs.id = r.run_id
           WHERE runs.brand_id = %s ORDER BY r.id""",
        (brand["id"],),
    )
    responses = cur.fetchall()
    if not responses:
        raise SystemExit("No stored answers for this brand yet. Run an experiment first.")
    ids = [r["id"] for r in responses]
    cur.execute("SELECT response_id, entity FROM mentions WHERE response_id = ANY(%s)", (ids,))
    old_by_entity = Counter(m["entity"] for m in cur.fetchall())

    new_mentions = {r["id"]: extract_mentions(r["answer_text"], entities) for r in responses}
    new_by_entity = Counter(m.entity for ms in new_mentions.values() for m in ms)

    print(f"Brand: {brand['name']} · {len(responses)} stored answers across "
          f"{len({r['run_id'] for r in responses})} run(s)\n")
    print(f"{'Entity':<28}{'Aliases':<40}{'Answers before':>15}{'after':>8}")
    for name, al in entities:
        print(f"{name:<28}{', '.join(al) or '-':<40}{old_by_entity.get(name, 0):>15}{new_by_entity.get(name, 0):>8}")

    # Per-alias evidence, so false positives are visible before saving.
    for name, al in entities:
        for alias in al:
            hits = [(r, m) for r in responses for m in find_alias_hits(r["answer_text"], alias)]
            answers = len({r["id"] for r, _ in hits})
            print(f"\nAlias '{alias}' (for {name}): {len(hits)} matches in {answers} answers")
            for r, m in hits[: args.snippets]:
                text = r["answer_text"]
                snippet = text[max(0, m.start() - 60): m.end() + 60].replace("\n", " ")
                print(f"   [{r['engine']}] ...{snippet}...")

    # Brand mention rate per run and engine, before vs after.
    cur.execute(
        """SELECT r.run_id, r.engine, count(*) AS n,
                  count(*) FILTER (WHERE EXISTS (SELECT 1 FROM mentions m WHERE m.response_id = r.id
                                                 AND lower(m.entity) = lower(%s))) AS hit
           FROM responses r JOIN runs ON runs.id = r.run_id WHERE runs.brand_id = %s
           GROUP BY 1, 2 ORDER BY 1, 2""",
        (brand["name"], brand["id"]),
    )
    before = {(x["run_id"], x["engine"]): (x["hit"], x["n"]) for x in cur.fetchall()}
    after = defaultdict(int)
    for r in responses:
        if any(m.entity == brand["name"] for m in new_mentions[r["id"]]):
            after[(r["run_id"], r["engine"])] += 1
    labels = {r["run_id"]: r["label"] for r in responses}
    print(f"\n{brand['name']} mention rate")
    for (run_id, engine), (hit, n) in sorted(before.items()):
        print(f"   run {run_id} '{labels[run_id]}' {engine:<11} {100 * hit / n:5.1f}% -> {100 * after[(run_id, engine)] / n:5.1f}%")

    if not args.apply:
        print("\nPreview only. Re-run with --apply to save these aliases and update the dashboard.")
        conn.rollback()
        return 0

    for name, (table, row) in rows.items():
        cur.execute(f"UPDATE {table} SET aliases = %s WHERE id = %s",
                    (json.dumps(aliases[name]) if aliases[name] else None, row["id"]))
    cur.execute("DELETE FROM mentions WHERE response_id = ANY(%s)", (ids,))
    psycopg2.extras.execute_values(
        cur,
        "INSERT INTO mentions (response_id, entity, first_position, snippet) VALUES %s",
        [(rid, m.entity, m.first_position, m.snippet) for rid, ms in new_mentions.items() for m in ms],
    )
    conn.commit()
    print("\nSaved. Aliases are stored for future runs, and the dashboard now shows the re-scored numbers.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
