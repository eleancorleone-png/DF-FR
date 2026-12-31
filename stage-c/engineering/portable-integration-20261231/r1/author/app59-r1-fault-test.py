"""Reproduce the four APP59 review findings and exercise the extracted R1."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import mkdtemp
from zipfile import ZipFile, is_zipfile


OFFLINE = """
import os, runpy, sys
from pathlib import Path

def audit(event, args):
    if event.startswith('socket.') or event in ('subprocess.Popen', 'os.system'):
        raise RuntimeError('unexpected network or process I/O')
    if event == 'sqlite3.connect':
        path = os.fspath(args[0])
        inside = (path.startswith(Path.cwd().as_uri() + '/') if path.startswith('file:')
                  else Path(path).resolve().is_relative_to(Path.cwd()))
        if not inside:
            raise RuntimeError('SQLite outside synthetic test directory')

sys.addaudithook(audit)
sys.argv = sys.argv[1:]
"""
ENTRY = "runpy.run_path(sys.argv[0], run_name='__main__')"
LIFECYCLE = """
sys.path.insert(0, sys.argv[0])
import lifecycle
"""
SCHEMA_EXIT = LIFECYCLE + """
original = lifecycle.L._init_storage
def stop(path, app):
    original(path, app)
    os._exit(74)
lifecycle.L._init_storage = stop
lifecycle.main()
"""
BUILD_EXIT = """
from zipfile import ZipFile
original = ZipFile.writestr
def stop(self, *args, **kwargs):
    original(self, *args, **kwargs)
    self.fp.flush()
    os._exit(74)
ZipFile.writestr = stop
""" + ENTRY
LEGACY_RECEIPT_EXIT = LIFECYCLE + """
def stop(fd, mode, *args, **kwargs):
    if mode == 'w':
        os._exit(74)
    raise RuntimeError('unexpected mode')
lifecycle.os.fdopen = stop
lifecycle.main()
"""
R1_RECEIPT_EXIT = LIFECYCLE + """
original = Path.write_bytes
def stop(self, data):
    if self.name.startswith('.app59-') and self.suffix == '.tmp':
        original(self, data[:len(data)//2])
        os._exit(74)
    return original(self, data)
Path.write_bytes = stop
lifecycle.main()
"""
INIT_PUBLICATION_EXIT = LIFECYCLE + """
original = lifecycle.publish_file
def stop(pending, dest):
    if os.environ.get('APP59_TEST_AFTER_LINK') == '1':
        original(pending, dest)
    os._exit(74)
lifecycle.publish_file = stop
lifecycle.main()
"""


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def case_snapshot(case):
    return {p.name: p.read_bytes() for p in case.iterdir() if p.is_file()}


def extract(artifacts, run, version, source_basename, runtime_basename):
    unpacked = run / version
    installed = unpacked / 'installed'
    source = unpacked / 'source'
    for archive, dest in ((source_basename, source), (runtime_basename, installed)):
        with ZipFile(artifacts / archive) as zip_file:
            require(zip_file.testzip() is None, 'artifact CRC')
            zip_file.extractall(dest)
    return installed, next(source.glob('*/build_portable.py'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Processes:
    def __init__(self, installed, builder, cwd):
        self.installed = installed
        self.builder = builder
        self.cwd = cwd
        self.calls = 0

    def start(self, script, *args, after_link=False):
        self.calls += 1
        env = {'SystemRoot': os.environ['SystemRoot']} if os.name == 'nt' else {}
        if after_link:
            env['APP59_TEST_AFTER_LINK'] = '1'
        return subprocess.Popen(
            [sys.executable, '-I', '-B', '-S', '-c', OFFLINE + script, *map(str, args)],
            text=True, cwd=self.cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )

    @staticmethod
    def finish(child, code, error=None):
        out, err = child.communicate(timeout=30)
        require(child.returncode == code and (error in err if error else not err),
                f'expected exit {code}, got {child.returncode}: {out} {err}')
        return json.loads(out) if out else None

    def cli(self, case, action, body=None, *, hook=ENTRY, code=0, fault=None, after_link=False):
        args = [self.installed, case, action]
        if body is not None:
            args += ['--json', json.dumps(body)]
        if fault:
            args += ['--fault', fault]
        return self.finish(self.start(hook, *args, after_link=after_link), code)

    def prepared(self, case, *, prep=True):
        self.cli(case, 'init')
        self.cli(case, 'activate', ACTIVATION)
        order = {'intent_id': self.cli(case, 'target', target_request(1, Q, 2))['intent_id']}
        request = preflight_request(self.cli(case, 'inspect'), order)
        if prep:
            self.cli(case, 'instrument_preflight', request)
            self.cli(case, 'prepare', order)
        return order, request


def reproduce_old(proc):
    path = proc.cwd / 'old.zip'
    proc.finish(proc.start(BUILD_EXIT, proc.builder, path), 74)
    require(path.exists() and not is_zipfile(path), 'old failed ZIP reproduced')
    proc.finish(proc.start(ENTRY, proc.builder, path), 1, 'FileExistsError')
    case = proc.cwd / 'case-old-init'
    proc.cli(case, 'init', hook=SCHEMA_EXIT, code=74)
    with sqlite3.connect((case / 'mock.sqlite').as_uri() + '?mode=ro', uri=True) as db:
        require(db.execute('select count(*) from events').fetchone() == (0,), 'old schema-only DB')
    proc.cli(case, 'recover', code=2)
    proc.cli(case, 'init', code=2)

    case = proc.cwd / 'case-old-preflight'
    order, request = proc.prepared(case, prep=False)
    first = proc.cli(case, 'instrument_preflight', request)
    before = case_snapshot(case)
    replay = proc.cli(case, 'instrument_preflight', request)
    require(replay == first['preflight_proof'] and before == case_snapshot(case), 'old response drift')
    proc.cli(case, 'prepare', order)
    proc.cli(case, 'send', order, hook=LEGACY_RECEIPT_EXIT, code=74)
    path = case / f"provider-{order['intent_id']}.json"
    require(path.read_bytes() == b'', 'old empty final receipt')
    proc.cli(case, 'recover_provider', order, code=2)
    return case, order


def test_build(proc, expected):
    path = proc.cwd / 'r1-build.zip'
    proc.finish(proc.start(BUILD_EXIT, proc.builder, path), 74)
    require(not path.exists(), 'no final ZIP following interruption')
    proc.finish(proc.start(ENTRY, proc.builder, path), 0)
    proc.finish(proc.start(ENTRY, proc.builder, path), 1, 'FileExistsError')
    race = proc.cwd / 'r1-race.zip'
    rivals = [proc.start(ENTRY, proc.builder, race) for _ in range(2)]
    for child in rivals:
        child.communicate(timeout=30)
    require(sorted(child.returncode for child in rivals) == [0, 1], 'one build publisher')
    require(digest(path) == digest(race) == expected, 'deterministic valid output')


def test_init(proc, legacy_case):
    for name, hook in (('schema', SCHEMA_EXIT), ('ready', INIT_PUBLICATION_EXIT)):
        case = proc.cwd / ('case-interrupted-' + name)
        proc.cli(case, 'init', hook=hook, code=74)
        require(not (case / 'mock.sqlite').exists(), 'no database before publication')
        proc.cli(case, 'recover', code=2)
        opened = proc.cli(case, 'init')
        require(opened['ledger_events'] == 2 and opened['cash'] == 1000, 'same-name retry')
        snapshot = case_snapshot(case)
        proc.cli(case, 'init', code=2)
        require(proc.cli(case, 'recover') == opened and case_snapshot(case) == snapshot,
                'existing complete DB preserved')
    case = proc.cwd / 'case-response-lost'
    proc.cli(case, 'init', hook=INIT_PUBLICATION_EXIT, code=74, after_link=True)
    require(proc.cli(case, 'recover')['ledger_events'] == 2, 'post-publication restart')
    proc.cli(case, 'init', code=2)

    case = proc.cwd / 'case-init-race'
    rivals = [proc.start(ENTRY, proc.installed, case, 'init') for _ in range(2)]
    for child in rivals:
        child.communicate(timeout=30)
    require(sorted(child.returncode for child in rivals) == [0, 2]
            and proc.cli(case, 'recover')['ledger_events'] == 2, 'one database publisher')

    for case, content in ((legacy_case, None), (proc.cwd / 'case-corrupt', b'broken'),
                          (proc.cwd / 'case-sidecar', b'prior journal bytes')):
        if content is not None:
            case.mkdir()
            target = 'mock.sqlite-journal' if case.name == 'case-sidecar' else 'mock.sqlite'
            (case / target).write_bytes(content)
        before = case_snapshot(case)
        proc.cli(case, 'init', code=2)
        proc.cli(case, 'recover', code=2)
        after = case_snapshot(case)
        require({key: after[key] for key in before} == before, 'damaged legacy files preserved')
        require(set(after) - set(before) <= {'writer.lock'}, 'no replacement by opening DB')


def test_lifecycle(proc, old_case, old_order):
    before = proc.cli(old_case, 'recover')
    require(before['reserved_cash'] == 52, 'old case remains recoverable')
    proc.cli(old_case, 'recover_provider', old_order, code=2)
    require(proc.cli(old_case, 'recover') == before, 'legacy empty receipt preserves reserve')

    case = proc.cwd / 'case-r1-preflight'
    order, request = proc.prepared(case, prep=False)
    first = proc.cli(case, 'instrument_preflight', request)
    before = case_snapshot(case)
    require(proc.cli(case, 'instrument_preflight', request) == first and
            case_snapshot(case) == before, 'stable preflight response and bytes')
    case = proc.cwd / 'case-r1-preflight-lost'
    order, request = proc.prepared(case, prep=False)
    proc.cli(case, 'instrument_preflight', request, fault='postcommit', code=71)
    before = case_snapshot(case)
    require(proc.cli(case, 'instrument_preflight', request) == first and
            case_snapshot(case) == before, 'stable committed response after exit')
    proc.cli(case, 'prepare', order)
    proc.cli(case, 'send', order, hook=R1_RECEIPT_EXIT, code=74)
    path = case / f"provider-{order['intent_id']}.json"
    require(not path.exists(), 'receipt interruption does not publish final name')
    waiting = proc.cli(case, 'recover')
    require(waiting['reserved_cash'] == 52 and waiting['local_send_attempt_count'] == 1,
            'pending attempt and reserve')
    require(proc.cli(case, 'recover_provider', order)['provider_status'] ==
            'HOLD_NO_LOCAL_PROVIDER_RECEIPT_NO_RESEND', 'missing receipt status')
    require(proc.cli(case, 'send', order)['provider_status'] ==
            'HOLD_ATTEMPT_ALREADY_RECORDED_NO_RESEND', 'no repeat provider effect')
    for corrupt in (b'', b'{', b'{}\n'):
        path.write_bytes(corrupt)
        proc.cli(case, 'recover_provider', order, code=2)
        require(path.read_bytes() == corrupt and proc.cli(case, 'recover') == waiting,
                'corrupt receipt retained with same risk')

    case = proc.cwd / 'case-r1-cancel'
    order, _ = proc.prepared(case)
    proc.cli(case, 'send', order, fault='post_effect', code=73)
    path = case / f"provider-{order['intent_id']}.json"
    full = path.read_bytes()
    path.write_bytes(full[:-1])
    proc.cli(case, 'recover_provider', order, code=2)
    path.write_bytes(full[:-1] + b'\r\n')
    proc.cli(case, 'recover_provider', order)
    proc.cli(case, 'cancel_request', order)
    proc.cli(case, 'cancel_send', order, hook=R1_RECEIPT_EXIT, code=74)
    path = case / f"cancel-provider-{order['intent_id']}.json"
    require(not path.exists(), 'interrupted cancel receipt unpublished')
    require(proc.cli(case, 'recover_cancel', order)['cancel_provider_status'] ==
            'HOLD_NO_LOCAL_CANCEL_RECEIPT_NO_RESEND', 'missing cancel receipt status')
    require(proc.cli(case, 'cancel_send', order)['cancel_provider_status'] ==
            'HOLD_CANCEL_ATTEMPT_ALREADY_RECORDED_NO_RESEND', 'no repeat cancel effect')
    path.write_bytes(b'{}\n')
    proc.cli(case, 'recover_cancel', order, code=2)
    cancel = execution_report(order['intent_id'], 8, 'BUY', 2, 'CANCELED', 'CANCELED')
    proc.cli(case, 'ingress', cancel, code=2)
    final = proc.cli(case, 'recover')
    require(final['reserved_cash'] == 52 and final['local_cancel_attempt_count'] == 1
            and final['cancel_pending'] and final['ledger_events'] == 2
            and final['actual_qualification'] == 'NOT_RUN'
            and final['real_orders'] == final['external_dispatches'] == 0, 'cancel reserve')

    case = proc.cwd / 'case-r1-definitive-cancel'
    order, _ = proc.prepared(case)
    proc.cli(case, 'send', order)
    proc.cli(case, 'recover_provider', order)
    proc.cli(case, 'cancel_request', order)
    proc.cli(case, 'cancel_send', order, fault='post_effect', code=73)
    require(proc.cli(case, 'recover_cancel', order)['reserved_cash'] == 52,
            'complete command receipt retains reserve before definitive report')
    cancel = execution_report(order['intent_id'], 8, 'BUY', 2, 'CANCELED', 'CANCELED')
    settled = proc.cli(case, 'ingress', cancel)
    require(settled['reserved_cash'] == 0 and settled['remaining'] == 0
            and settled['ledger_events'] == 2, 'only definitive report releases reserve')


def main():
    global ACTIVATION, Q, execution_report, preflight_request, target_request
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('old_artifacts', type=Path)
    parser.add_argument('r1_artifacts', type=Path)
    parser.add_argument('run_parent', type=Path)
    args = parser.parse_args()
    run = Path(mkdtemp(prefix='app59-r1-', dir=args.run_parent.resolve()))
    old = Processes(*extract(args.old_artifacts, run, 'old', 'app59-integration-source.zip',
                             'df-fr-app59-offline.zip'), run)
    r1 = Processes(*extract(args.r1_artifacts, run, 'r1', 'app59-r1-source.zip',
                            'df-fr-app59-offline-r1.zip'), run)
    sys.path.insert(0, str(r1.installed))
    from fixtures import execution_report, preflight_request, target_request
    from lifecycle import ACTIVATION, Q

    old_case, old_order = reproduce_old(old)
    expected = digest(args.r1_artifacts / 'df-fr-app59-offline-r1.zip')
    test_build(r1, expected)
    test_init(r1, run / 'case-old-init')
    test_lifecycle(r1, old_case, old_order)
    print(json.dumps({
        'status': 'PASS_AUTHOR_R1_OFFLINE_FAULTS_PENDING_INDEPENDENT_REVIEW',
        'python': sys.version.split()[0],
        'sqlite': sqlite3.sqlite_version,
        'platform': os.name,
        'r1_archive_sha256': expected,
        'original_finding_processes': old.calls,
        'r1_verification_processes': r1.calls,
        'original_findings_reproduced': [
            'invalid final ZIP', 'schema-only final database', 'empty final receipt',
            'preflight replay response drift',
        ],
        'r1_checks': [
            'build interruption and same-name retry', 'concurrent no-clobber build',
            'schema and pre-publication initialization interruption',
            'post-publication init response loss', 'legacy and damaged cases preserved',
            'same preflight response and no journal mutation after loss or retry',
            'partial provider/cancel temporary writes and no resend',
            'invalid legacy receipts preserve reserve', 'legacy CRLF receipt accepted',
            'complete cancel receipt releases reserve only after definitive report',
        ],
        'actual_qualification': 'NOT_RUN',
        'external_dispatches': 0,
        'real_orders': 0,
    }, indent=2))


if __name__ == '__main__':
    main()
