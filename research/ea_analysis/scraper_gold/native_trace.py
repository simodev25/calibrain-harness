"""Parse the MT5 tester trace of a native Scraper Gold run into canonical events.

Input: the terminal `Tester/logs/*.log` block for one Scraper Gold run, after the
leading `<code>\\t<flags>\\t<wallclock>\\t` fields have been stripped, i.e. lines
shaped `Core 01\\t<server time>   <message>`.

This is the *reference* side of the mission (see MISSION.md). It performs no
inference beyond the literal text: unknown lines are counted, not guessed.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field, asdict

# --- line grammars (server time + literal tester/EA message) ------------------

RE_TIME = re.compile(r"^(?P<time>\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2})\s{2,}(?P<msg>.*)$")
RE_PREFIX = re.compile(r"^Core 01\t")

RE_PLACE = re.compile(
    r"^(?P<side>buy|sell) stop (?P<lot>[\d.]+) (?P<sym>\S+) at (?P<px>[\d.]+) "
    r"sl: (?P<sl>[\d.]+) tp: (?P<tp>[\d.]+) "
    r"\((?P<bid>[\d.]+) / (?P<ask>[\d.]+) / (?P<last>[\d.]+)\)$")
RE_PLACE_FAIL = re.compile(
    r"^failed (?P<side>buy|sell) stop (?P<lot>[\d.]+) (?P<sym>\S+) at (?P<px>[\d.]+) "
    r"sl: (?P<sl>[\d.]+) tp: (?P<tp>[\d.]+) \[(?P<reason>[^\]]+)\]$")
RE_CANCEL = re.compile(
    r"^order canceled \[#(?P<ticket>\d+) (?P<side>buy|sell) stop (?P<lot>[\d.]+) "
    r"(?P<sym>\S+) at (?P<px>[\d.]+)\]$")
RE_CANCEL_EOT = re.compile(
    r"^order canceled due end of test \[#(?P<ticket>\d+) (?P<side>buy|sell) stop "
    r"(?P<lot>[\d.]+) (?P<sym>\S+) at (?P<px>[\d.]+)\]$")
RE_TRIGGER = re.compile(
    r"^order \[#(?P<ticket>\d+) (?P<side>buy|sell) stop (?P<lot>[\d.]+) (?P<sym>\S+) "
    r"at (?P<px>[\d.]+)\] triggered$")
RE_DEAL = re.compile(
    r"^deal #(?P<deal>\d+) (?P<side>buy|sell) (?P<lot>[\d.]+) (?P<sym>\S+) at "
    r"(?P<px>[\d.]+) done \(based on order #(?P<order>\d+)\)$")
RE_MODIFY = re.compile(
    r"^position modified \[#(?P<ticket>\d+) (?P<side>buy|sell) (?P<lot>[\d.]+) "
    r"(?P<sym>\S+) (?P<open>[\d.]+) sl: (?P<sl>[\d.]+) tp: (?P<tp>[\d.]+)\]$")
RE_SL = re.compile(
    r"^stop loss triggered #(?P<ticket>\d+) (?P<side>buy|sell) (?P<lot>[\d.]+) "
    r"(?P<sym>\S+) (?P<open>[\d.]+) sl: (?P<sl>[\d.]+) tp: (?P<tp>[\d.]+) "
    r"\[#(?P<close>\d+) (?P<cside>buy|sell) (?P<clot>[\d.]+) (?P<csym>\S+) at (?P<cpx>[\d.]+)\]$")
RE_TP = re.compile(
    r"^take profit triggered #(?P<ticket>\d+) (?P<side>buy|sell) (?P<lot>[\d.]+) "
    r"(?P<sym>\S+) (?P<open>[\d.]+) sl: (?P<sl>[\d.]+) tp: (?P<tp>[\d.]+) "
    r"\[#(?P<close>\d+) (?P<cside>buy|sell) (?P<clot>[\d.]+) (?P<csym>\S+) at (?P<cpx>[\d.]+)\]$")
RE_MARKET_CLOSE = re.compile(
    r"^market (?P<side>buy|sell) (?P<sym>\S+), close #(?P<ticket>\d+) "
    r"\((?P<bid>[\d.]+) / (?P<ask>[\d.]+) / (?P<last>[\d.]+)\)$")
RE_EA = re.compile(r"^EdgeLab Scraper Gold MT5 (?P<ver>[\d.]+) \| (?P<what>.*)$")
RE_EXTENDED_CLOSE = re.compile(
    r"^market (?P<side>buy|sell) (?P<lot>[\d.]+) (?P<sym>\S+), close #(?P<ticket>\d+) "
    r"\((?P<bid>[\d.]+) / (?P<ask>[\d.]+) / (?P<last>[\d.]+)\)$")
RE_MARGIN = re.compile(
    r"^EdgeLab Scraper Gold MT5 v[\d.]+ \| Scrap (?P<engine>[ABCD]) (?P<side>Buy|Sell)Stop "
    r"\| insufficient free margin to cover this and existing pending orders "
    r"\| retcode=(?P<retcode>\d+) error=(?P<error>\d+) freeMargin=(?P<free_margin>[\d.-]+)"
    r"(?: \| (?P<similar_messages_suppressed>\d+) similar messages suppressed)?$")
RE_CANCEL_FAILED = re.compile(
    r"^failed cancel order #(?P<ticket>\d+) (?P<side>buy|sell) stop (?P<lot>[\d.]+) "
    r"(?P<sym>\S+) at (?P<px>[\d.]+) sl: (?P<sl>[\d.]+) tp: (?P<tp>[\d.]+) "
    r"\[(?P<reason>[^\]]+)\]$")

FLOAT_FIELDS = ("px", "sl", "tp", "bid", "ask", "last", "lot", "open", "clot", "cpx")


@dataclass
class Event:
    seq: int
    time: str
    kind: str
    data: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {"seq": self.seq, "time": self.time, "kind": self.kind, "data": self.data}


def _to_float(d: dict) -> dict:
    out = {}
    for k, v in d.items():
        if k in FLOAT_FIELDS:
            out[k] = float(v)
        elif k in ("ticket", "deal", "order", "close"):
            out[k] = int(v)
        else:
            out[k] = v
    return out


def classify(msg: str):
    """Return (kind, data) for a message, or (None, None) if not a trade event."""
    m = RE_PLACE.match(msg)
    if m:
        return "place_stop", _to_float(m.groupdict())
    m = RE_PLACE_FAIL.match(msg)
    if m:
        return "place_failed", _to_float(m.groupdict())
    m = RE_CANCEL.match(msg)
    if m:
        return "cancel", _to_float(m.groupdict())
    m = RE_CANCEL_EOT.match(msg)
    if m:
        return "cancel_eot", _to_float(m.groupdict())
    m = RE_TRIGGER.match(msg)
    if m:
        return "trigger", _to_float(m.groupdict())
    m = RE_DEAL.match(msg)
    if m:
        return "deal", _to_float(m.groupdict())
    m = RE_MODIFY.match(msg)
    if m:
        return "modify", _to_float(m.groupdict())
    m = RE_SL.match(msg)
    if m:
        return "sl_trigger", _to_float(m.groupdict())
    m = RE_TP.match(msg)
    if m:
        return "tp_trigger", _to_float(m.groupdict())
    m = RE_MARKET_CLOSE.match(msg)
    if m:
        return "market_close", _to_float(m.groupdict())
    m = RE_EA.match(msg)
    if m:
        return "ea", {"what": m.group("what")}
    return None, None


def parse(text: str, *, extended=False):
    """Yield canonical Events; return (events, counts, unknown) via parse_report."""
    events = []
    counts = Counter()
    unknown = []
    for line in text.splitlines():
        line = RE_PREFIX.sub("", line)
        tm = RE_TIME.match(line)
        if not tm:
            continue
        time, msg = tm.group("time"), tm.group("msg")
        if extended and (close := RE_EXTENDED_CLOSE.fullmatch(msg)):
            kind, data = 'market_close', _to_float(close.groupdict())
        elif extended and (margin := RE_MARGIN.fullmatch(msg)):
            d = margin.groupdict()
            kind, data = 'margin_refused', dict(engine=d['engine'], side=d['side'].lower(),
                                                  retcode=int(d['retcode']), error=int(d['error']),
                                                  free_margin=float(d['free_margin']))
            if d['similar_messages_suppressed'] is not None:
                data['similar_messages_suppressed'] = int(d['similar_messages_suppressed'])
        elif extended and (failed := RE_CANCEL_FAILED.fullmatch(msg)):
            kind, data = 'cancel_failed', _to_float(failed.groupdict())
        else:
            kind, data = classify(msg)
        if kind is None:
            counts["_non_event"] += 1
            if msg.strip() and not msg.startswith(("GOLD.pro", "MetaTester", "cloud", "initial",
                                                   "successfully", "VirtualApple", "143428",
                                                   "1478", "59588", "17996", "expert file",
                                                   "9190", "initial deposit", "225 Kb", "login",
                                                   "initialization", "test Experts", "log file",
                                                   "final balance", "connection")):
                unknown.append(msg)
            continue
        counts[kind] += 1
        events.append(Event(len(events) + 1, time, kind, data))
    return events, counts, unknown


def parse_report(text: str, *, extended=False):
    events, counts, unknown = parse(text, extended=extended)
    return {"events": events, "counts": dict(counts), "unknown": unknown}


def load(path, *, extended=False):
    with open(path, encoding="utf-8") as fh:
        return parse_report(fh.read(), extended=extended)


def main(argv=None):
    import argparse
    import json
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("trace")
    ap.add_argument("--jsonl", type=argparse.FileType("w"))
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--extended", action="store_true", help="include market-close requests and extra refusals")
    args = ap.parse_args(argv)
    rep = load(args.trace, extended=args.extended)
    if args.jsonl:
        for e in rep["events"]:
            args.jsonl.write(json.dumps(e.as_dict(), sort_keys=True) + "\n")
    if args.summary or not args.jsonl:
        print(json.dumps({"counts": rep["counts"],
                          "n_events": len(rep["events"]),
                          "unknown": rep["unknown"][:20]}, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
