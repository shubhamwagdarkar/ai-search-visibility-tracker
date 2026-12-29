"""Run one labeled experiment without the web app and write the results to disk.

Used by the "Visibility run" GitHub Actions workflow, and works locally too:

    python scripts/headless_run.py --label baseline --engines openai,perplexity,gemini --samples 3

Writes to --out (default ./results):
  <label>.json         metrics: mention rate per engine, share of voice, top cited domains
  <label>_answers.csv  every raw answer with its mentions and citations
  <label>_summary.md   a short Markdown summary (also used as the workflow summary)

Metrics are computed the same way as the dashboard API.
"""

import argparse
import asyncio
import csv
import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
load_dotenv()

from src.engines import ENGINES  # noqa: E402
from src.runner import LAST_RUN_STATS, execute_run  # noqa: E402


def _conn():
    return psycopg2.connect(os.environ["DATABASE_URL"], cursor_factory=psycopg2.extras.RealDictCursor)


def create_run(brand_name: str, label: str, engines: list[str], samples: int, note: str) -> tuple[int, dict]:
    with _conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM brands WHERE lower(name) = lower(%s) ORDER BY id LIMIT 1", (brand_name,))
        brand = cur.fetchone()
        if not brand:
            raise SystemExit(f"Brand '{brand_name}' not found. Run `npm run seed` first.")
        cur.execute(
            """INSERT INTO runs (brand_id, label, note, engines, samples_per_question, status)
               VALUES (%s, %s, %s, %s, %s, 'pending') RETURNING id""",
            (brand["id"], label, note or None, json.dumps(engines), samples),
        )
        return cur.fetchone()["id"], brand


def collect(run_id: int, brand: dict) -> dict:
    with _conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT name FROM competitors WHERE brand_id = %s ORDER BY id", (brand["id"],))
        entities = [brand["name"]] + [r["name"] for r in cur.fetchall()]

        cur.execute(
            """SELECT r.id, r.engine, r.sample_no, r.answer_text, r.latency_ms, p.text AS question
               FROM responses r JOIN prompts p ON p.id = r.prompt_id
               WHERE r.run_id = %s ORDER BY p.id, r.engine, r.sample_no""",
            (run_id,),
        )
        responses = cur.fetchall()
        ids = [r["id"] for r in responses] or [-1]

        cur.execute("SELECT response_id, entity, first_position FROM mentions WHERE response_id = ANY(%s)", (ids,))
        mentions = cur.fetchall()
        cur.execute(
            "SELECT response_id, url, domain, rank FROM citations WHERE response_id = ANY(%s) ORDER BY rank",
            (ids,),
        )
        citations = cur.fetchall()
        cur.execute("SELECT status FROM runs WHERE id = %s", (run_id,))
        status = cur.fetchone()["status"]

    by_resp_mentions: dict[int, list] = {}
    for m in mentions:
        by_resp_mentions.setdefault(m["response_id"], []).append(m)
    by_resp_cites: dict[int, list] = {}
    for c in citations:
        by_resp_cites.setdefault(c["response_id"], []).append(c)

    brand_lower = brand["name"].lower()
    mention_rates = []
    for engine in sorted({r["engine"] for r in responses}):
        eng = [r for r in responses if r["engine"] == engine]
        hit = [r for r in eng if any(m["entity"].lower() == brand_lower for m in by_resp_mentions.get(r["id"], []))]
        mention_rates.append({"engine": engine, "rate": round(len(hit) / len(eng), 3), "answers": len(eng)})

    total_mentions = len(mentions)
    share_of_voice = []
    for entity in entities:
        count = sum(1 for m in mentions if m["entity"].lower() == entity.lower())
        share_of_voice.append(
            {"name": entity, "mentions": count, "percentage": round(100 * count / total_mentions, 1) if total_mentions else 0.0}
        )

    domains = Counter(c["domain"] for c in citations if c["domain"])
    top_domains = [{"domain": d, "count": n} for d, n in domains.most_common(10)]

    return {
        "status": status,
        "entities": entities,
        "responses": responses,
        "mentions": by_resp_mentions,
        "citations": by_resp_cites,
        "metrics": {
            "mention_rate_by_engine": mention_rates,
            "share_of_voice": share_of_voice,
            "top_cited_domains": top_domains,
            "total_answers": len(responses),
        },
    }


def write_outputs(out: Path, label: str, meta: dict, data: dict) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    safe = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in label) or "run"

    (out / f"{safe}.json").write_text(json.dumps({**meta, "status": data["status"], **data["metrics"]}, indent=2))

    with open(out / f"{safe}_answers.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["question", "engine", "sample", "latency_ms", "mentions", "cited_domains", "answer"])
        for r in data["responses"]:
            ms = data["mentions"].get(r["id"], [])
            cs = data["citations"].get(r["id"], [])
            w.writerow([
                r["question"], r["engine"], r["sample_no"], r["latency_ms"],
                "; ".join(f"{m['entity']}@{m['first_position']}" for m in ms),
                "; ".join(c["domain"] or "" for c in cs),
                r["answer_text"],
            ])

    m = data["metrics"]
    lines = [
        f"## Visibility run: {label}",
        "",
        f"Brand **{meta['brand']}** · engines {', '.join(meta['engines'])} · {meta['samples_per_question']} sample(s) per question · "
        f"{m['total_answers']} answers · status `{data['status']}` · {meta['finished_at']}",
        "",
        "### Mention rate by engine",
        "",
        "| Engine | Mention rate | Answers |",
        "| --- | --- | --- |",
        *[f"| {x['engine']} | {x['rate'] * 100:.1f}% | {x['answers']} |" for x in m["mention_rate_by_engine"]],
        "",
        "### Share of voice",
        "",
        "| Brand | Mentions | Share |",
        "| --- | --- | --- |",
        *[f"| {x['name']} | {x['mentions']} | {x['percentage']}% |" for x in m["share_of_voice"]],
        "",
        "### Engine calls",
        "",
        "| Engine | OK | Failed | First error |",
        "| --- | --- | --- | --- |",
        *[f"| {e} | {v['ok']} | {v['failed']} | {(v['first_error'] or '').replace('|', '/')[:200]} |" for e, v in meta.get("engine_stats", {}).items()],
        "",
        "### Top cited domains",
        "",
        "| Domain | Citations |",
        "| --- | --- |",
        *[f"| {x['domain']} | {x['count']} |" for x in m["top_cited_domains"]],
        "",
    ]
    summary = out / f"{safe}_summary.md"
    summary.write_text("\n".join(lines))
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--engines", default="openai,perplexity,gemini")
    ap.add_argument("--samples", type=int, default=3)
    ap.add_argument("--brand", default="Notion")
    ap.add_argument("--note", default="")
    ap.add_argument("--out", default="results")
    args = ap.parse_args()

    engines = [e.strip() for e in args.engines.split(",") if e.strip()]
    unknown = [e for e in engines if e not in ENGINES]
    if unknown or not engines:
        raise SystemExit(f"Unknown or missing engines: {unknown or engines}. Choose from {sorted(ENGINES)}")
    if not 1 <= args.samples <= 5:
        raise SystemExit("--samples must be between 1 and 5")

    run_id, brand = create_run(args.brand, args.label, engines, args.samples, args.note)
    print(f"[headless] run {run_id} '{args.label}' for {brand['name']}: {engines} x {args.samples} sample(s)")

    failed = None
    try:
        asyncio.run(execute_run(run_id, engines, args.samples))
    except Exception as e:  # execute_run already marked the run as error
        failed = e

    data = collect(run_id, brand)
    meta = {
        "engine_stats": dict(LAST_RUN_STATS),
        "run_id": run_id,
        "label": args.label,
        "note": args.note,
        "brand": brand["name"],
        "engines": engines,
        "samples_per_question": args.samples,
        "finished_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }
    summary = write_outputs(Path(args.out), args.label, meta, data)
    print(summary.read_text())

    if failed:
        print(f"[headless] run failed: {failed}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
