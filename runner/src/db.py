import os

import psycopg2
import psycopg2.extras

from .extractor import CitationResult, MentionResult


class Database:
    def __init__(self, url: str | None = None) -> None:
        self._url = url or os.environ["DATABASE_URL"]

    def _connect(self):
        return psycopg2.connect(self._url, cursor_factory=psycopg2.extras.RealDictCursor)

    # --- Run status ---

    def update_run_status(self, run_id: int, status: str) -> None:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("UPDATE runs SET status = %s WHERE id = %s", (status, run_id))
            conn.commit()

    def get_run(self, run_id: int) -> dict:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM runs WHERE id = %s", (run_id,))
                row = cur.fetchone()
                if row is None:
                    raise ValueError(f"Run {run_id} not found")
                return dict(row)

    # --- Brand / competitors / prompts ---

    def get_brand(self, brand_id: int) -> dict:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM brands WHERE id = %s", (brand_id,))
                row = cur.fetchone()
                if row is None:
                    raise ValueError(f"Brand {brand_id} not found")
                return dict(row)

    def get_competitors(self, brand_id: int) -> list[dict]:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM competitors WHERE brand_id = %s", (brand_id,))
                return [dict(r) for r in cur.fetchall()]

    def get_prompts(self, brand_id: int) -> list[dict]:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM prompts WHERE brand_id = %s", (brand_id,))
                return [dict(r) for r in cur.fetchall()]

    # --- Insert response / mention / citation ---

    def insert_response(
        self,
        *,
        run_id: int,
        prompt_id: int,
        engine: str,
        sample_no: int,
        answer_text: str,
        latency_ms: int,
    ) -> int:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO responses
                        (run_id, prompt_id, engine, sample_no, answer_text, latency_ms)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (run_id, prompt_id, engine, sample_no, answer_text, latency_ms),
                )
                response_id: int = cur.fetchone()["id"]
            conn.commit()
        return response_id

    def insert_mention(self, *, response_id: int, mention: MentionResult) -> None:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO mentions (response_id, entity, first_position, snippet)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (response_id, mention.entity, mention.first_position, mention.snippet),
                )
            conn.commit()

    def insert_citation(self, *, response_id: int, citation: CitationResult) -> None:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO citations (response_id, url, domain, rank)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (response_id, citation.url, citation.domain, citation.rank),
                )
            conn.commit()

    # --- Progress ---

    def count_completed_responses(self, run_id: int) -> dict[str, int]:
        """Return {engine: count} of responses stored so far for this run."""
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT engine, COUNT(*) AS cnt
                    FROM responses
                    WHERE run_id = %s
                    GROUP BY engine
                    """,
                    (run_id,),
                )
                return {row["engine"]: row["cnt"] for row in cur.fetchall()}
