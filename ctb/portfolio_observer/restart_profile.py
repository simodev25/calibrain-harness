"""Build dedicated forward chart records from a terminal-saved chart skeleton."""
from decimal import Decimal, InvalidOperation
import re

FORWARDS = {'GoldForward': ('GOLD.pro', 'Gold', '2026122010'),
            'GBPUSDForward': ('GBPUSD.pro', 'GBP/USD', '2026122108')}


def forward_chart(skeleton: str, expert: str, preset: str, chart_id: int, digits: int) -> str:
    symbol, description, magic = FORWARDS[expert]
    if type(chart_id) is not int or not 1 <= chart_id < 2**63 or type(digits) is not int or not 1 <= digits <= 8:
        raise ValueError('invalid native chart identity')
    settings = {}
    for row in preset.splitlines():
        if not row.startswith('Inp'):
            continue
        key, delim, value = row.split('||', 1)[0].partition('=')
        if not delim or key in settings or not re.fullmatch(r'Inp[A-Za-z0-9_]+', key) or not re.fullmatch(r'[A-Za-z0-9.+-]+', value):
            raise ValueError('invalid preset input')
        settings[key] = value
    try:
        risk = Decimal(settings.get('InpRiskPercent', ''))
    except InvalidOperation as exc:
        raise ValueError('missing risk preset') from exc
    if risk != 1 or settings.get('InpAllowChart') != 'true' or settings.get('InpMagic') != magic:
        raise ValueError('only the existing 1% demo preset is supported')
    head, sep, body = skeleton.replace('\r\n', '\n').partition('<window>\n')
    if not sep or not head.startswith('<chart>\n') or '<expert>' in head or '</chart>' not in body:
        raise ValueError('unexpected saved chart layout')
    main = re.search(r'<indicator>\nname=Main\npath=\n[^<>]*</indicator>', body)
    if main is None:
        raise ValueError('missing native main window')
    fixes = {'id': chart_id, 'symbol': symbol, 'description': description, 'period_type': 0, 'period_size': 15,
             'digits': digits, 'position_time': 0, 'scale_fix': 0, 'one_click': 0, 'windows_total': 1}
    for key, value in fixes.items():
        head, count = re.subn(rf'^{key}=.*$', f'{key}={value}', head, flags=re.MULTILINE)
        if count != 1:
            raise ValueError(f'unexpected chart field {key}')
    path = f'Experts\\OpenCode\\{expert}\\{expert}.ex5'
    inputs = '\n'.join(f'{key}={value}' for key, value in settings.items())
    return (head.rstrip()+f'\n\n<expert>\nname={expert}\npath={path}\nexpertmode=1\n<inputs>\n'
            +inputs+'\n</inputs>\n</expert>\n\n<window>\nheight=100.000000\nobjects=0\n\n'
            +main.group()+'\n</window>\n</chart>\n')
