"""Installed W0 entry point. All supported input is explicit and inline."""
import argparse
import json
from pathlib import Path
import sys
from .contract import ContractError, LIMIT_BYTES, canonical, parse
from .engine import run_fixture
from . import research_evidence,research_experiment,research_catalog
from . import task_store, registry, worker, catalog, projection, snapshot, native_observe, native_contract, virtual_control, virtual_contract, ledger_projection, fast_proxy, fast_contract, batch_worker, historical_archive, historical_fast_check, ura_reference, capture_index, capture_progress

def main(argv=None):
    parser = argparse.ArgumentParser(prog="df-fr")
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("validate", "plan", "run"):
        sub.add_parser(action).add_argument("runspec",type=Path)
    sub.add_parser("task-init").add_argument("database",type=Path)
    p = sub.add_parser("task-submit");p.add_argument("database",type=Path);p.add_argument("runspec",type=Path)
    for action in ("task-run","task-status"):
        p=sub.add_parser(action);p.add_argument("database",type=Path);p.add_argument("task_key")
    sub.add_parser('registry-init').add_argument('database',type=Path)
    p=sub.add_parser('registry-register');p.add_argument('database',type=Path);p.add_argument('asset_id');p.add_argument('asset_version',type=int);p.add_argument('task_key');p.add_argument('known_epoch',type=int);p.add_argument('effective_epoch',type=int);p.add_argument('valid_until_epoch',type=int)
    p=sub.add_parser('registry-revoke');p.add_argument('database',type=Path);p.add_argument('asset_id');p.add_argument('asset_version',type=int);p.add_argument('known_epoch',type=int);p.add_argument('effective_epoch',type=int)
    p=sub.add_parser('registry-match');p.add_argument('database',type=Path);p.add_argument('asset_id');p.add_argument('asset_version',type=int);p.add_argument('as_of',type=int);p.add_argument('requested_use',choices=('research','esa'))
    sub.add_parser('worker-init').add_argument('database',type=Path)
    p=sub.add_parser('worker-claim');p.add_argument('database',type=Path);p.add_argument('task_key');p.add_argument('worker_id')
    for action in ('worker-run','worker-fence-fixture'):
        p=sub.add_parser(action);p.add_argument('database',type=Path);p.add_argument('task_key');p.add_argument('worker_id');p.add_argument('generation',type=int)
    p=sub.add_parser('worker-status');p.add_argument('database',type=Path);p.add_argument('task_key')
    sub.add_parser('catalog-init').add_argument('database',type=Path)
    p=sub.add_parser('catalog-ingest');p.add_argument('database',type=Path);p.add_argument('source_file',type=Path)
    p=sub.add_parser('catalog-observe');p.add_argument('database',type=Path);p.add_argument('series');p.add_argument('decision_us',type=int)
    p=sub.add_parser('runtime-status');p.add_argument('database',type=Path);p.add_argument('--limit',type=int,default=20);p.add_argument('--after');p.add_argument('--historical-db',type=Path);p.add_argument('--historical-db-sha256');p.add_argument('--ura-root',type=Path);p.add_argument('--ura-manifest-sha256');p.add_argument('--ura-topic-catalog-sha256');p.add_argument('--ecb-reference-root',type=Path);p.add_argument('--ecb-reference-result-sha256');p.add_argument('--capture-progress-index',type=Path);p.add_argument('--capture-progress-directory',type=Path);p.add_argument('--capture-progress-index-sha256')
    p=sub.add_parser('snapshot-create');p.add_argument('database',type=Path);p.add_argument('bundle',type=Path)
    sub.add_parser('snapshot-verify').add_argument('bundle',type=Path)
    p=sub.add_parser('snapshot-restore');p.add_argument('bundle',type=Path);p.add_argument('destination',type=Path)
    p=sub.add_parser('native-observe');p.add_argument('database',type=Path);p.add_argument('series');p.add_argument('decision_us',type=int)
    p=sub.add_parser('native-submit');p.add_argument('database',type=Path);p.add_argument('experiment_id');p.add_argument('run_id');p.add_argument('branch',choices=('A','B'));p.add_argument('series');p.add_argument('decision_us',type=int)
    sub.add_parser('native-virtual-control')
    p=sub.add_parser('virtual-submit');p.add_argument('database',type=Path);p.add_argument('experiment_id');p.add_argument('run_id');p.add_argument('branch',choices=('A','B'))
    p=sub.add_parser('virtual-ledger');p.add_argument('database',type=Path);p.add_argument('task_key');p.add_argument('--offset',type=int,default=0);p.add_argument('--limit',type=int,default=20)
    sub.add_parser('fast-proxy-control')
    p=sub.add_parser('fast-submit');p.add_argument('database',type=Path);p.add_argument('experiment_id');p.add_argument('run_id');p.add_argument('branch',choices=('A','B'))
    sub.add_parser('match-fixture-control')
    sub.add_parser('match-fixture-submit').add_argument('database',type=Path)
    sub.add_parser('match-fixture-credential').add_argument('database',type=Path)
    sub.add_parser('typed-batch-control')
    p=sub.add_parser('typed-batch-prepare-admit');p.add_argument('database',type=Path);p.add_argument('--controls-sha256',required=True)
    sub.add_parser('typed-batch-native-admit').add_argument('database',type=Path)
    sub.add_parser('typed-batch-summary').add_argument('database',type=Path)
    sub.add_parser('typed-rank-control')
    p=sub.add_parser('typed-prepare-submit');p.add_argument('database',type=Path);p.add_argument('--control-sha256',required=True)
    p=sub.add_parser('typed-native-child-submit');p.add_argument('database',type=Path);p.add_argument('parent_task_key');p.add_argument('--parent-receipt-sha256',required=True)
    p=sub.add_parser('research-catalog-list');p.add_argument('--catalog-sha256',required=True)
    p=sub.add_parser('research-catalog-submit');p.add_argument('database',type=Path);p.add_argument('experiment_id');p.add_argument('--catalog-sha256',required=True);p.add_argument('--profile-sha256',required=True)
    p=sub.add_parser('research-experiment-submit');p.add_argument('database',type=Path);p.add_argument('experiment_id');p.add_argument('protocol_sha256');p.add_argument('implementation_sha256');p.add_argument('seed',type=int);p.add_argument('seed_version');p.add_argument('budget_version');p.add_argument('budget_sha256')
    p=sub.add_parser('research-check-submit');p.add_argument('database',type=Path);p.add_argument('root',type=Path);p.add_argument('selector',choices=('X06a','X01a'));p.add_argument('run_id')
    p=sub.add_parser('worker-batch');p.add_argument('database',type=Path);p.add_argument('worker_id');p.add_argument('--max-tasks',type=int,default=8);p.add_argument('--after')
    p=sub.add_parser('historical-import-dev');p.add_argument('archive',type=Path);p.add_argument('database',type=Path)
    sub.add_parser('historical-inventory').add_argument('database',type=Path)
    sub.add_parser('historical-decision-view').add_argument('database',type=Path)
    sub.add_parser('historical-fast-check').add_argument('archive',type=Path)
    p=sub.add_parser('ura-reference');p.add_argument('root',type=Path);p.add_argument('selector');p.add_argument('--manifest-sha256',required=True);p.add_argument('--topic-catalog-sha256')
    p=sub.add_parser('capture-index-build');p.add_argument('archive',type=Path);p.add_argument('output',type=Path)
    p=sub.add_parser('capture-index-asof');p.add_argument('index',type=Path);p.add_argument('cutoff_ns',type=int);p.add_argument('--index-sha256',required=True)
    p=sub.add_parser('capture-index-consume');p.add_argument('index',type=Path);p.add_argument('checkpoint_directory',type=Path);p.add_argument('cutoff_ns',type=int);p.add_argument('--index-sha256',required=True);p.add_argument('--max-messages',type=int,default=4096)
    ns = parser.parse_args(argv)
    try:
        if ns.action == "task-init":
            out=task_store.init(ns.database)
        elif ns.action == "task-submit":
            with ns.runspec.open("rb") as stream:
                out=task_store.submit(ns.database,stream.read(LIMIT_BYTES + 1))
        elif ns.action == "task-run":
            out=task_store.execute(ns.database,ns.task_key)
        elif ns.action == "task-status":
            out=task_store.inspect(ns.database,ns.task_key)
        elif ns.action == 'registry-init':
            out=registry.init(ns.database)
        elif ns.action == 'registry-register':
            out=registry.register(ns.database,ns.asset_id,ns.asset_version,ns.task_key,ns.known_epoch,ns.effective_epoch,ns.valid_until_epoch)
        elif ns.action == 'registry-revoke':
            out=registry.revoke(ns.database,ns.asset_id,ns.asset_version,ns.known_epoch,ns.effective_epoch)
        elif ns.action == 'registry-match':
            out=registry.match(ns.database,ns.asset_id,ns.asset_version,ns.as_of,ns.requested_use)
        elif ns.action == 'worker-init':
            out=worker.init(ns.database)
        elif ns.action == 'worker-claim':
            out=worker.claim(ns.database,ns.task_key,ns.worker_id)
        elif ns.action == 'worker-run':
            out=worker.run_claimed(ns.database,ns.task_key,ns.worker_id,ns.generation)
        elif ns.action == 'worker-fence-fixture':
            out=worker.fence_fixture(ns.database,ns.task_key,ns.worker_id,ns.generation)
        elif ns.action == 'worker-status':
            out=worker.status(ns.database,ns.task_key)
        elif ns.action == 'catalog-init':
            out=catalog.init(ns.database)
        elif ns.action == 'catalog-ingest':
            with ns.source_file.open('rb') as stream:
                out=catalog.ingest(ns.database,stream.read(LIMIT_BYTES+1))
        elif ns.action == 'catalog-observe':
            out=catalog.observe(ns.database,ns.series,ns.decision_us)
        elif ns.action == 'runtime-status':
            out=projection.project(ns.database,ns.limit,ns.after,ns.historical_db,ns.historical_db_sha256,ns.ura_root,ns.ura_manifest_sha256,ns.ecb_reference_root,ns.ecb_reference_result_sha256,ns.capture_progress_index,ns.capture_progress_directory,ns.capture_progress_index_sha256,ura_topic_catalog_pin=ns.ura_topic_catalog_sha256)
        elif ns.action == 'ura-reference':
            out=ura_reference.lookup(ns.root,ns.selector,ns.manifest_sha256,ns.topic_catalog_sha256)
        elif ns.action in ('capture-index-build','capture-index-asof'):
            try:
                out=capture_index.build(ns.archive,ns.output) if ns.action=='capture-index-build' else capture_index.asof(ns.index,ns.cutoff_ns,ns.index_sha256)
            except Exception:
                # Consistent with the fixed standalone source: do not expose
                # private paths, raw fields or source exception messages.
                raise ContractError('CAPTURE_INDEX_REJECTED') from None
        elif ns.action == 'capture-index-consume':
            try:out=capture_progress.consume(ns.index,ns.checkpoint_directory,ns.cutoff_ns,ns.index_sha256,ns.max_messages)
            except Exception:raise ContractError('CAPTURE_PROGRESS_REJECTED') from None
        elif ns.action == 'snapshot-create':
            out=snapshot.create(ns.database,ns.bundle)
        elif ns.action == 'snapshot-verify':
            out=snapshot.verify(ns.bundle)
        elif ns.action == 'snapshot-restore':
            out=snapshot.restore(ns.bundle,ns.destination)
        elif ns.action == 'native-observe':
            out=native_observe.observe(ns.database,ns.series,ns.decision_us)
        elif ns.action == 'native-submit':
            payload=native_contract.freeze(ns.database,ns.experiment_id,ns.run_id,ns.branch,ns.series,ns.decision_us)
            out=task_store.submit(ns.database,payload,_captured_native=True)
        elif ns.action == 'native-virtual-control':
            out=virtual_control.run()
        elif ns.action == 'virtual-submit':
            payload=virtual_contract.freeze(ns.experiment_id,ns.run_id,ns.branch)
            out=task_store.submit(ns.database,payload,_captured_virtual=True)
        elif ns.action == 'virtual-ledger':
            out=ledger_projection.detail(ns.database,ns.task_key,ns.offset,ns.limit)
        elif ns.action == 'fast-proxy-control':
            out=fast_proxy.run()
        elif ns.action == 'fast-submit':
            payload=fast_contract.freeze(ns.experiment_id,ns.run_id,ns.branch)
            out=task_store.submit(ns.database,payload,_captured_fast=True)
        elif ns.action == 'match-fixture-control':
            from . import match_fixture
            out=match_fixture.literal_control()
        elif ns.action == 'match-fixture-submit':
            from . import match_fixture
            out=task_store.submit(ns.database,match_fixture.freeze(),_captured_virtual=True)
        elif ns.action == 'match-fixture-credential':
            from . import match_fixture
            out=match_fixture.capture(ns.database)
        elif ns.action == 'typed-batch-control':
            from . import typed_rank_batch_entry as E
            out=E.control_readout()
        elif ns.action == 'typed-batch-prepare-admit':
            from . import typed_rank_batch_entry as E
            out=E.admit_prepare(ns.database,ns.controls_sha256)
        elif ns.action == 'typed-batch-native-admit':
            from . import typed_rank_batch_entry as E
            out=E.admit_native(ns.database)
        elif ns.action == 'typed-batch-summary':
            from . import typed_rank_batch_entry as E
            out=E.summary(ns.database)
        elif ns.action == 'typed-rank-control':
            from .typed_rank_compute import controls
            from .contract import digest
            v=controls();out={**v,'control_sha256':digest(v)}
        elif ns.action == 'typed-prepare-submit':
            from .typed_rank_contract import freeze_prepare
            out=task_store.submit(ns.database,freeze_prepare(ns.control_sha256),_captured_experiment=True)
        elif ns.action == 'typed-native-child-submit':
            from .typed_rank_contract import freeze_child
            out=task_store.submit(ns.database,freeze_child(ns.database,ns.parent_task_key,ns.parent_receipt_sha256),_captured_experiment=True)
        elif ns.action == 'research-catalog-list':
            out=research_catalog.list_installed(ns.catalog_sha256)
        elif ns.action == 'research-catalog-submit':
            payload=research_catalog.freeze(ns.experiment_id,ns.catalog_sha256,ns.profile_sha256)
            out=task_store.submit(ns.database,payload,_captured_experiment=True)
        elif ns.action == 'research-experiment-submit':
            payload=research_experiment.freeze(ns.experiment_id,ns.protocol_sha256,ns.implementation_sha256,ns.seed,ns.seed_version,ns.budget_version,ns.budget_sha256)
            out=task_store.submit(ns.database,payload,_captured_experiment=True)
        elif ns.action == 'research-check-submit':
            payload=research_evidence.freeze(ns.root,ns.selector,ns.run_id)
            out=task_store.submit(ns.database,payload,_captured_research=True)
        elif ns.action == 'worker-batch':
            out=batch_worker.run(ns.database,ns.worker_id,ns.max_tasks,ns.after)
        elif ns.action == 'historical-import-dev':
            out=historical_archive.import_dev(ns.archive,ns.database)
        elif ns.action == 'historical-inventory':
            out=historical_archive.inventory(ns.database)
        elif ns.action == 'historical-decision-view':
            out=historical_archive.decision_view(ns.database)
        elif ns.action == 'historical-fast-check':
            out=historical_fast_check.run(ns.archive)
        else:
            with ns.runspec.open("rb") as stream:
                spec = parse(stream.read(LIMIT_BYTES + 1))
            if isinstance(spec,research_experiment.ExperimentSpec):
                raise ContractError("FIXED_EXPERIMENT_ADMISSION_REQUIRED")
            if isinstance(spec,research_evidence.EvidenceSpec):
                raise ContractError("FIXED_RESEARCH_CAPTURE_REQUIRED")
            if isinstance(spec,native_contract.NativeSpec):
                raise ContractError('NATIVE_CATALOG_CAPTURE_REQUIRED')
            if isinstance(spec,virtual_contract.VirtualSpec):
                raise ContractError('VIRTUAL_FIXED_CAPTURE_REQUIRED')
            if isinstance(spec,fast_contract.FastSpec):
                raise ContractError('FAST_FIXED_CAPTURE_REQUIRED')
            plan = spec.plan()
            if ns.action == "validate":
                out = {"status":"VALID_SYNTHETIC_SPEC", **plan}
            elif ns.action == "plan":
                out = {"status":"PLANNED_SYNTHETIC_ONLY", **plan}
            else:
                out = run_fixture(spec)
        sys.stdout.buffer.write(canonical(out) + b"\n")
        return 0
    except (ContractError,task_store.TaskError,registry.RegistryError,worker.WorkerError,catalog.CatalogError,projection.ProjectionError,snapshot.SnapshotError,native_observe.NativeError,virtual_control.VirtualControlError,ledger_projection.LedgerProjectionError,fast_proxy.FastProxyError,batch_worker.BatchError,historical_archive.HistoricalError,historical_fast_check.HistoricalFastError,ura_reference.UraReferenceError,research_evidence.ResearchEvidenceError,research_experiment.ResearchExperimentError,research_catalog.ResearchCatalogError) as exc:
        print(json.dumps({"status":"REFUSED", "reason":str(exc), "real_orders":0}, sort_keys=True), file=sys.stderr)
        return 2
    except OSError:
        print(json.dumps({"status":"FAILED", "reason":"CONFIG_UNREADABLE", "real_orders":0}, sort_keys=True), file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
