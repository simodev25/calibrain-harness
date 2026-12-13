"""Generate local bracket forecasts for an existing EURUSD M15 backtest (never calls Jev)."""
import argparse
from contextlib import redirect_stdout, closing
import json
import os
from pathlib import Path
import sqlite3
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ctb.backtest.replay_models import LAYA_VERSION, ReplayModels, bracket_input, compact_market_state, probabilities


def load(store, *, device='cpu'):
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                      TOKENIZERS_PARALLELISM='false', LAYA_CPU_AMP='off')
    from importlib.metadata import version
    import laya
    import torch
    if version('laya') != LAYA_VERSION:
        raise RuntimeError(f'Expected laya=={LAYA_VERSION}')
    torch.set_num_threads(2)
    if device == 'mps' and not torch.backends.mps.is_available():
        raise RuntimeError('Apple GPU (MPS) is not available')
    agent = laya.Agent(str(store.checkpoint.resolve()), vegaml=False, device=device, backend='eager',
                       expected_sha256={'model.safetensors':'891102d372688fc2a094dac56a384bc537b87c63f21f9f3dac0be2b7cbc8d86c'})
    if agent.device.type != device:
        raise RuntimeError(f'Laya could not load on the requested device: {device}')
    # Keep both execution paths in FP32, including multi-window inference on MPS.
    agent.amp_enabled = False
    return agent


def predict(agent, payload):
    result = agent.predict(compact_market_state(payload['state']), payload['questions'])
    return {'brackets': probabilities(result['answers'], 'probabilities'), 'truncated': result['usage']['truncated']}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    modes = p.add_mutually_exclusive_group()
    modes.add_argument('--one', action='store_true', help='read one projected input from stdin')
    modes.add_argument('--full-run', action='store_true', help='serve full decision states and question sets over stdio')
    p.add_argument('--device', choices=('cpu', 'mps'), default='cpu', help='device for --full-run only')
    p.add_argument('model_root', type=Path)
    p.add_argument('--db', type=Path, help='existing backtests journal, opened read-only')
    p.add_argument('--run')
    args = p.parse_args()
    store = ReplayModels(args.model_root)
    if args.full_run:
        with redirect_stdout(sys.stderr):
            agent = load(store, device=args.device)
        for line in sys.stdin:
            payload = json.loads(line)
            with redirect_stdout(sys.stderr):
                started = time.perf_counter()
                result = agent.predict_long(payload['state'], payload['questions'], batch_size=1)
                latency = (time.perf_counter()-started)*1000
            print(json.dumps({'answers':result['answers'], 'usage':result['usage'], 'latency_ms':latency},
                             allow_nan=False), flush=True)
        return
    if args.one:
        payload = bracket_input(json.load(sys.stdin))
        if not payload:
            p.error('invalid bracket input')
        with redirect_stdout(sys.stderr):
            result = predict(load(store), payload)
        print(json.dumps(result, allow_nan=False)); return
    if not args.db or not args.run:
        p.error('Supply --db and --run')
    with closing(sqlite3.connect(args.db.resolve().as_uri()+'?mode=ro', uri=True)) as db:
        row = db.execute('SELECT s.data,r.processed FROM runs r JOIN preview_summaries s ON s.id=r.preview_id WHERE r.id=?',
                         (args.run,)).fetchone()
        if not row or (json.loads(row[0])['symbol'],json.loads(row[0])['timeframe']) != ('EURUSD.pro','15'):
            p.error('Expected an existing EURUSD.pro M15 run')
        records = db.execute('SELECT c.input FROM calls c JOIN steps s USING(run_id,ordinal) WHERE run_id=? AND ordinal<? ORDER BY ordinal',
                             (args.run,row[1])).fetchall()
    agent = None
    computed = cached = skipped = 0
    for (raw,) in records:
        payload = bracket_input(json.loads(raw)) if raw else None
        if not payload:
            skipped += 1; continue
        if store.cached(payload) is not None:
            cached += 1; continue
        if agent is None:
            agent = load(store)
        store.save(payload, predict(agent, payload)); computed += 1
    print(json.dumps(dict(computed=computed, cached=cached, skipped=skipped)))


if __name__ == '__main__':
    main()
