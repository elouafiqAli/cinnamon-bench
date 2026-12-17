"""One private transaction log across all native transports. Explicit opt-in only."""

import hashlib
import json
import sqlite3
import time
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

import httpx
from cinnamon_bench import experiment, providers

from meter import _settle
from pilot import read

PRICE = {m["key"]: m for m in read("experiment/models.json") + read("luna/models.json")}
NEON = "gemini-4-neon"
CAP = 27_090_000_000  # nanodollars
CLIENT = httpx.Client(timeout=httpx.Timeout(300, connect=20), follow_redirects=False)


def serialized(body):
    return json.dumps(
        body, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()


def endpoint(key):
    if key == "neon":
        url, token = providers._route("gemini-35")
        url = url.replace("gemini-3.5-flash-lite:", NEON + ":")
    elif key in experiment.ROUTES:
        return experiment.endpoint(key)
    else:
        url, token = providers._route(key)
        if key == "haiku":
            assert providers._HAIKU_PROVIDER == "anthropic"
            return url, {"x-api-key": token, "anthropic-version": "2023-06-01"}
    return url, {"Authorization": "Bearer " + token}


def quote(key, inp, out, cached=0, write=0):
    if key == "neon":
        return inp * 3000 + out * 15000
    m = PRICE[key]
    return round(
        1000
        * (
            m["input_rate"] * (inp - cached + write)
            + m["cached_rate"] * cached
            + m["output_rate"] * out
        )
    )


class Stop(RuntimeError):
    """Stable, public-safe code. No provider message bodies."""


class Ledger:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(mode=0o700, exist_ok=True)
        if self.root.stat().st_mode & 0o077 or self.root.is_symlink():
            raise PermissionError("Use a private study directory")
        self.path = self.root / "run.sqlite"
        self.path.touch(mode=0o600, exist_ok=True)
        with self.lock() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS usage(
                name TEXT PRIMARY KEY, setup TEXT, hash TEXT, model TEXT, status TEXT, input INTEGER,
                output INTEGER, cache INTEGER, creation INTEGER, cost INTEGER, ms INTEGER, verdict TEXT)""")

    @contextmanager
    def lock(self):
        db = sqlite3.connect(self.path, timeout=45)
        db.row_factory = sqlite3.Row
        try:
            with db:
                db.execute("BEGIN IMMEDIATE")
                yield db
        finally:
            db.close()

    def entries(self, prefix=""):
        with self.lock() as db:
            return [
                dict(r)
                for r in db.execute(
                    """SELECT name,setup,hash,model,status,input,output,cache,creation,cost/1e9 AS usd,ms
                 FROM usage WHERE substr(name,1,?)=? ORDER BY rowid""",
                    (len(prefix), prefix),
                )
            ]

    def stats(self):
        entries = self.entries()
        return dict(Counter(r["status"] for r in entries)), round(
            sum(r["usd"] for r in entries), 7
        )

    def call(self, name, key, body):
        blob = serialized(body)
        sha = hashlib.sha256(blob).hexdigest()
        limit = 1536 if key == "neon" else PRICE[key]["limit"]
        maximum = len(blob) + 1536
        reserve = quote(key, maximum, limit, 0, maximum if key != "neon" else 0)
        model = NEON if key == "neon" else PRICE[key]["model_id"]
        if (
            not name
            or body.get("model", model) != model
            or body.get("n", 1) != 1
            or body.get("generationConfig", {}).get("candidateCount", 1) != 1
            or "cachedContent" in body
            or body.get("stream")
        ):
            raise Stop("unexpected model or multiple outputs")
        if key == "neon" and (
            body["generationConfig"]["maxOutputTokens"] != limit or "tools" in body
        ):
            raise Stop("bad judge request")
        caps = [
            body[k]
            for k in ("max_tokens", "max_output_tokens", "max_completion_tokens")
            if k in body
        ]
        config = body.get("generationConfig", {})
        if "maxOutputTokens" in config:
            caps.append(config["maxOutputTokens"])
        if caps != [limit]:
            raise Stop("wrong token cap")
        for retry in range(3):
            slot = name if not retry else f"{name}.attempt{retry + 1}"
            with self.lock() as db:
                row = db.execute("SELECT * FROM usage WHERE name=?", (slot,)).fetchone()
                if row:
                    if row["hash"] != sha or row["setup"] != key:
                        raise Stop("changed request")
                    if row["status"] == "http429":
                        continue
                    if row["status"] == "settled" and key == "neon":
                        return json.loads(row["verdict"])
                    raise Stop("already attempted")
                used = db.execute("SELECT coalesce(sum(cost),0) FROM usage").fetchone()[
                    0
                ]
                if used + reserve > CAP:
                    raise Stop("budget")
                db.execute(
                    "INSERT INTO usage VALUES (?,?,?,?,'pending',0,0,0,0,?,0,NULL)",
                    (slot, key, sha, model, reserve),
                )
            started = time.monotonic()
            status = "reserved"
            counts = (0, 0, 0, 0, reserve)
            verdict = None
            code = None
            try:
                url, headers = endpoint(key)
                result = CLIENT.post(
                    url,
                    headers={**headers, "Content-Type": "application/json"},
                    content=blob,
                )
                if result.status_code != 200:
                    code = result.status_code
                    if code in (400, 401, 403, 404, 429):
                        counts = (0, 0, 0, 0, 0)
                        status = f"http{code}"
                else:
                    raw = result.json(object_pairs_hook=providers._unique_fields)
                    if key == "neon":
                        counts = _settle(key, raw, maximum, limit)
                        raw = {
                            k: raw[k]
                            for k in ("candidates", "modelVersion", "usageMetadata")
                        }
                        verdict = json.dumps(raw)
                    else:
                        route = experiment.ROUTES.get(key)
                        u = providers._usage(
                            route.adapter if route else key,
                            raw,
                            limit,
                            expected_model=model if route else None,
                        )
                        model = u["model_id"]
                        values = [
                            u.get(k, 0)
                            for k in (
                                "input_tokens",
                                "output_tokens",
                                "cached_tokens",
                                "cache_write_tokens",
                            )
                        ]
                        if values[0] > maximum:
                            raise Stop("request bound")
                        counts = (*values, quote(key, *values))
                    status = "settled"
            except Exception as e:  # noqa: BLE001 -- leave the entire charge reserved
                code = type(e).__name__
            finally:
                ms = round(1000 * (time.monotonic() - started))
                with self.lock() as db:
                    db.execute(
                        "UPDATE usage SET model=?,status=?,input=?,output=?,cache=?,creation=?,cost=?,ms=?,verdict=? WHERE name=?",
                        (model, status, *counts, ms, verdict, slot),
                    )
            if status == "settled":
                return raw
            if status == "http429" and retry < 2:
                time.sleep((retry + 1) * 12)
                continue
            raise Stop(f"{status}-{code}")
        raise Stop("rejected")
