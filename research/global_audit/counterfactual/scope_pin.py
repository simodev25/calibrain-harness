"""Historical scope from the frozen Jev decision archive; no account login exported."""
if not __debug__:raise RuntimeError('Run the historical evidence checks without -O')
SCOPE='mt5:cbd305f6fad56c182f45'
SERVER='OANDATMS-MT5'
ZONE='Europe/Warsaw'

def check_scope(scope,server,zone):
    if (scope,server,zone)!=(SCOPE,SERVER,ZONE):
        raise ValueError('Wrong historical account fingerprint, server or timezone')

def check_capture(cap):
    check_scope(cap['scope'],cap['server'],cap['timezone'])
    if not (cap['demo'] is True and cap['read_only'] is True and cap['currency']=='EUR' and cap['clock']=='BrokerClock'
            and cap['method']=='Mt5Bridge.quote_history/COPY_TICKS_INFO'):
        raise ValueError('Capture is not the historical demo EUR native read-only quote source')
