"""Capture EXUNU analyses from the logged-in Safari tab and run our engine offline.

Reads ``localStorage['exunu:last-analysis:*']`` through AppleScript ``do JavaScript``
(Safari > Develop > "Allow JavaScript from Apple Events" must be enabled). For each
new ``result.id`` it fetches bars from the running backend (read-only GET), runs
``ctb.smc.engine.analyze`` locally and writes ``{exunu, ours, captured_at}`` to
``captures/<ts>-<pair>.json``. ``--trigger`` clicks EXUNU's "New analysis" once per pair.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from ctb.market.store import Bar  # noqa: E402
from ctb.smc.engine import analyze  # noqa: E402

BACKEND = "http://127.0.0.1:8800"
CAPTURES = Path(__file__).resolve().parent / "captures"
PAIRS = {"XAU/USD": "GOLD.pro", "EUR/USD": "EURUSD.pro"}
TF = {"15m": "15", "1H": "60", "4H": "240"}
PREFIX = "exunu:last-analysis:"
# "Nouvelle analyse" on a live card first clears it and shows the empty state, whose
# button ("Analyser <pair> maintenant" / "Analyze <pair> now") actually runs the analysis.
TRIGGER_RE = r"^(Analy[sz]er? .+ (maintenant|now)|Lancer une nouvelle analyse|Nouvelle analyse|New analysis|Run a new analysis)$"
CLICKS = 3
TRIGGER_GAP_S = 60
WAIT_S = 180

_APPLESCRIPT = """
on run argv
  tell application "Safari"
    repeat with w in windows
      repeat with t in tabs of w
        if URL of t starts with "https://www.exunu.com/signals" then
          return do JavaScript (item 1 of argv) in t
        end if
      end repeat
    end repeat
  end tell
  return "__NO_TAB__"
end run
"""


def js(code: str) -> str:
    out = subprocess.run(["osascript", "-e", _APPLESCRIPT, code],
                         capture_output=True, text=True, timeout=30)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip())
    res = out.stdout.strip()
    if res == "__NO_TAB__":
        raise RuntimeError("no Safari tab on https://www.exunu.com/signals")
    return res


def read_analyses() -> dict[str, dict]:
    raw = js("JSON.stringify(Object.fromEntries(Object.keys(localStorage)"
             f".filter(k=>k.startsWith({json.dumps(PREFIX)}))"
             ".map(k=>[k, JSON.parse(localStorage.getItem(k))])))")
    out = {}
    for key, val in json.loads(raw or "{}").items():
        pair = key.rsplit(":", 1)[-1]
        if pair in PAIRS and val and val.get("result"):
            out[pair] = val
    return out


def _get(path: str) -> dict:
    with urllib.request.urlopen(BACKEND + path, timeout=15) as r:
        return json.loads(r.read())


def ours_for(symbol: str, tf: str, now: float | None = None) -> dict:
    now = time.time() if now is None else now
    bars, price, info = {}, None, {}
    for k in ("15", "60", "240"):
        d = _get(f"/api/market/{symbol}?tf={k}")
        info = d.get("instrument") or info
        price = (d.get("ticker") or {}).get("lastPrice") or price
        bars[k] = [Bar(int(b["time"]) * 1000, float(b["open"]), float(b["high"]),
                       float(b["low"]), float(b["close"]), float(b.get("volume") or 0), None,
                       closed=int(b["time"]) + int(k) * 60 <= now)
                   for b in d.get("bars") or []]
    digits = int(info.get("digits", 2))
    point = float(info.get("point") or 10.0 ** -digits)
    if not price:
        price = bars[tf][-1].c
    return analyze(symbol, tf, bars, float(price), digits, point, int(now), str(uuid.uuid4()))


def seen_ids() -> set[str]:
    ids = set()
    for p in CAPTURES.glob("*.json"):
        try:
            ids.add(json.loads(p.read_text())["exunu"]["id"])
        except (ValueError, KeyError):
            continue
    return ids


def capture(pair: str, entry: dict) -> Path:
    res = entry["result"]
    tf = TF.get(res.get("timeframe"))
    ours, error = None, None
    if tf is None:
        error = f"unsupported timeframe {res.get('timeframe')}"
    else:
        try:
            ours = ours_for(PAIRS[pair], tf)
        except Exception as e:  # recorded, not fatal: keep the EXUNU side
            error = f"{type(e).__name__}: {e}"
    now = time.time()
    CAPTURES.mkdir(parents=True, exist_ok=True)
    path = CAPTURES / f"{time.strftime('%Y%m%dT%H%M%S', time.gmtime(now))}-{pair.replace('/', '')}.json"
    doc = {"exunu": res, "exunu_at": entry.get("at"), "ours": ours,
           "captured_at": int(now * 1000)}
    if error:
        doc["error"] = error
    path.write_text(json.dumps(doc, indent=1))
    return path


def _select_pair(pair: str) -> None:
    js("""(function(){
      var b=[...document.querySelectorAll('button')].find(b=>/^[A-Z]{3}\\/[A-Z]{3}/.test(b.innerText.trim()));
      if(!b) return 'nobtn';
      ['pointerdown','mousedown','pointerup','mouseup','click'].forEach(t=>
        b.dispatchEvent(new PointerEvent(t,{bubbles:true,button:0,pointerType:'mouse'})));
      return 'ok';})()""")
    time.sleep(1)
    res = js("""(function(){
      var it=[...document.querySelectorAll('[role=menuitem]')].find(e=>e.innerText.trim().startsWith(%s));
      if(!it) return 'noitem';
      ['pointerdown','mousedown','pointerup','mouseup','click'].forEach(t=>
        it.dispatchEvent(new PointerEvent(t,{bubbles:true,button:0,pointerType:'mouse'})));
      return 'ok';})()""" % json.dumps(pair))
    time.sleep(2)
    if res != "ok" or json.loads(js("JSON.stringify(localStorage.getItem('exunu:selected-pair'))")) != pair:
        raise RuntimeError(f"could not select {pair} ({res})")


def _click_new_analysis(timeout: float = 20) -> None:
    # The button is re-rendered after a pair switch, and a still-open menu swallows clicks.
    deadline, res = time.time() + timeout, ""
    while time.time() < deadline:
        res = js("""(function(){
          if(document.querySelector('[role=menuitem]')) {
            document.activeElement.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));
            return 'menu';
          }
          var re=new RegExp(%s,'i'), bs=[...document.querySelectorAll('button')];
          var b=bs.find(b=>/^Analy/i.test(b.innerText.trim()) && re.test(b.innerText.trim()))
             || bs.find(b=>re.test(b.innerText.trim()));
          if(!b) return 'nobtn';
          if(b.disabled) return 'disabled';
          b.click(); return 'ok';})()""" % json.dumps(TRIGGER_RE))
        if res == "ok":
            return
        time.sleep(1)
    raise RuntimeError(f"new-analysis button: {res}")


def trigger(pair: str) -> dict | None:
    before = (read_analyses().get(pair) or {}).get("result", {}).get("id")
    _select_pair(pair)
    for _ in range(CLICKS):
        _click_new_analysis()
        deadline = time.time() + WAIT_S / CLICKS
        while time.time() < deadline:
            time.sleep(3)
            entry = read_analyses().get(pair)
            if entry and entry["result"].get("id") != before:
                return entry
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trigger", action="store_true")
    ap.add_argument("--pairs", default="XAU/USD,EUR/USD")
    args = ap.parse_args()
    pairs = [p.strip() for p in args.pairs.split(",") if p.strip()]
    seen = seen_ids()
    last = 0.0
    for pair in pairs:
        if args.trigger:
            time.sleep(max(0.0, last + TRIGGER_GAP_S - time.time()))
            last = time.time()
            try:
                entry = trigger(pair)
            except RuntimeError as e:
                print(f"{pair}: trigger failed: {e}")
                entry = None
            if entry is None:
                print(f"{pair}: no new analysis after trigger")
        else:
            entry = read_analyses().get(pair)
        if entry and entry["result"]["id"] not in seen:
            path = capture(pair, entry)
            seen.add(entry["result"]["id"])
            print(f"{pair}: captured {path.name}")
        elif entry:
            print(f"{pair}: {entry['result']['id']} already captured")
    return 0


if __name__ == "__main__":
    sys.exit(main())
