from configparser import ConfigParser
from pathlib import Path


RELEASES = Path(__file__).resolve().parents[1] / 'mql5' / 'releases'
REFERENCE = RELEASES / 'TokyoNikkei-v0.1-filtre-dollar'
MERGED = RELEASES / 'TokyoNikkei-v0.1-filtre-dollar-M5-M15'
EA = 'TokyoNikkeiResidualLab.mq5'


def test_only_the_tester_timeframe_gate_changes():
    reference = (REFERENCE / EA).read_text()
    old = '_Symbol!="USDJPY.pro" || _Period!=PERIOD_M15 || _Digits!=3 ||'
    new = '_Symbol!="USDJPY.pro" || (_Period!=PERIOD_M5 && _Period!=PERIOD_M15) || _Digits!=3 ||'
    assert reference.count(old) == 1
    assert (MERGED / EA).read_text() == reference.replace(old, new)
    for include in ('JapanHolidays.mqh', 'ResidualGate.mqh', 'TokyoResidual.mqh'):
        assert (MERGED / include).read_bytes() == (REFERENCE / include).read_bytes()


def test_both_presets_resolve_to_one_protected_tester_binary():
    ref = ConfigParser()
    ref.read(REFERENCE / 'Tester-stop20-filtre-dollar.ini')
    names = set()
    for period in ('M5', 'M15'):
        path = MERGED / f'Tester-stop20-filtre-dollar-{period}.ini'
        config = ConfigParser()
        assert config.read(path) == [str(path)]
        assert config.sections() == ref.sections()
        for section in ref.sections():
            assert set(config[section]) == set(ref[section])
            for key in ref[section]:
                if section == 'Tester' and key in {'period', 'expert', 'report'}:
                    continue
                assert config[section][key] == ref[section][key], (section, key)
        t = config['Tester']
        assert t['Period'] == period
        assert t['Expert'].split('\\') == [MERGED.name, 'TokyoNikkeiResidualLab.ex5']
        names.add(t['Report'])
    assert len(names) == 2
