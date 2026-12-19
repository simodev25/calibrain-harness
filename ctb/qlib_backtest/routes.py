"""Read-only data input and isolated, local Qlib jobs for the web dashboard."""
from __future__ import annotations

import asyncio
import json
import math
import os
import re
import signal
import time
from pathlib import Path
from uuid import uuid4

from aiohttp import web

from .dataset import SOURCE, SYMBOL, load, split

PREFIX = '/api/qlib-backtests'
BASE = Path(__file__).resolve().parents[2]
ACTIVE = {'queued', 'running'}


def _write(path, value):
    part = path.with_suffix('.tmp')
    part.write_text(json.dumps(value, allow_nan=False))
    part.replace(path)


class Jobs:
    def __init__(self, root):
        self.root = root.resolve()
        self.python = self.root / 'venv/bin/python'
        self.upstream = self.root / 'upstream'
        self.snapshot = self.root / 'candles.json'
        self.runs = self.root / 'runs'
        self.previews = {}
        self.task = None
        self.current = None

    def catalog(self):
        details = None
        note = None
        installed = self.python.is_file() and (self.upstream / 'scripts/dump_bin.py').is_file()
        if installed:
            try:
                snapshot = load(self.snapshot)
                details = {'id': snapshot.digest, 'start': snapshot.start, 'end': snapshot.end, 'bars': len(snapshot.bars)}
            except FileNotFoundError:
                note = 'Aucun export OANDA installé.'
            except (ValueError, OSError, OverflowError):
                note = 'Export OANDA illisible ou incomplet.'
        else:
            note = 'Environnement Qlib local indisponible.'
        return {'ready': bool(details), 'dataset': details, 'reason': note,
                'symbol': SYMBOL, 'source': SOURCE, 'timeframe': 'M15', 'engine': 'Microsoft Qlib 0.9.8'}

    def state(self, ident, *, report=False):
        if not re.fullmatch('[a-f0-9]{32}', ident):
            raise web.HTTPNotFound()
        directory = self.runs / ident
        try:
            state = json.loads((directory / 'state.json').read_text())
            if state['status'] in ACTIVE and ident != self.current:
                state.update(status='failed', error='Simulation interrompue : aucun processus actif.')
            if report and state['status'] == 'succeeded':
                state['report'] = json.loads((directory / 'report.json').read_text())
        except FileNotFoundError:
            raise web.HTTPNotFound() from None
        return state

    def preview(self, data):
        if set(data) != {'dataset_id', 'start', 'end', 'cost_bps'}:
            raise ValueError('Paramètres de simulation invalides')
        snapshot = load(self.snapshot)
        if data['dataset_id'] != snapshot.digest:
            raise ValueError('Les données ont changé ; revérifier avant de lancer.')
        cost = data['cost_bps']
        if type(cost) not in (float, int) or not math.isfinite(cost) or not 0 <= cost <= 50:
            raise ValueError('Le coût doit être compris entre 0 et 50 pb par côté.')
        window = split(snapshot, data['start'], data['end'])
        ident, now = uuid4().hex, time.monotonic()
        self.previews = {k: v for k, v in self.previews.items() if now - v[0] < 900}
        if len(self.previews) >= 64:
            self.previews.pop(next(iter(self.previews)))
        self.previews[ident] = (now, data)
        return {'id': ident, 'train_count': len(window.train), 'test_count': len(window.test),
                'test_start': window.test_start, 'excluded': window.excluded}

    def start(self, token):
        if self.task and not self.task.done():
            raise web.HTTPConflict(text='Une simulation Qlib est déjà en cours.')
        if not isinstance(token, str) or token not in self.previews:
            raise ValueError('Vérification expirée : revérifier les données.')
        stamp, data = self.previews.pop(token)
        if time.monotonic() - stamp >= 900 or load(self.snapshot).digest != data['dataset_id']:
            raise ValueError('Vérification expirée : revérifier les données.')
        ident = uuid4().hex
        directory = self.runs / ident
        directory.mkdir(parents=True)
        state = {'id': ident, 'status': 'queued', 'created': time.time(), 'start': data['start'],
                 'end': data['end'], 'cost_bps': data['cost_bps']}
        _write(directory / 'state.json', state)
        _write(directory / 'job.json', {'start': data['start'], 'end': data['end'], 'cost_bps': data['cost_bps'],
                                       'digest': data['dataset_id'], 'snapshot': str(self.snapshot),
                                       'upstream': str(self.upstream)})
        self.current = ident
        self.task = asyncio.create_task(self.execute(directory, state))
        return state.copy()

    async def execute(self, directory, state):
        state['status'] = 'running'
        proc = None
        try:
            _write(directory / 'state.json', state)
            # No credentials, MT5 settings, project configuration or untrusted command.
            env = {'PATH': '/opt/homebrew/bin:/usr/bin:/bin', 'HOME': str(directory), 'TMPDIR': str(directory),
                   'PYTHONPATH': str(BASE), 'PYTHONNOUSERSITE': '1', 'OMP_NUM_THREADS': '1',
                   'OPENBLAS_NUM_THREADS': '1', 'MLFLOW_ALLOW_FILE_STORE': 'true'}
            if (self.root / 'venv/lib/libomp.dylib').is_file():
                env['DYLD_LIBRARY_PATH'] = str(self.root / 'venv/lib')
            proc = await asyncio.create_subprocess_exec(str(self.python), '-B', '-m', 'ctb.qlib_backtest.worker',
                                                        str(directory / 'job.json'), cwd=directory, env=env,
                                                        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
                                                        start_new_session=True)
            async with asyncio.timeout(600):
                with (directory / 'worker.log').open('wb') as log:
                    remaining = 1024 * 1024
                    while buf := await proc.stdout.read(8192):
                        if remaining > 0:
                            log.write(buf[:remaining])
                            remaining -= len(buf)
                code = await proc.wait()
            if code != 0 or not (directory / 'report.json').is_file():
                raise RuntimeError('Échec du calcul Qlib. Le détail est dans le journal local du run.')
            state['status'] = 'succeeded'
        except asyncio.CancelledError:
            state['status'] = 'cancelled'
        except TimeoutError:
            state.update(status='failed', error='Qlib a dépassé le délai de 10 minutes.')
        except (RuntimeError, OSError):
            state.update(status='failed', error='Échec du calcul Qlib. Consulter worker.log dans le dossier du run.')
        finally:
            if proc is not None and state['status'] != 'succeeded':
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                await proc.communicate()
            _write(directory / 'state.json', state)

    async def stop(self):
        if self.task and not self.task.done():
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
            if self.current:
                state = self.state(self.current)
                if state['status'] in ACTIVE:
                    state['status'] = 'cancelled'
                    _write(self.runs / self.current / 'state.json', state)


def register(app, root: Path):
    jobs = Jobs(root)

    async def body(req):
        data = await req.json()
        if type(data) is not dict:
            raise ValueError('Objet JSON requis')
        return data

    def checked(fn):
        async def handle(req):
            try:
                return await fn(req)
            except (ValueError, OverflowError, FileNotFoundError) as exc:
                return web.json_response({'error': str(exc)}, status=400)
        return handle

    async def catalog(_):
        return web.json_response(await asyncio.to_thread(jobs.catalog))

    async def available():
        status = await asyncio.to_thread(jobs.catalog)
        if not status['ready']:
            raise web.HTTPServiceUnavailable(text=status['reason'])

    @checked
    async def preview(req):
        await available()
        return web.json_response(await asyncio.to_thread(jobs.preview, await body(req)))

    @checked
    async def launch(req):
        await available()
        data = await body(req)
        if set(data) != {'preview_id'}:
            raise ValueError('Vérification préalable requise')
        return web.json_response(jobs.start(data['preview_id']), status=202)

    async def runs(_):
        paths = sorted(jobs.runs.glob('*/state.json'), key=lambda p: p.stat().st_mtime, reverse=True)[:50]
        return web.json_response([jobs.state(p.parent.name) for p in paths if re.fullmatch('[a-f0-9]{32}', p.parent.name)])

    async def detail(req):
        return web.json_response(jobs.state(req.match_info['id'], report=True))

    async def cancel(req):
        ident = req.match_info['id']
        state = jobs.state(ident)
        if state['status'] in ACTIVE and ident == jobs.current:
            await jobs.stop()
        return web.json_response(jobs.state(ident))

    async def export(req):
        ident = req.match_info['id']
        if jobs.state(ident)['status'] != 'succeeded':
            raise web.HTTPNotFound()
        return web.FileResponse(jobs.runs / ident / 'fills.csv',
                                headers={'Content-Disposition': f'attachment; filename="qlib-{ident[:8]}.csv"'})

    async def cleanup(_):
        await jobs.stop()

    app.on_cleanup.append(cleanup)
    app.add_routes([web.get(PREFIX + '/catalog', catalog), web.post(PREFIX + '/preview', preview),
                    web.get(PREFIX + '/runs', runs), web.post(PREFIX + '/runs', launch),
                    web.get(PREFIX + '/runs/{id}', detail), web.post(PREFIX + '/runs/{id}/cancel', cancel),
                    web.get(PREFIX + '/runs/{id}/trades.csv', export)])
    return app
