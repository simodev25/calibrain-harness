"""Pinned, offline model for full simulation runs; one subprocess per active run."""
from __future__ import annotations

import asyncio
import json
import math
import os
from dataclasses import dataclass
from pathlib import Path

from ..kairos.parse import validate
from .provider import CallOutcome
from .replay_models import CHECKPOINT, LAYA_VERSION, REVISION


@dataclass(frozen=True)
class LocalTariff:
    model: str = CHECKPOINT
    max_microusd: int = 0
    evidence: str = 'Offline CPU inference; no API charges'
    revision: str = REVISION
    adapter: str = f'laya-{LAYA_VERSION}-full-state-predict-long-v1'


class LayaProvider:
    tariff = LocalTariff()

    def __init__(self, store, *, device='cpu'):
        self.store = store
        self.device = device
        if device == 'mps':
            self.tariff = LocalTariff(evidence='Offline Apple GPU inference; no API charges',
                                      adapter=f'laya-{LAYA_VERSION}-full-state-mps-fp32-v1')
        self.proc = None

    @property
    def available(self):
        return self.store.installed()

    async def _request(self, payload):
        if self.proc is None:
            script = Path(__file__).resolve().parents[2] / 'scripts/replay_laya.py'
            env = {k: os.environ[k] for k in ('HOME','PATH','TMPDIR','LANG') if k in os.environ}
            self.proc = await asyncio.create_subprocess_exec(
                str(self.store.python), '-I', '-u', str(script), '--full-run', str(self.store.root.parent),
                '--device', self.device,
                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
                env=env, limit=512*1024)
        self.proc.stdin.write(json.dumps(payload, allow_nan=False).encode()+b'\n')
        await self.proc.stdin.drain()
        line = await self.proc.stdout.readline()
        if not line:
            raise RuntimeError('laya_worker_exited')
        return json.loads(line)

    async def ask(self, payload):
        try:
            out = await asyncio.wait_for(self._request({'state':payload.state, 'questions':payload.questions}), 180)
            if 'error' in out:
                return CallOutcome('error', error=out['error'], charge_microusd=0)
            answers, usage, latency = out['answers'], out['usage'], out['latency_ms']
            if type(latency) not in (float,int) or not math.isfinite(latency) or latency < 0:
                raise ValueError('invalid_laya_latency')
            parsed, issues = validate(answers, payload.questions)
            for key, question in payload.questions.items():
                if question['type'] != 'score' or key not in parsed:
                    continue
                probs = parsed[key]['probs']
                if (not probs or len(probs) != len(question['criteria']) or
                        any(not math.isfinite(v) or not 0 <= v <= 1 for v in probs) or abs(sum(probs)-1)>0.02):
                    issues.append(f'{key}: invalid score distribution')
            if set(parsed) != set(payload.questions) or usage.get('truncated') or usage.get('options'):
                issues.append('incomplete_laya_prediction')
            return CallOutcome('invalid' if issues else 'ok', parsed, answers, latency, 0, usage,
                                {'model':CHECKPOINT, 'revision':REVISION, 'adapter':self.tariff.adapter,
                                 'device':self.device},
                               '; '.join(issues)[:1000] or None)
        except (OSError, RuntimeError, ValueError, KeyError, asyncio.TimeoutError) as exc:
            await self.close()
            raise RuntimeError('laya_worker_unavailable') from exc

    async def close(self):
        proc, self.proc = self.proc, None
        if proc is not None:
            if proc.returncode is None:
                try:
                    proc.kill()
                except ProcessLookupError:
                    pass
            await proc.wait()
