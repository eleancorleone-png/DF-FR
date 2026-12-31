"""Independent synthetic CLI / read-only SQLite regression for DF-FR pool attribution."""
import argparse
from collections import Counter
from contextlib import closing
from copy import deepcopy
from decimal import Decimal
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import mkdtemp


ALPHA = 'SYNTHETIC_TEST_ALPHA'
BETA = 'SYNTHETIC_TEST_BETA'
OWNERS = (ALPHA + ':1', ALPHA + ':2', BETA + ':2')
A1, A2, B2 = OWNERS
SOURCE = 'SYNTHETIC_TEST_SOURCE'
ACCOUNT = 'SYNTHETIC_ACCOUNT'
BASE, QUOTE = 'SYNBASE', 'SYNQUOTE'
SYMBOL = BASE + QUOTE
STATE_KEYS = ('cash', 'holding', 'fees', 'remaining', 'reserved_cash', 'reserved_units')


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(value):
    return sha256(canonical(value).encode()).hexdigest()


def qualification(strategy, version):
    return dict(strategy=strategy, version=version, account=ACCOUNT, source=SOURCE,
                scope='SIMULATED_QUALIFICATION_ONLY', max_target_ticks=4 if strategy == BETA else 6,
                real_execution_authorized=False)


def grant(q):
    return dict(schema='synthetic-esa-test-grant/v1', qualification_sha=digest(q),
                status=q['scope'], strategy=q['strategy'], version=q['version'], account=ACCOUNT,
                source=SOURCE, max_target_ticks=q['max_target_ticks'], first_tick=1,
                valid_until_tick=9, actual_qualification='NOT_RUN', real_execution_authorized=False)


def activation():
    hashes = [digest(grant(qualification(strategy, version)))
              for strategy, version in ((ALPHA, 1), (ALPHA, 2), (BETA, 2))]
    return dict(schema='synthetic-owner-pool-control/v1', mode='OFFLINE_MOCK_ONLY',
                controller='SIMULATED_OWNER_FIXTURE', account=ACCOUNT, revision=1,
                grant_hashes=sorted(hashes), real_execution_authorized=False,
                credential_access=False, external_dispatch_allowed=False, cancel_existing_risk_only=True)


def config(revision=1, version=1, budgets=(160, 0, 120)):
    return dict(revision=revision, alpha_version=version, budgets=dict(zip(OWNERS, budgets)),
                control_revision=1, activation_sha=digest(activation()))


def targets(tick, revision, alpha, beta, *, version=1, retired=None):
    envelopes = []
    for strategy, ver, quantity in ((BETA, 2, beta), (ALPHA, version, alpha)):
        q = qualification(strategy, ver)
        t = dict(scope='SYNTHETIC_TARGET_ONLY', strategy=strategy, version=ver, account=ACCOUNT,
                 source=SOURCE, qualification_sha=digest(q), tick=tick, target_ticks=quantity)
        envelopes.append(dict(schema='synthetic-strategy-target-boundary/v1', mode='OFFLINE_MOCK_ONLY',
                              target=t, grant=grant(q), control_revision=1,
                              activation_sha=digest(activation())))
    return dict(tick=tick, config_revision=revision, targets=envelopes,
                retiring_targets={} if retired is None else {A1: retired})


def decimal(ticks, places):
    return f'{Decimal(ticks).scaleb(-places):.{places}f}'


def account(cash, holding, cash_lock=0, units_lock=0):
    balances = [
        dict(asset=QUOTE, free=decimal(cash - cash_lock, 2), locked=decimal(cash_lock, 2)),
        dict(asset=BASE, free=decimal(holding - units_lock, 3), locked=decimal(units_lock, 3)),
    ]
    return dict(uid=777, accountType='SPOT', permissions=['SPOT'], canTrade=True,
                canDeposit=False, canWithdraw=False, updateTime=217, balances=balances)


def preflight(intent, cash, holding):
    info = dict(timezone='UTC', serverTime=217, rateLimits=[], exchangeFilters=[], symbols=[
        dict(symbol=SYMBOL, status='TRADING', baseAsset=BASE, quoteAsset=QUOTE,
             baseAssetPrecision=3, quoteAssetPrecision=2, baseCommissionPrecision=3,
             quoteCommissionPrecision=2, orderTypes=['LIMIT'], isSpotTradingAllowed=True,
             isMarginTradingAllowed=False, permissions=['SPOT'], defaultSelfTradePreventionMode='NONE',
             allowedSelfTradePreventionModes=['NONE'], filters=[
                 dict(filterType='PRICE_FILTER', minPrice='0.01', maxPrice='900.00', tickSize='0.01'),
                 dict(filterType='LOT_SIZE', minQty='0.001', maxQty='0.100', stepSize='0.001'),
                 dict(filterType='MIN_NOTIONAL', minNotional='0.25', applyToMarket=False, avgPriceMins=0),
             ]),
    ])
    fee = dict(scope='SYNTHETIC_FEE_BOUND_ONLY', fee_asset=QUOTE, quote_precision=2,
               max_quote_fee_per_base_step='0.01', base_step='0.001', real_fee_verified=False)
    evidence = dict(exchange_info=info, account=account(cash, holding), fee_policy=fee)
    return dict(intent_id=intent['intent_id'],
                window=dict(scope='SYNTHETIC_PREFLIGHT_LOGICAL_ONLY', source=SOURCE,
                            known_tick=intent['target']['tick'], valid_until_tick=9),
                source_hashes={key: digest(value) for key, value in evidence.items()}, **evidence)


def report(intent, seq, last, cumulative, fee, trade_id=None):
    tick, qty = intent['target']['tick'], abs(intent['delta'])
    iid = intent['intent_id']
    cancel = trade_id is None
    status = 'CANCELED' if cancel else 'FILLED' if cumulative == qty else 'PARTIALLY_FILLED'
    e = dict(e='executionReport', E=216 + seq, s=SYMBOL, c=('CXL' if cancel else 'SYN') + iid[:32],
             S='BUY' if intent['delta'] > 0 else 'SELL', o='LIMIT', f='GTC', q=decimal(qty, 3),
             p='250.00', P='0', F='0', g=-1, C='SYN' + iid[:32] if cancel else '',
             x='CANCELED' if cancel else 'TRADE', X=status, r='NONE', i=100 + tick,
             l=decimal(last, 3), z=decimal(cumulative, 3), L='250.00' if last else '0',
             n=decimal(fee, 2), N=None if cancel else QUOTE, T=216 + seq,
             t=-1 if cancel else trade_id, I=seq, w=False, m=False, M=False, O=100,
             Z=decimal(cumulative * 25, 2), Y=decimal(last * 25, 2), Q='0', V='NONE')
    return dict(subscriptionId=17, event=e)


# Run the installed CLI with no candidate modules imported by this harness.
# Limit subprocess and socket operations and keep file/SQLite access in owned trees.
GUARD = """
import os, pathlib, runpy, sys
from urllib.parse import unquote, urlsplit
entry, scratch, mode = sys.argv[1:4]
runtime = pathlib.Path(sys.executable).resolve().parent
entry, scratch = pathlib.Path(entry).resolve(), pathlib.Path(scratch).resolve()

def inside(path, root):
    return path == root or root in path.parents

def check(raw, writable=False):
    if isinstance(raw, int):
        return
    path = pathlib.Path(os.fsdecode(raw)).resolve()
    if inside(path, scratch) or (not writable and (inside(path, entry) or inside(path, runtime))):
        return
    print('AUDIT_BLOCKED_FILE', file=sys.stderr)
    raise SystemExit(97)

def hook(event, args):
    if event.startswith(('socket.', 'subprocess.', 'os.exec', 'os.spawn', 'os.posix_spawn',
                         'os.startfile', 'ctypes.', 'winreg.')) or event == 'os.system':
        print('AUDIT_BLOCKED_OPERATION', file=sys.stderr)
        raise SystemExit(97)
    if event == 'open':
        flags = args[2]
        check(args[0], bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC)))
    if event == 'sqlite3.connect':
        raw = args[0]
        if str(raw).startswith('file:'):
            raw = unquote(urlsplit(raw).path)
            if os.name == 'nt' and raw.startswith('/'):
                raw = raw[1:]
        check(raw, True)
    if event in ('os.mkdir', 'os.rmdir', 'os.remove', 'os.chmod'):
        check(args[0], True)
    if event in ('os.rename', 'os.link', 'os.symlink'):
        check(args[0], True)
        check(args[1], True)

sys.addaudithook(hook)
if mode == 'probe-socket':
    import socket
    socket.socket()
elif mode == 'probe-file':
    (entry.parent / 'owned-sentinel.txt').read_bytes()
elif mode == 'probe-process':
    import subprocess
    subprocess.run([sys.executable, '-V'], check=True)
else:
    sys.argv = [str(entry), *sys.argv[4:]]
    runpy.run_path(str(entry), run_name='__main__')
"""


class Case:
    def __init__(self, base, entry, label):
        self.base, self.entry, self.root = base, entry, base / ('case-' + label)
        self.calls = []

    def guest(self, mode, args):
        env = {key: os.environ[key] for key in ('SYSTEMROOT', 'WINDIR', 'SYSTEMDRIVE')
               if key in os.environ}
        env.update(TEMP=str(self.base), TMP=str(self.base), TMPDIR=str(self.base))
        return subprocess.run([sys.executable, '-I', '-B', '-c', GUARD, str(self.entry),
                               str(self.base), mode, *args], cwd=self.base, env=env,
                              capture_output=True, text=True, timeout=20)

    def call(self, action, obj=None, *, rc=0, fault=None):
        arguments = [str(self.root), action]
        if obj is not None:
            arguments.extend(('--json', canonical(obj)))
        if fault:
            arguments.extend(('--fault', fault))
        proc = self.guest('cli', arguments)
        self.calls.append(dict(action=action, input=obj, fault=fault, exit=proc.returncode,
                               output=json.loads(proc.stdout) if proc.stdout else None))
        assert proc.returncode == rc and not proc.stderr, (action, proc.returncode, proc.stderr)
        result = self.calls[-1]['output']
        if result is not None:
            assert result.get('real_orders', 0) == result.get('external_dispatches', 0) == 0
            assert result.get('real_execution_authorized', False) is False
        return result

    def read(self):
        path = self.root / 'mock.sqlite'
        with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
            assert db.execute('PRAGMA integrity_check').fetchall() == [('ok',)]
            assert db.execute('PRAGMA foreign_key_check').fetchall() == []
            assert db.execute('PRAGMA application_id').fetchone() == (0x4446435A,)
            query = lambda sql: db.execute(sql).fetchall()
            return dict(
                schema=query("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"),
                facts=query('SELECT * FROM source_facts ORDER BY seq'),
                checkpoint=query('SELECT * FROM authority_checkpoint'),
                events=query('SELECT * FROM events ORDER BY seq'),
                postings=query('SELECT * FROM postings ORDER BY event_id,ordinal'),
                balances=query('SELECT * FROM balances ORDER BY mock_account,unit'),
            )

    def unchanged(self, action, obj=None, *, rc=2, fault=None):
        before = self.read()
        result = self.call(action, obj, rc=rc, fault=fault)
        assert self.read() == before, action
        return result

    def open(self, cfg):
        self.call('init')
        self.call('activate', activation())
        self.call('pool_config', cfg)

    def admit(self, request, delta, slices):
        result = self.call('portfolio_target', request)
        intent = result['portfolio_intent']
        assert intent['intent_id'] == digest(request) and intent['delta'] == delta
        assert [(row['owner'], row['quantity']) for row in intent['slices']] == slices
        return intent

    def prepare(self, intent, cash, holding):
        iid = {'intent_id': intent['intent_id']}
        self.call('instrument_preflight', preflight(intent, cash, holding))
        self.call('prepare', iid)
        return iid

    def submit(self, intent, cash, holding):
        iid = self.prepare(intent, cash, holding)
        self.call('send', iid)
        self.call('recover_provider', iid)
        return iid

    def verify(self, expected, state):
        """Rebuild economics from independent trade splits and venue decimal fields."""
        db = self.read()
        assert db['schema'] == [(name,) for name in
                                ('authority_checkpoint', 'balances', 'events', 'postings', 'source_facts')]
        facts = [(row[1], json.loads(row[2]), row[-1]) for row in db['facts']]
        head = digest({'scope': 'STAGE_C_ARTIFICIAL_POOL_ATTRIBUTION_ONLY', 'journal': 'EMPTY'})
        for row in db['facts']:
            assert sha256(row[2].encode()).hexdigest() == row[3]
            head = digest([head, list(row)])
        assert db['checkpoint'] == [(1, len(facts), head)]
        links = [(sid, eid, item['data']) for sid, item, eid in facts if eid]
        trace = {item['data']['raw']['event']['I']: item['data']['raw']['event']
                 for _, item, _ in facts if item['kind'] == 'raw_trace'}
        assert len(links) == len(expected) == len(state['pool']['fills'])
        assert len(db['events']) == 2 + len(expected) == state['ledger_events']
        assert len({eid for _, eid, _ in links}) == len(links)
        assert [row[1] for row in db['events']][2:] == [eid for _, eid, _ in links]
        opening = [
            ('L01', 0, 'origin', 'PAPER', -1000), ('L01', 1, 'wallet', 'PAPER', 1000),
            ('L01', 2, 'origin', 'COUPON', -20), ('L01', 3, 'storage', 'COUPON', 20),
            ('L02', 0, 'origin', 'PAPER', -1000), ('L02', 1, 'storage', 'PAPER', 1000),
        ]
        postings = opening.copy()
        buckets = {owner: Counter() for owner in OWNERS}
        for (report_id, splits), (sid, eid, normalized), allocation in zip(
                expected, links, state['pool']['fills']):
            assert normalized['report_id'] == f'E{report_id}'
            raw = trace[report_id]
            quote = int(Decimal(raw['Y']) * 100)
            qty = int(Decimal(raw['l']) * 1000)
            fee = int(Decimal(raw['n']) * 100)
            direction = 1 if raw['S'] == 'BUY' else -1
            assert sum(count for _, count, _ in splits) == qty and sum(f for _, _, f in splits) == fee
            assert quote == qty * 25
            changes = [('storage', 'COUPON', -direction * qty), ('wallet', 'COUPON', direction * qty),
                       ('wallet', 'PAPER', -direction * quote - fee), ('storage', 'PAPER', direction * quote)]
            if fee:
                changes.append(('fee-sink', 'PAPER', fee))
            postings.extend((eid, i, *line) for i, line in enumerate(changes))
            assert (allocation['source_id'], allocation['economic_event'], allocation['report_id']) == (
                sid, eid, f'E{report_id}')
            wanted = []
            for owner, count, share in splits:
                cash_change = -direction * count * 25 - share
                wanted.append(dict(owner=owner, quantity=count, quote=count * 25,
                                   fee=share, cash_change=cash_change))
                buckets[owner].update(holding=direction * count, cash_change=cash_change, fees=share)
            assert allocation['allocations'] == wanted
        assert sorted(postings) == sorted(db['postings'])
        balances = Counter()
        unit_totals = Counter()
        for _, _, owner, unit, amount in postings:
            balances[owner, unit] += amount
            unit_totals[unit] += amount
        assert all(total == 0 for total in unit_totals.values())
        assert all(balances[owner, unit] == amount for owner, unit, amount in db['balances'])
        assert (state['cash'], state['holding'], state['fees']) == (
            balances['wallet', 'PAPER'], balances['wallet', 'COUPON'], balances['fee-sink', 'PAPER'])
        responsibility = state['pool']['responsibility']
        for owner in OWNERS:
            for key in ('holding', 'cash_change', 'fees'):
                assert responsibility[owner][key] == buckets[owner][key], (owner, key)
        assert sum(item['reserved_cash'] for item in responsibility.values()) == state['reserved_cash']
        assert sum(item['reserved_units'] for item in responsibility.values()) == state['reserved_units']
        assert sum(item['budget_available'] for item in responsibility.values()) + (
            state['pool']['unallocated_budget']) == state['cash'] - state['reserved_cash']
        return dict(calls=self.calls, final=state, sqlite=db)


def state_is(state, expected):
    assert tuple(state[key] for key in STATE_KEYS) == expected, (STATE_KEYS, expected, state)


def economics(c):
    c.open(config())
    c.unchanged('portfolio_target', targets(1, 1, 4, 3))  # 175 exposure, within both budgets
    unsupported = targets(1, 1, 2, 3)
    unsupported['targets'][1]['target']['version'] = 8
    c.unchanged('portfolio_target', unsupported)
    request = targets(1, 1, 2, 3)
    first = c.admit(request, 5, [(A1, 2), (B2, 3)])
    retry = c.unchanged('portfolio_target', request, rc=0)
    assert retry['status'] == 'REPLAY_IDENTICAL_NO_NEW_EFFECT'
    c.unchanged('portfolio_target', targets(1, 1, 2, 2))
    state_is(c.call('recover'), (1000, 0, 0, 5, 130, 0))
    c.unchanged('pool_config', config(2, 2, (52, 160, 120)))
    ref = c.submit(first, 1000, 0)
    one = report(first, 201, 1, 1, 1, 1201)
    state_is(c.call('ingress', one), (974, 1, 1, 4, 104, 0))
    c.unchanged('pool_config', config(2, 2, (51, 160, 120)))
    upgraded = config(2, 2, (52, 160, 120))
    split = c.call('pool_config', upgraded)['pool']['responsibility']
    assert split[A1]['capital_used'] == 52 and split[A2]['capital_used'] == 0
    c.unchanged('pool_config', upgraded, rc=0)
    c.unchanged('pool_config', config(2, 2, (53, 160, 120)))
    late = report(first, 202, 3, 4, 1, 1202)
    unknown = deepcopy(late)
    unknown['event']['c'] = 'SYN' + 'f' * 32
    c.unchanged('ingress', unknown)
    wrong_order = deepcopy(late)
    wrong_order['event']['i'] += 300
    c.unchanged('ingress', wrong_order)
    c.call('cancel_request', ref)
    state_is(c.call('cancel_send', ref), (974, 1, 1, 4, 104, 0))
    cancel = report(first, 204, 0, 4, 0)
    c.unchanged('ingress', cancel)  # Cumulative cancellation arrives ahead of its trade evidence.
    c.unchanged('ingress', late, rc=72, fault='precommit')
    c.call('ingress', late, rc=71, fault='postcommit')
    state_is(c.call('recover'), (898, 4, 2, 1, 26, 0))
    c.unchanged('ingress', late, rc=0)
    alias = deepcopy(late)
    alias['event']['I'] = 203
    c.call('ingress', alias)
    c.unchanged('ingress', alias, rc=0)
    state_is(c.call('ingress', cancel), (898, 4, 2, 0, 0, 0))
    c.unchanged('portfolio_target', targets(2, 1, 2, 2, version=2, retired=0))
    c.unchanged('portfolio_target', targets(2, 2, 2, 2, version=1, retired=0))
    flat = c.admit(targets(2, 2, 2, 2, version=2, retired=0), 0, [])
    assert flat['target']['virtual_units'] == {A1: 0, A2: 2, B2: 2}
    neutral = c.call('recover')
    state_is(neutral, (898, 4, 2, 0, 0, 0))
    assert neutral['pool']['responsibility'][A1]['holding'] == 2
    assert neutral['pool']['responsibility'][A2]['holding'] == 0
    buy = c.admit(targets(3, 2, 4, 1, version=2, retired=0), 1, [(A2, 1)])
    c.submit(buy, 898, 4)
    state_is(c.call('ingress', report(buy, 205, 1, 1, 1, 1205)), (872, 5, 3, 0, 0, 0))
    sell = c.admit(targets(4, 2, 0, 1, version=2, retired=1), -3, [(A1, 1), (A2, 1), (B2, 1)])
    c.submit(sell, 872, 5)
    locked = c.unchanged('account_snapshot', account(872, 5, units_lock=3), rc=0)
    assert locked['snapshot'] == 'MATCHED_SYNTHETIC_ONLY'
    state_is(locked, (872, 5, 3, 3, 0, 3))
    end = c.call('ingress', report(sell, 206, 3, 3, 2, 1206))
    state_is(end, (945, 2, 5, 0, 0, 0))
    return c.verify([(201, [(A1, 1, 1)]), (202, [(A1, 1, 0), (B2, 2, 1)]),
                     (205, [(A2, 1, 1)]), (206, [(A1, 1, 1), (A2, 1, 1), (B2, 1, 0)])], end)


def trade_conflict(c):
    c.open(config(budgets=(80, 0, 40)))
    c.unchanged('portfolio_target', targets(1, 1, 1, 2))  # only Beta exceeds its budget
    first = c.admit(targets(1, 1, 2, 1), 3, [(A1, 2), (B2, 1)])
    c.submit(first, 1000, 0)
    one = report(first, 301, 1, 1, 0, 1301)
    c.call('ingress', one)
    clash = deepcopy(one)
    clash['event'].update(I=302, n='0.01')
    state = c.call('ingress', clash)
    assert state['status'] == 'HOLD_CONTRADICTORY_SOURCE' and state['pool']['admission'] == 'HOLD'
    state_is(state, (975, 1, 0, 2, 52, 0))
    c.unchanged('ingress', clash, rc=0)
    c.unchanged('pool_config', config(2, 2, (80, 80, 40)))
    end = c.call('ingress', report(first, 303, 2, 3, 1, 1303))
    state_is(end, (924, 3, 1, 0, 0, 0))
    assert end['status'] == 'HOLD_CONTRADICTORY_SOURCE'
    c.unchanged('portfolio_target', targets(2, 1, 0, 0))
    matched = c.unchanged('account_snapshot', account(924, 3), rc=0)
    assert matched['snapshot'] == 'MATCHED_SYNTHETIC_ONLY' and matched['pool']['admission'] == 'HOLD'
    return c.verify([(301, [(A1, 1, 0)]), (303, [(A1, 1, 1), (B2, 1, 0)])], end)


def unsent_switch(c):
    c.open(config())
    first = c.admit(targets(1, 1, 1, 1), 2, [(A1, 1), (B2, 1)])
    c.call('abandon_unsent', {'intent_id': first['intent_id']})
    state_is(c.call('recover'), (1000, 0, 0, 0, 0, 0))
    second = c.admit(targets(2, 1, 1, 1), 2, [(A1, 1), (B2, 1)])
    ref = c.prepare(second, 1000, 0)
    upgrade = config(2, 2, (160, 160, 120))
    c.unchanged('pool_config', upgrade)
    c.unchanged('abandon_unsent', ref)
    c.unchanged('cancel_request', ref)
    c.call('pause')
    c.unchanged('send', ref)
    c.unchanged('pool_config', upgrade)
    c.unchanged('abandon_unsent', ref)
    state = c.call('recover')
    state_is(state, (1000, 0, 0, 2, 52, 0))
    assert state['pending_prepared'] and state['local_send_attempt_count'] == 0
    return c.verify([], state)


def missing_receipt(c):
    c.open(config())
    first = c.admit(targets(1, 1, 1, 1), 2, [(A1, 1), (B2, 1)])
    ref = c.prepare(first, 1000, 0)
    c.unchanged('send', ref, rc=72, fault='precommit')
    assert not tuple(c.root.glob('provider-*.json'))
    c.call('send', ref, rc=71, fault='postcommit')
    absent = c.unchanged('recover_provider', ref, rc=0)
    assert absent['provider_status'] == 'HOLD_NO_LOCAL_PROVIDER_RECEIPT_NO_RESEND'
    no_retry = c.unchanged('send', ref, rc=0)
    assert no_retry['provider_status'] == 'HOLD_ATTEMPT_ALREADY_RECORDED_NO_RESEND'
    assert not tuple(c.root.glob('provider-*.json'))
    c.unchanged('ingress', report(first, 401, 1, 1, 0, 1401))
    conflict = c.call('account_snapshot', account(975, 1, cash_lock=26))
    assert conflict['snapshot'] == 'MISMATCH_HOLD_NO_POSTING'
    state_is(conflict, (1000, 0, 0, 2, 52, 0))
    state = c.unchanged('account_snapshot', account(1000, 0, cash_lock=52), rc=0)
    assert state['snapshot'] == 'MATCHED_SYNTHETIC_ONLY'
    assert state['status'] == 'HOLD_CONTRADICTORY_SOURCE' and state['local_send_attempt_count'] == 1
    return c.verify([], state)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--entry', type=Path, required=True)
    parser.add_argument('--scratch', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not sys.flags.optimize
    entry = args.entry.resolve(strict=True)
    base = Path(mkdtemp(prefix='cold-', dir=args.scratch.resolve(strict=True)))
    cases = (economics, trade_conflict, unsent_switch, missing_receipt)
    probes = {}
    probe_case = Case(base, entry, 'probe')
    for mode in ('probe-socket', 'probe-process', 'probe-file'):
        proc = probe_case.guest(mode, [])
        assert proc.returncode == 97 and 'AUDIT_BLOCKED_' in proc.stderr, (mode, proc.stderr)
        probes[mode] = proc.returncode
    results = {test.__name__: test(Case(base, entry, test.__name__)) for test in cases}
    output = dict(schema='df-fr-pool-attribution-independent-cli/v1', python=sys.version.split()[0],
                  sqlite=sqlite3.sqlite_version, process_count=sum(len(c['calls']) for c in results.values()),
                  audit_probe_exits=probes, real_orders=0, external_dispatches=0,
                  actual_qualification='NOT_RUN', scenarios=results)
    with args.output.open('x', encoding='utf-8', newline='\n') as receipt:
        json.dump(output, receipt, ensure_ascii=False, indent=2)
        receipt.write('\n')
    print(canonical({key: value for key, value in output.items() if key != 'scenarios'}))


if __name__ == '__main__':
    main()
