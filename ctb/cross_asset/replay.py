"""Archive preview playback and explicitly requested, non-executable model commentary."""
from __future__ import annotations

import asyncio
from hashlib import sha256
import ipaddress
import json
import math
import re
import sqlite3
import time
from urllib.parse import urlsplit

import aiohttp
from aiohttp import web

from ..models import OPENROUTER_BASE_URL
from .data import DELAY
from .proposer import DEFAULT_MODEL, ProposalClient
from .quant import features
from .runtime import BASE, RETURN_SHOCK_Z

REPLAY_PATH = BASE + "/replay"
MINUTES = 5
STEP = MINUTES * 60
LOOKBACK = 72
DAILY_CAP = 12
MAX_REPLY_TOKENS = 320
PROMPT = (
    "Explique en français en 1 à 3 phrases les observations XASSET déjà calculées à cet instant du replay. "
    "Contexte: archives, jamais du direct. Les faits fournis sont les seules données; ne complète pas les "
    "prix, la cause, la suite ou le sens du marché. Explique d'abord le constat pour le symbole sélectionné. "
    "Il n'existe pas de note de qualification d'un actif. Distingue mouvement inhabituel, absence de choc et "
    "données insuffisantes. Un choc ou des mouvements simultanés ne sont pas des prévisions. Aucun ordre, "
    "conseil, objectif, probabilité, règle, ni affirmation de validation. Réponds en JSON: "
    '{"explanation":"texte en français"}.'
)
SCHEMA = """
CREATE TABLE IF NOT EXISTS replay_explanations (
    cache_key TEXT PRIMARY KEY, started INTEGER NOT NULL, state TEXT NOT NULL,
    text TEXT, cost_usd REAL
);
"""


class ReplayArchive:
    def __init__(self, journal, market, universe):
        self.store, self.market = journal.store, market
        self.instruments = {inst.instrument_id: inst for inst in universe}

    def bounds(self):
        with self.store.connect() as db:
            ranges = {symbol: (first, last) for symbol, first, last in db.execute(
                "SELECT instrument,min(end),max(end) FROM bars b WHERE market=? AND minutes=? AND available<=? "
                "AND NOT EXISTS (SELECT 1 FROM research_embargo e WHERE e.market=b.market "
                "AND e.begins<=b.end AND e.ends>b.start) GROUP BY instrument",
                (self.market, MINUTES, int(time.time())))}
        return {"minutes": MINUTES, "clock": "UTC", "symbols": [
            {"id": ident, "symbol": inst.provider_symbol, "first": ranges[ident][0], "last": ranges[ident][1]}
            for ident, inst in self.instruments.items() if ident in ranges]}

    def snapshot(self, symbol, at):
        if not isinstance(symbol, str) or symbol not in self.instruments or type(at) is not int or not (
            STEP <= at <= int(time.time()) - DELAY and at % STEP == 0
        ):
            raise ValueError("Choose an archived M5 close in UTC")
        # Archive delivery is modeled after close. Actual ingestion is not used to
        # mask older history, nor exposed as if it were observed at the replay time.
        as_of = at + DELAY
        series = {ident: self.store.bars(self.market, ident, MINUTES, max(0, at - LOOKBACK * STEP),
                                        as_of, limit=LOOKBACK, public=True)
                  for ident in self.instruments}
        panel = features(series, MINUTES)
        facts = []
        for ident, inst in self.instruments.items():
            item = panel[ident].get(at)
            if item is None:
                status = "NO_BAR"
            elif item.return_zscore is None:
                status = "INSUFFICIENT_HISTORY"
            else:
                status = "SHOCK" if abs(item.return_zscore) >= RETURN_SHOCK_Z else "OBSERVED"
            facts.append({"id": ident, "symbol": inst.provider_symbol, "status": status,
                          "change_pct": math.expm1(item.ret) * 100 if item and item.ret is not None else None,
                          "score": item.return_zscore if item else None})
        bars = [{key: getattr(bar, key) for key in ("end", "open", "high", "low", "close")}
                for bar in series[symbol]]
        return {"symbol": symbol, "at": at, "as_of": as_of, "minutes": MINUTES, "policy": "NOT_QUALIFIED",
                "bars": bars, "facts": facts}


def explanation_context(snapshot):
    selected = next(f["symbol"] for f in snapshot["facts"] if f["id"] == snapshot["symbol"])
    return {"mode": "archive_replay_observation_only", "minutes": snapshot["minutes"],
            "selected": selected, "shock_threshold_abs": RETURN_SHOCK_Z, "observations": [
                {"symbol": f["symbol"], "status": f["status"],
                 "change_pct": round(f["change_pct"], 5) if f["change_pct"] is not None else None,
                 "score": round(f["score"], 3) if f["score"] is not None else None}
                for f in snapshot["facts"]]}


class ReplayExplanations:
    def __init__(self, archive):
        self.archive = archive
        with archive.store.connect() as db:
            db.executescript(SCHEMA)

    def reserve(self, key, now, configured):
        with self.archive.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT state,text,cost_usd,started FROM replay_explanations WHERE cache_key=?",
                             (key,)).fetchone()
            if row:
                state, text, cost, started = row
                if state == "PENDING" and now - started > 60:
                    state = "UNAVAILABLE"
                return {"status": state, **({"text": text, "cost_usd": cost} if text is not None else {})}
            if not configured:
                return {"status": "NOT_CONFIGURED"}
            if db.execute("SELECT count(*) FROM replay_explanations WHERE started>=?", (now - 86400,)).fetchone()[0] >= DAILY_CAP:
                return {"status": "LIMIT_REACHED"}
            db.execute("INSERT INTO replay_explanations VALUES (?,?,'PENDING',NULL,NULL)", (key, now))
        return None

    def finish(self, key, status, text, cost):
        with self.archive.store.connect() as db:
            db.execute("UPDATE replay_explanations SET state=?,text=?,cost_usd=? WHERE cache_key=?",
                       (status, text, cost, key))

    async def explain(self, symbol, at, client):
        step = await asyncio.to_thread(self.archive.snapshot, symbol, at)
        if next(f for f in step["facts"] if f["id"] == symbol)["status"] == "NO_BAR":
            return {"status": "NO_BAR"}
        context = explanation_context(step)
        key = sha256(json.dumps([DEFAULT_MODEL, PROMPT, self.archive.market, at, context],
                                sort_keys=True, allow_nan=False).encode()).hexdigest()
        existing = await asyncio.to_thread(self.reserve, key, int(time.time()), client.configured)
        if existing:
            return existing
        status, text, cost = "UNAVAILABLE", None, None
        try:
            result, cost = await client.request_document(context, prompt=PROMPT, max_tokens=MAX_REPLY_TOKENS)
            if isinstance(result, dict) and set(result) == {"explanation"} and isinstance(result["explanation"], str):
                text = result["explanation"].strip()
                if 1 <= len(text) <= 1200:
                    status = "EXPLAINED"
                else:
                    text = None
        except (aiohttp.ClientError, TimeoutError, TypeError, ValueError, KeyError, AttributeError, RecursionError):
            pass
        await asyncio.to_thread(self.finish, key, status, text, cost)
        return {"status": status, **({"text": text, "cost_usd": cost} if text is not None else {})}


def same_loopback_origin(request):
    try:
        origin = "http://" + request.host
        host = urlsplit(origin).hostname
        return (ipaddress.ip_address(request.remote).is_loopback and
                (host == "localhost" or ipaddress.ip_address(host).is_loopback) and
                request.headers.get("Origin") == origin)
    except (TypeError, ValueError):
        return False


def register_replay(app, archive, key_getter, *, base=OPENROUTER_BASE_URL):
    explanations = ReplayExplanations(archive)

    def reply(data, status=200):
        return web.json_response(data, status=status, headers={"Cache-Control": "no-store"})

    async def bounds(_):
        return reply(await asyncio.to_thread(archive.bounds))

    async def step(request):
        try:
            raw = request.query.get("at", "")
            if not re.fullmatch(r"[0-9]{1,12}", raw):
                raise ValueError
            return reply(await asyncio.to_thread(archive.snapshot, request.query.get("symbol"), int(raw)))
        except ValueError:
            return reply({"error": "Date UTC ou paire non valide."}, 400)

    async def explain(request):
        if not same_loopback_origin(request):
            return reply({"error": "Demande locale uniquement."}, 403)
        if request.content_type != "application/json" or not 0 < (request.content_length or 0) <= 256:
            return reply({"error": "Demande d’explication non valide."}, 400)
        try:
            body = await request.json()
            if not isinstance(body, dict) or set(body) != {"symbol", "at"}:
                raise ValueError
            async with aiohttp.ClientSession() as http:
                client = ProposalClient(http, key_getter, DEFAULT_MODEL, base=base)
                return reply(await explanations.explain(body["symbol"], body["at"], client))
        except (TypeError, ValueError, RecursionError):
            return reply({"error": "Date UTC ou paire non valide."}, 400)
        except sqlite3.Error:
            return reply({"error": "Journal d’explication indisponible."}, 503)

    app.router.add_get(REPLAY_PATH, bounds)
    app.router.add_get(REPLAY_PATH + "/step", step)
    app.router.add_post(REPLAY_PATH + "/explain", explain)
