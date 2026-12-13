"""Read and compare bracket forecasts without invoking the trading engine."""
from __future__ import annotations

import asyncio
import hashlib
import json
import math
import os
import tempfile
from pathlib import Path

LAYA = 'laya-classic'
CHECKPOINT = 'convaiinnovations/laya'
REVISION = 'ed6524f5ce8961e6b8dbd25004fa9b8ac8e80ec5'
LAYA_VERSION = '0.5.12'
ADAPTER = 'compact-brackets-v2-cpu-fp32'
BRACKETS = ('long_bracket', 'short_bracket')
OPTIONS = ('target_first', 'stop_first', 'neither')


def bracket_input(saved):
    if not isinstance(saved, dict):
        return None
    state, questions = saved.get('state'), saved.get('questions')
    if not isinstance(state, dict) or not isinstance(questions, dict):
        return None
    for k in BRACKETS:
        q = questions.get(k)
        if (not isinstance(q, dict) or q.get('type') != 'choice' or not isinstance(q.get('criteria'), dict)
                or set(q['criteria']) != set(OPTIONS) or not isinstance(q.get('instructions'), str)):
            return None
    # Journal JSON sorts dictionary keys. Restore the bracket schema order used by Jev.
    return {'state': state, 'questions': {k: {**questions[k], 'criteria': {
        opt: questions[k]['criteria'][opt] for opt in OPTIONS}} for k in BRACKETS}}


def compact_market_state(state):
    """Fixed, decision-time projection for the classic 512-token checkpoint."""
    plan = state.get('trade_plan') or {}
    rates = state.get('historical_base_rates') or {}
    trend = state.get('trend_by_timeframe') or {}
    def num(value):
        return format(value, '.8g') if type(value) in (float, int) and math.isfinite(value) else 'NA'
    def fields(mapping, names):
        return '/'.join(num(mapping.get(k)) for k in names)
    essential = [state.get('last_price'), *(plan.get(k) for k in (
        'max_holding_minutes', 'long_stop_pct_below_entry', 'long_target_pct_above_entry'))]
    if any(type(x) not in (int,float) or not math.isfinite(x) or x <= 0 for x in essential):
        raise ValueError('missing_market_context')
    lines = [f"EURUSD M15 price {num(essential[0])}; horizon {num(essential[1])} min; stop/target % {num(essential[2])}/{num(essential[3])}.",
             'Historical target_first/stop_first/neither: ' + '; '.join(
                 k.split('_')[0] + ' ' + fields(rates.get(k) or {}, OPTIONS) for k in BRACKETS) + '.',
             'RSI14, last bar return %, last 12 bars return %, ATR14 %: ' + '; '.join(
                 tf + ' ' + fields(trend.get(tf) or {}, ('rsi14','return_last_bar_pct','return_last_12_bars_pct','atr14_pct'))
                 for tf in ('15m','1h','4h')) + '.',
             'Costs % at target/stop/time: ' + fields(plan, ('cost_pct_if_target_hit','cost_pct_if_stopped','cost_pct_if_closed_at_time_limit')) + '.',
             f"24h change % {num(state.get('change_24h_pct'))}; UTC hour {num((state.get('session') or {}).get('hour_utc'))}."]
    return '\n'.join(lines)


def probabilities(answers, field):
    result = {}
    for k in BRACKETS:
        answer = answers.get(k) if isinstance(answers, dict) else None
        probs = answer.get(field) if isinstance(answer, dict) else None
        if (not isinstance(probs, dict) or set(probs) != set(OPTIONS)
                or not all(type(v) in (float, int) and math.isfinite(v) and 0 <= v <= 1 for v in probs.values())
                or abs(sum(probs.values()) - 1) > .02):
            raise ValueError('invalid_bracket_forecast')
        result[k] = {label: probs[label] for label in OPTIONS}
    return result


class ReplayModels:
    def __init__(self, root):
        self.root = Path(root) / LAYA
        self.python = self.root / 'venv/bin/python'
        self.checkpoint = self.root / REVISION
        self.lock = asyncio.Lock()

    def installed(self):
        return self.python.is_file() and all((self.checkpoint / name).is_file() for name in (
            'model.safetensors', 'rl_agent_config.json', 'encoder/config.json', 'tokenizer/tokenizer.json'))

    def cache_file(self, payload):
        # Preserve the frozen option order: reordering the head can change its logits.
        key = json.dumps([CHECKPOINT, REVISION, LAYA_VERSION, ADAPTER, payload],
                         separators=(',', ':'), allow_nan=False).encode()
        return self.root / 'forecasts' / (hashlib.sha256(key).hexdigest()+'.json')

    def save(self, payload, result):
        clean = probabilities({k: {'probs': v} for k, v in result['brackets'].items()}, 'probs')
        if type(result.get('truncated')) is not bool:
            raise ValueError('missing_context_usage')
        path = self.cache_file(payload)
        value = {'status':'ready', 'model':CHECKPOINT, 'revision':REVISION, 'adapter':ADAPTER,
                 'input_key':path.stem, 'brackets':clean, 'truncated':result['truncated']}
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as f:
            tmp = Path(f.name)
            try:
                json.dump(value, f, allow_nan=False)
                f.flush()
                os.replace(tmp, path)
            finally:
                tmp.unlink(missing_ok=True)
        return value

    def cached(self, payload):
        path = self.cache_file(payload)
        try:
            value = json.loads(path.read_bytes())
            if (not isinstance(value, dict) or value.get('status') != 'ready' or value.get('input_key') != path.stem
                    or value.get('model') != CHECKPOINT or value.get('revision') != REVISION or value.get('adapter') != ADAPTER
                    or type(value.get('truncated')) is not bool or not isinstance(value.get('brackets'), dict)):
                return None
            probabilities({k: {'probs': v} for k, v in value['brackets'].items()}, 'probs')
            return value
        except (FileNotFoundError, ValueError):
            return None

    async def forecast(self, payload, *, compute):
        if (cached := self.cached(payload)) is not None:
            return cached
        if not compute:
            return {'status': 'not_computed' if self.installed() else 'not_installed', 'model':CHECKPOINT}
        if self.lock.locked():
            return {'status':'busy', 'model':CHECKPOINT}
        async with self.lock:
            return self.save(payload, await self.infer(payload))

    async def infer(self, payload):
        if not self.installed():
            raise RuntimeError('laya_not_installed')
        script = Path(__file__).resolve().parents[2] / 'scripts/replay_laya.py'
        env = {k: os.environ[k] for k in ('HOME','PATH','TMPDIR','LANG') if k in os.environ}
        env.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                   TOKENIZERS_PARALLELISM='false', PYTHONDONTWRITEBYTECODE='1')
        proc = await asyncio.create_subprocess_exec(str(self.python), '-I', str(script), '--one', str(self.root.parent),
                   stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL, env=env)
        try:
            output, _ = await asyncio.wait_for(proc.communicate(json.dumps(payload, allow_nan=False).encode()), 120)
            if proc.returncode:
                raise RuntimeError('laya_inference_failed')
            return json.loads(output)
        finally:
            if proc.returncode is None:
                proc.kill()
                await proc.wait()
