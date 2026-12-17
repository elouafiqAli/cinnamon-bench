"""Private, resumable meter for this text-only trial. Share one instance per pool."""

import hashlib
import json
import os
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

import httpx

MODELS = {"neon": "gemini-4-neon", "haiku": "claude-haiku-5-5"}
URL = {
    "neon": "https://aiplatform.googleapis.com/v1/projects/{project}/locations/global/"
    "publishers/google/models/gemini-4-neon:generateContent",
    "haiku": "https://api.anthropic.com/v1/messages",
}
DOLLAR = 1_000_000_000  # integer nanodollars


def _headers(provider):
    if provider == "neon":
        auth = {"Authorization": "Bearer " + os.environ["VERTEX_TOKEN"]}
    else:
        auth = {
            "x-api-key": os.environ["ANTHROPIC_API_KEY"],
            "anthropic-version": "2023-06-01",
        }
    return {"Content-Type": "application/json", **auth}


def _count(value):
    if type(value) is not int or value < 0:
        raise ValueError("Invalid token count")
    return value


def _settle(provider, raw, maximum, limit):
    write = 0
    if provider == "neon":
        model = raw["modelVersion"]
        usage = raw["usageMetadata"]
        inp = _count(usage["promptTokenCount"])
        out = _count(usage.get("candidatesTokenCount", 0)) + _count(
            usage.get("thoughtsTokenCount", 0)
        )
        if _count(usage["totalTokenCount"]) != inp + out:
            raise ValueError("Inconsistent totals")
        cache = _count(usage.get("cachedContentTokenCount", 0))
        # Bill the entire prompt at list price even if Vertex implicitly cached it.
        cost = 3000 * inp + 15000 * out
        for candidate in raw.get("candidates", []):
            content = candidate.get("content", {})
            content["parts"] = [
                {"text": p["text"]}
                for p in content.get("parts", [])
                if not p.get("thought") and "text" in p
            ]
    else:
        model = raw["model"]
        usage = raw["usage"]
        cache = _count(usage.get("cache_read_input_tokens", 0))
        write = _count(usage.get("cache_creation_input_tokens", 0))
        fresh = _count(usage["input_tokens"])
        inp = fresh + cache + write
        out = _count(usage["output_tokens"])
        cost = 100 * fresh + 10 * cache + 150 * write + 500 * out
        raw["content"] = [
            p for p in raw.get("content", []) if p["type"] in ("text", "tool_use")
        ]
    if model != MODELS[provider] or not (
        0 < inp <= maximum and 0 < out <= limit and cache <= inp
    ):
        raise ValueError("Unexpected model or usage")
    return inp, out, cache, write, cost


class Meter:
    def __init__(self, root: Path):
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if root.is_symlink() or root.stat().st_mode & 0o077:
            raise PermissionError("Use a private directory (0700)")
        self.root = root
        self.path = root / "meter.sqlite3"
        self.path.touch(mode=0o600, exist_ok=True)
        self.active = set()
        with self._lock() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS calls(
                name TEXT PRIMARY KEY, provider TEXT, model TEXT, hash TEXT,
                status TEXT, input INTEGER, output INTEGER, cache INTEGER,
                creation INTEGER, cost INTEGER, ms INTEGER, response TEXT)""")

    @contextmanager
    def _lock(self):
        db = sqlite3.connect(self.path, timeout=30)
        try:
            db.row_factory = sqlite3.Row
            with db:
                db.execute("BEGIN IMMEDIATE")
                yield db
        finally:
            db.close()

    def entries(self):
        with self._lock() as db:
            return [
                dict(r)
                for r in db.execute("""SELECT name,provider,model,hash,
                status,input,output,cache,creation,cost/1e9 AS usd,ms FROM calls ORDER BY rowid""")
            ]

    def call(self, name: str, provider: str, body: dict) -> dict:
        model = MODELS[provider]
        if provider == "neon":
            config = body["generationConfig"]
            if (
                config.get("candidateCount", 1) != 1
                or "cachedContent" in body
                or "tools" in body
            ):
                raise ValueError("Only one uncached text candidate supported")
            limit = _count(config["maxOutputTokens"])
        else:
            if body["model"] != model or body.get("stream"):
                raise ValueError("Unexpected model or streaming")
            limit = _count(body["max_tokens"])
        if not limit or not name:
            raise ValueError("Missing output bound or request name")
        data = json.dumps(
            body, ensure_ascii=False, separators=(",", ":"), allow_nan=False
        ).encode()
        digest = hashlib.sha256(data).hexdigest()
        maximum = len(data) + 1024
        reserve = (
            3000 * maximum + 15000 * limit
            if provider == "neon"
            else 150 * maximum + 500 * limit
        )
        with self._lock() as db:
            row = db.execute("SELECT * FROM calls WHERE name=?", (name,)).fetchone()
            if row:
                if (
                    row["provider"] != provider
                    or row["hash"] != digest
                    or row["model"] != model
                ):
                    raise RuntimeError("Request changed")
                if row["status"] != "settled":
                    raise RuntimeError("Request already held")
                return json.loads(row["response"])
            held = {
                r[0] for r in db.execute("SELECT name FROM calls WHERE status='held'")
            }
            if held - self.active:
                raise RuntimeError("Unresolved charge. Stop and reconcile.")
            total, cal = db.execute("""SELECT COALESCE(sum(cost),0),
                COALESCE(sum(cost) FILTER (WHERE name GLOB 'cal-*'),0) FROM calls""").fetchone()
            if total + reserve > 10 * DOLLAR or (
                name.startswith("cal-") and cal + reserve > 3 * DOLLAR
            ):
                raise RuntimeError("Budget exceeded")
            headers = _headers(provider)
            db.execute(
                "INSERT INTO calls VALUES (?,?,?,?,'held',0,0,0,0,?,0,NULL)",
                (name, provider, model, digest, reserve),
            )
            self.active.add(name)
        start = time.monotonic()
        try:
            response = httpx.post(
                URL[provider].format(
                    project=os.environ["GOOGLE_CLOUD_PROJECT"]
                    if provider == "neon"
                    else ""
                ),
                content=data,
                headers=headers,
                timeout=200,
            )
            if response.status_code != 200:
                raise RuntimeError(f"HTTP {response.status_code}. Charge held.")
            raw = response.json()
            counts = _settle(provider, raw, maximum, limit)
            ms = round((time.monotonic() - start) * 1000)
            with self._lock() as db:
                db.execute(
                    """UPDATE calls SET status='settled',input=?,output=?,cache=?,
                    creation=?,cost=?,ms=?,response=? WHERE name=?""",
                    (*counts, ms, json.dumps(raw), name),
                )
            return raw
        except (
            httpx.HTTPError,
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
        ) as error:
            raise RuntimeError(
                f"Transport, model or usage failure ({type(error).__name__}). Charge held."
            ) from None
        finally:
            self.active.discard(name)
