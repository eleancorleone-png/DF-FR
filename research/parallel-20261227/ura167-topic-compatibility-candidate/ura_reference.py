"""Read-only URA reference query for the fixed research package and additive deltas.
No live registry, no task admission, no network, no execution/ESA permissions.
Use original schema/content validation receipt for the base; check current bytes,
asset integrity and reference identities on each bounded query.
"""
import json,hashlib,re
from pathlib import Path

# Reviewed current manifest receipt; activation of later explicitly pinned
# manifests still anchors to the same immutable base. A pin is NOT authority.
REVIEWED_MANIFEST_SHA256='d65003a8fe9f47f1d9b10e90997c7695f9c0bdb10edd65dc5a016fcecd318024'
SOURCE_LOOKUP_SHA256='db0d5b5fc00d4e4e76d535733bf9b00cad9c38b93c3566c1292a95275694ec94'
MANIFEST_NAME='URA-LIVE-REFERENCE.json'
MAX_REFERENCE_BYTES=1024*1024
MAX_MANIFEST_BYTES=65536
MAX_DELTAS=64
BASE_DELIVERY_COMMIT='e9d8e498b9ec8b475939133625c984c5f768c303'
BASE_FILES={'URA-ASSETS.jsonl': '136f406672e57b3d7943f63782d916b92ce0fc1002d4dcd764c0b8d8d3803b41', 'URA-EVIDENCE-MATRIX.json': '0e5940fffa713467e25526a1bc6d0ff04a770b55c0d0acbb4a611d9312739605', 'URA-EXPERIMENT-POOL.json': '8562862f799c599b29d5e958ffb824213a599271c4cc564cd031e417130f70af', 'URA-INDEX.json': '6bf97fbff7424225dd8d3db0a33b80d782340836a31325bf264cb0fcbfa0031d', 'URA-TRANSFER.md': 'dde7bc8e5fc402fcf4fae7c3eb4c1566f9af7102062d23e85c0893d58bbde471'}
# Finite, independently verified topic evidence catalog. Reference only; not the experiment pool.
# Each entry pins immutable public source-result bytes verified at its stated Git commit.
REVIEWED_TOPICS=json.loads("{\"experiments/ebr-external-component-contracts-20261228/asset-delta.jsonl\":{\"asset_content_hash\":\"1ef3e063ecc956b109f7ff4b716f17e61213b14985b924aa310173dde6d7f71b\",\"asset_id\":\"URA-EBR-EXTERNAL-COMPONENT-CONTRACTS-20261228-1\",\"experiment_id\":\"EBR02/06\",\"manifest_entry\":{\"asset_file\":\"experiments/ebr-external-component-contracts-20261228/asset-delta.jsonl\",\"asset_sha256\":\"e4a14efd7da083adcab2bfba50908df2885886018bf24dbaaaab1293b57879de\",\"evidence_file\":\"experiments/ebr-external-component-contracts-20261228/evidence-delta.json\",\"evidence_sha256\":\"ccce588d8c598576ab14cd6d46150c299bd53c77c04950fddc679e8df70001c6\",\"result_commit\":\"7e7aaff0ead1393169096f10cee48343f78f6887\"},\"parent_assets\":[\"URA-EBR00-HISTORICAL-TRANSFER-20261228-1\"],\"result_path\":\"research/ebr-20261228/qlib-098-ast-scoped-trial/actual.json\",\"result_ref\":\"git:blob:cc6097451ad8ad97af3aa2e0a7b2066ba050423c\",\"result_sha256\":\"1a6759cea78f864269ab67c67ab7161b04ea7e05ab0be9f9f66b410609c5929c\"},\"experiments/ebr00-historical-transfer-20261228/asset-delta.jsonl\":{\"asset_content_hash\":\"b19118ba43fa05056c3f335d1142e70de9ed6ab7119d4196a7c6c799be433790\",\"asset_id\":\"URA-EBR00-HISTORICAL-TRANSFER-20261228-1\",\"experiment_id\":\"EBR00\",\"manifest_entry\":{\"asset_file\":\"experiments/ebr00-historical-transfer-20261228/asset-delta.jsonl\",\"asset_sha256\":\"920e1535517f8bf84b15d216445a069293d2a621a8d9bfa6de37427306017e63\",\"evidence_file\":\"experiments/ebr00-historical-transfer-20261228/evidence-delta.json\",\"evidence_sha256\":\"9aa40bb21f219edcdca10d1177a76e8389fdfc9671269194be7185dc334b6606\",\"result_commit\":\"27fc2add4e04f1173b0ab0b126882bf859fe87d3\"},\"parent_assets\":[\"URA-R12-1\",\"URA-ER07-1\"],\"result_path\":\"research/ebr-20261228/EBR00-HISTORICAL-COVERAGE-AND-BLIND-SPOTS.md\",\"result_ref\":\"git:blob:d3d3aa9041a22faa711f649b6ea38a05db404fc9\",\"result_sha256\":\"9950379f6db74847da95de7a72be3186a7a0ddc6290e9deb9cdcf10955b15308\"},\"experiments/ebr01-joint-factor-mechanism-20261228/asset-delta.jsonl\":{\"asset_content_hash\":\"c8f794d837a0a9f63d369e3f41e703f09ad27f3ad94d5906ee9bf3b85f1a5ac7\",\"asset_id\":\"URA-EBR01-JOINT-FACTOR-MECHANISM-20261228-1\",\"experiment_id\":\"EBR01\",\"manifest_entry\":{\"asset_file\":\"experiments/ebr01-joint-factor-mechanism-20261228/asset-delta.jsonl\",\"asset_sha256\":\"cb58c723321c8e616724ed665d4707693ed4ce5a99e13c344b1871c52657be63\",\"evidence_file\":\"experiments/ebr01-joint-factor-mechanism-20261228/evidence-delta.json\",\"evidence_sha256\":\"f8a38e905fb0f7bf0a87ce5c02a4b43c60743c5f4284063ad820aba39b42b1b7\",\"result_commit\":\"60090ae38851292fceff040060708da3e75461ec\"},\"parent_assets\":[\"URA-EBR00-HISTORICAL-TRANSFER-20261228-1\"],\"result_path\":\"research/ebr-20261228/ebr01-joint-factor-mechanism/result.json\",\"result_ref\":\"git:blob:17a737dc328636345a24dce3facddebf54d5ee11\",\"result_sha256\":\"594411420214d88b95bf245371eaca7b83e595192d2c2877f41d337955aae94b\"},\"experiments/ebr03-fed2021-aggregate-20261228/asset-delta.jsonl\":{\"asset_content_hash\":\"a35e8808d5497e42b82415ada702febf855e4db7158ec9c5c524aad39c96a143\",\"asset_id\":\"URA-EBR03-FEDS2021-MECHANISMS-20261228-1\",\"experiment_id\":\"EBR03\",\"manifest_entry\":{\"asset_file\":\"experiments/ebr03-fed2021-aggregate-20261228/asset-delta.jsonl\",\"asset_sha256\":\"8c18aa013b035530d13f31a70f1aa5e71dea258a2f4b3db8e8e4f9f588541fb3\",\"evidence_file\":\"experiments/ebr03-fed2021-aggregate-20261228/evidence-delta.json\",\"evidence_sha256\":\"5a225c5f9d28151044c5ffe348031076e1c2299892e3952f8046e64d7bc1412d\",\"result_commit\":\"60090ae38851292fceff040060708da3e75461ec\"},\"parent_assets\":[\"URA-EBR00-HISTORICAL-TRANSFER-20261228-1\"],\"result_path\":\"research/ebr-20261228/ebr03-osap-fed2021/actual-summary.json\",\"result_ref\":\"git:blob:b5ef0fbfce9caddbecb23713be551adba9605fd4\",\"result_sha256\":\"fe053aeda82c494404507aee6403cd08a9352c9148dbcdd786070315738c3d1b\"},\"experiments/ebr03-ff-vintage-20261228/asset-delta.jsonl\":{\"asset_content_hash\":\"15b04be8918bd78af81d96175246dc0c90a5f5ba559d3de95e2d7aba6528bbf7\",\"asset_id\":\"URA-EBR03-FF-VINTAGE-20261228-1\",\"experiment_id\":\"EBR03\",\"manifest_entry\":{\"asset_file\":\"experiments/ebr03-ff-vintage-20261228/asset-delta.jsonl\",\"asset_sha256\":\"810909770e59c3f5804b1f9514750090758cc98701dfeef209d196823ac2d1bb\",\"evidence_file\":\"experiments/ebr03-ff-vintage-20261228/evidence-delta.json\",\"evidence_sha256\":\"b611fdae64de63a67a7eed5c7516de8e72636265da8cf6dc4a046d191b5c3ac0\",\"result_commit\":\"39e79e98f1423d332699a77d2fdbee8295b22eec\"},\"parent_assets\":[\"URA-EBR00-HISTORICAL-TRANSFER-20261228-1\"],\"result_path\":\"research/ebr-20261228/ebr03-fama-french-vintage/actual-summary.json\",\"result_ref\":\"git:blob:b96c6fad57aae23c3ace4cc47fb362d9d2d4db12\",\"result_sha256\":\"e9bd3e4c798ef14099781faaea082fb3ebe19b4acbdec576d54376df6cba1d9f\"},\"experiments/ebr06-hma-cadence-20261228/asset-delta.jsonl\":{\"asset_content_hash\":\"926a08b5affa676af252758f4d788541b356cba4eac32b8bbc432c19e6c0af85\",\"asset_id\":\"URA-EBR06-HMA-CADENCE-20261228-1\",\"experiment_id\":\"EBR06/HMA\",\"manifest_entry\":{\"asset_file\":\"experiments/ebr06-hma-cadence-20261228/asset-delta.jsonl\",\"asset_sha256\":\"a7226b3888e40fc83819b2c885ecc491dfd524f43d5f99c4906a66530cbe2e09\",\"evidence_file\":\"experiments/ebr06-hma-cadence-20261228/evidence-delta.json\",\"evidence_sha256\":\"0beb3374316f4c94181adbf22e7eb1b736808d27946962e7377bf7c505ce59d9\",\"result_commit\":\"567fba57faa36d3c61ac0c6d7235d68169a87261\"},\"parent_assets\":[\"URA-EBR03-FEDS2021-MECHANISMS-20261228-1\",\"URA-HMA-HORIZON-COST-20261228-1\"],\"result_path\":\"research/hma-20261228/ebr06-fed2021-cadence/result.json\",\"result_ref\":\"git:blob:517bcddb30884cd2def62686d157aca23ec37a34\",\"result_sha256\":\"e37a669766985de6e0a691e82da7ffa322c1c1422c985f04e3f4454a81433277\"},\"experiments/ebr09-sec-published-summary-20261228/asset-delta.jsonl\":{\"asset_content_hash\":\"a234c98a7bd8d5b9c1f61833e944c03d6ba11af078835556b3e084c0c5768b61\",\"asset_id\":\"URA-EBR09-SEC-PUBLISHED-COST-20261228-1\",\"experiment_id\":\"EBR09/HMA04\",\"manifest_entry\":{\"asset_file\":\"experiments/ebr09-sec-published-summary-20261228/asset-delta.jsonl\",\"asset_sha256\":\"5bc0f777a862c80554c7ac51f8485c82c4ed20166abd39368d6e5824ff942968\",\"evidence_file\":\"experiments/ebr09-sec-published-summary-20261228/evidence-delta.json\",\"evidence_sha256\":\"74fdf9c1f4a9911e496d6c495a115f21b3f60f6907968ae8d970807c9d37e4a3\",\"result_commit\":\"e9e854b4a92951aebec518023a77d58f7a84de18\"},\"parent_assets\":[\"URA-HMA-HORIZON-COST-20261228-1\",\"URA-EBR00-HISTORICAL-TRANSFER-20261228-1\"],\"result_path\":\"research/ebr-20261228/ebr09-sec-published-summary/actual.json\",\"result_ref\":\"git:blob:fcde09ae211d5ad6a97b0e50226576b23baf35ca\",\"result_sha256\":\"ea585ddca00f766983ff18fef3bfc0b2137764905a23432da4d34d19c28e2a01\"},\"experiments/ebr11-hma-selection-20261228/asset-delta.jsonl\":{\"asset_content_hash\":\"bd668fb126477768a358822a7d0d5e1babc1ea80fac75cdfdcef7926c335e7c6\",\"asset_id\":\"URA-EBR11-HMA07-SELECTION-20261228-1\",\"experiment_id\":\"EBR11/HMA07\",\"manifest_entry\":{\"asset_file\":\"experiments/ebr11-hma-selection-20261228/asset-delta.jsonl\",\"asset_sha256\":\"6dd4df809e7f0689024175e06acde5505238a38c8b499056a90b160c2e2af0e1\",\"evidence_file\":\"experiments/ebr11-hma-selection-20261228/evidence-delta.json\",\"evidence_sha256\":\"0082cc32e3df4034509cfb97d047b43b3dc0f1e7fa6714e0ef74e7d209ca7026\",\"result_commit\":\"394b4a4f2bd0716a5927b9b84cd9701a88db7f67\"},\"parent_assets\":[\"URA-HMA-HORIZON-COST-20261228-1\",\"URA-EBR03-FEDS2021-MECHANISMS-20261228-1\"],\"result_path\":\"research/hma-20261228/ebr11-fed2021-selection/result-public.json\",\"result_ref\":\"git:blob:4165a6e98783a2b07f2672cfed20f7c111a5850b\",\"result_sha256\":\"15484c0eb4777fa378cc701992938288b1f08141d76daf6a3db7b47303db92c1\"},\"experiments/ebr12-intl-ff-20261228/asset-delta.jsonl\":{\"asset_content_hash\":\"139ccdf68c1ffab8989eb3a5900c60a201d5713e3b3269ffa9fe1901b69eeda4\",\"asset_id\":\"URA-EBR12-INTERNATIONAL-FF-20261228-1\",\"experiment_id\":\"EBR12/HMA\",\"manifest_entry\":{\"asset_file\":\"experiments/ebr12-intl-ff-20261228/asset-delta.jsonl\",\"asset_sha256\":\"205d4b067d652de652142f2978e37a4ac41f7d59c482306bd5f6e3ad2520cb1e\",\"evidence_file\":\"experiments/ebr12-intl-ff-20261228/evidence-delta.json\",\"evidence_sha256\":\"dd059e6d2ff1a767d8dba2ac4fa4b45741bccd4080c19ab6d61365a46d6821ca\",\"result_commit\":\"4022fb85782e28178373f69f5e8543727fbfef59\"},\"parent_assets\":[\"URA-HMA-HORIZON-COST-20261228-1\",\"URA-EBR00-HISTORICAL-TRANSFER-20261228-1\"],\"result_path\":\"research/ebr-20261228/ebr12-international-ff/result.json\",\"result_ref\":\"git:blob:cfb8546102d1ad5c96970489ab65764df6b02e98\",\"result_sha256\":\"679c3ebfaaf02a3277da8bac6ff8b6fb3e195bceaa60e6a36c1707c26ea50893\"},\"experiments/hma-horizon-consumer-20261228/asset-delta.jsonl\":{\"asset_content_hash\":\"fb1e324e551a14412b1a29c14f61268d3547a861276316c44697f1940fb44864\",\"asset_id\":\"URA-HMA-HORIZON-WORKER-CONSUMPTION-20261228-1\",\"experiment_id\":\"HMA02\",\"manifest_entry\":{\"asset_file\":\"experiments/hma-horizon-consumer-20261228/asset-delta.jsonl\",\"asset_sha256\":\"8e7febca4bc75ce5f7a7c82d5caf43ff2eb06d457e4fdedad7019110cd347264\",\"evidence_file\":\"experiments/hma-horizon-consumer-20261228/evidence-delta.json\",\"evidence_sha256\":\"2175f6c4708abb9432a6f91040bbb0ab7fe738cf8f32aae3bfd9d85bcb12c774\",\"result_commit\":\"6da7629c29bf98e26d24493f26ce77233efb74f9\"},\"parent_assets\":[\"URA-HMA-HORIZON-COST-20261228-1\",\"URA-EBR00-HISTORICAL-TRANSFER-20261228-1\"],\"result_path\":\"research/hma-20261228/horizon-profile-consumer-scoped/actual.json\",\"result_ref\":\"git:blob:0180b64bb971b1d38a2578c5c77aa53979c0b057\",\"result_sha256\":\"97083bc5839cdbd5fc6dd90404a9fb286039fa1a5ff3426ed90fc6b8dee3d473\"},\"experiments/hma-horizon-taskstore-profile-20261228/asset-delta.jsonl\":{\"asset_content_hash\":\"71b3b3e351206e92d1f9269a4aef33d392384a9fcf9c211d88b0e7984fa2dbf1\",\"asset_id\":\"URA-HMA-HORIZON-PROFILE-TASKSTORE-20261228-1\",\"experiment_id\":\"HMA01/02\",\"manifest_entry\":{\"asset_file\":\"experiments/hma-horizon-taskstore-profile-20261228/asset-delta.jsonl\",\"asset_sha256\":\"d95d8d7e544ccc748636c65c4aa3eb8224b5178751bdd127251cdd77c32b772c\",\"evidence_file\":\"experiments/hma-horizon-taskstore-profile-20261228/evidence-delta.json\",\"evidence_sha256\":\"ce0e0f962a51976a31de9d649da8cd1dbdf22466fc8a1adaa03c7f238981116d\",\"result_commit\":\"8dc391a698ed83f6aba2eea0b7be435dc01a25d0\"},\"parent_assets\":[\"URA-HMA-HORIZON-COST-20261228-1\",\"URA-EBR03-FEDS2021-MECHANISMS-20261228-1\"],\"result_path\":\"research/hma-20261228/horizon-profile-taskstore-scoped/actual.json\",\"result_ref\":\"git:blob:850504e8e77fad0874d56d9ef7d0e330d03d54bc\",\"result_sha256\":\"c570de26162b8aaad2d4ade98eb69e057f34b1cce015cfb87d2ee31e565ef96d\"},\"experiments/hma-initial-horizon-cost-20261228/asset-delta.jsonl\":{\"asset_content_hash\":\"6a3f79082d79fa47263d2bc1ec8c6a57af1f1afc560e1ce67213e9384b615ae4\",\"asset_id\":\"URA-HMA-HORIZON-COST-20261228-1\",\"experiment_id\":\"HMA\",\"manifest_entry\":{\"asset_file\":\"experiments/hma-initial-horizon-cost-20261228/asset-delta.jsonl\",\"asset_sha256\":\"42e5af44f0031fbbf522b6025f95af74e036a7944b082d42b020f2a6f8358357\",\"evidence_file\":\"experiments/hma-initial-horizon-cost-20261228/evidence-delta.json\",\"evidence_sha256\":\"25021385b25bf4374dc731c0f521545bea31f471090ba07e79b0bc43c9d13629\",\"result_commit\":\"1b7400867c2d3150840ced3040bc4ef2e655c7ef\"},\"parent_assets\":[\"URA-EBR03-FF-VINTAGE-20261228-1\",\"URA-X06-SD-RCA-E2-20261228-1\"],\"result_path\":\"research/hma-20261228/HMA01-04-06-08-INITIAL-EVIDENCE.md\",\"result_ref\":\"git:blob:22c5bf8091e368126d14d9331f6a73393b918e7b\",\"result_sha256\":\"431899ff8bccafb47f12551395bc145f8bc647ed164db1cd034e5268ba3962e3\"}}")
REVIEWED_TOPIC_CATALOG_SHA256='381d8760d23a56ba22bb14febeeebb0d34878cbf0ac824f1355f3fc3a29417b9'
class UraReferenceError(ValueError):pass


def enc(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,why):
    if not ok:raise UraReferenceError(why)
def _pairs(pairs):
    result={}
    for key,value in pairs:
        need(key not in result,'REFERENCE_DUPLICATE_KEY');result[key]=value
    return result

def _decode(raw):
    def nonfinite(_):raise UraReferenceError('REFERENCE_NONFINITE_JSON')
    return json.loads(raw,object_pairs_hook=_pairs,parse_constant=nonfinite)

def read(root,name,h,limit=MAX_REFERENCE_BYTES):
    need(type(h) is str and re.fullmatch('[a-f0-9]{64}',h) is not None,'REFERENCE_HASH_FORMAT')
    f=(root/name).resolve();need(root in f.parents and f.is_file(),'REFERENCE_PATH')
    with f.open('rb') as stream:b=stream.read(limit+1)
    need(len(b)<=limit,'REFERENCE_TOO_LARGE')
    need(sha(b)==h,'REFERENCE_HASH_MISMATCH');return b

def asset_map(records):
    out={}
    for x in records:
        k=x['asset_id'];h=x['content_hash'];need(k not in out,'DUPLICATE_ASSET')
        need(sha(enc({k:v for k,v in x.items() if k!='content_hash'}))==h,'ASSET_HASH_MISMATCH')
        need(x['real_execution_authorized'] is False and x['reuse_scope']==['research'] and x['asset_type']!='executable_strategy','ASSET_SCOPE')
        out[k]=x
    return out

def _load(root,pin):
    root=Path(root).resolve()
    need(type(pin) is str and re.fullmatch('[a-f0-9]{64}',pin) is not None,'MANIFEST_PIN_REQUIRED')
    try:
        raw=read(root,MANIFEST_NAME,pin,MAX_MANIFEST_BYTES)
    except (OSError,UraReferenceError) as ex:raise UraReferenceError('MANIFEST_HASH_OR_PATH_MISMATCH') from ex
    manifest=_decode(raw)
    need(manifest['schema']=='DF_FR_URA_LIVE_REFERENCE_V1' and manifest['scope']=='RESEARCH_ONLY_NO_ESA','MANIFEST_SCOPE')
    need(manifest['delivery_commit']==BASE_DELIVERY_COMMIT and manifest['base_files']==BASE_FILES,'BASE_ANCHOR_MISMATCH')
    need(type(manifest['additive_deltas']) is list and len(manifest['additive_deltas'])<=MAX_DELTAS,'DELTA_LIMIT')
    files={n:read(root,n,h) for n,h in BASE_FILES.items()}
    assets=asset_map([_decode(x) for x in files['URA-ASSETS.jsonl'].splitlines() if x.strip()]);matrix=_decode(files['URA-EVIDENCE-MATRIX.json']);pool={x['id']:x for x in _decode(files['URA-EXPERIMENT-POOL.json'])};index=_decode(files['URA-INDEX.json']);rows={x['asset']:x for x in matrix['rows']}
    need(set(assets)==set(rows),'MATRIX_ASSET_MISMATCH');need(len(assets)==118 and len(pool)==10,'BASE_COUNT_MISMATCH')
    need(sha(enc(REVIEWED_TOPICS))==REVIEWED_TOPIC_CATALOG_SHA256,'TOPIC_CATALOG_PIN')
    topic_ids={v['asset_id']:k for k,v in REVIEWED_TOPICS.items()}
    need(len(topic_ids)==len(REVIEWED_TOPICS),'TOPIC_CATALOG_DUPLICATE')
    deltas={};updates={};seen=set()
    for d in manifest['additive_deltas']:
        need(type(d) is dict and set(d)=={'asset_file','asset_sha256','evidence_file','evidence_sha256','result_commit'},'DELTA_MANIFEST_FIELDS')
        path=d['asset_file']
        need(type(path) is str and re.fullmatch(r'experiments/[a-zA-Z0-9_.-]{1,128}/asset-delta\.jsonl',path) is not None,'DELTA_PATH')
        path_parent=Path(path).parent.as_posix()
        need(Path(path_parent).name not in ('.','..'),'DELTA_PATH')
        need(path_parent not in seen and d['evidence_file']==path_parent+'/evidence-delta.json' and type(d['result_commit']) is str and re.fullmatch('[a-f0-9]{40}',d['result_commit']) is not None,'DELTA_PATH_OR_ID')
        seen.add(path_parent)
        asset_docs=asset_map([_decode(x) for x in read(root,d['asset_file'],d['asset_sha256']).splitlines() if x.strip()]);e=_decode(read(root,d['evidence_file'],d['evidence_sha256']))
        need(e['schema']=='DF_FR_URA_EVIDENCE_DELTA_V1' and e['parent_ura_commit']==BASE_DELIVERY_COMMIT and set(asset_docs)=={e['new_asset_id']},'DELTA_BINDING')
        need(e['new_asset_content_hash']==asset_docs[e['new_asset_id']]['content_hash'] and e['real_execution_authorized'] is False and e['esa_granted'] is False,'DELTA_SCOPE')
        # An evidence delta has one primary experiment group. Its source
        # references may span existing base groups; that is not group admission.
        parents=e['base_assets']
        need(type(parents) is list and bool(parents) and all(type(x) is str for x in parents),'DELTA_MISSING_PARENT')
        parent_set=set(parents)
        primary_group=e['experiment_id'] in pool
        topic=REVIEWED_TOPICS.get(path)
        if e['new_asset_id'] in topic_ids:need(topic_ids[e['new_asset_id']]==path,'TOPIC_ASSET_PATH_MISMATCH')
        if topic is not None:
            need(not primary_group,'TOPIC_NOT_EXPERIMENT_POOL')
            need(d==topic['manifest_entry'] and e['experiment_id']==topic['experiment_id'] and e['new_asset_id']==topic['asset_id'] and e['new_asset_content_hash']==topic['asset_content_hash'] and e['result_commit']==d['result_commit'] and e['new_source_result_ref']==topic['result_ref'] and e['raw_result_sha256']==topic['result_sha256'] and parents==topic['parent_assets'],'TOPIC_CATALOG_MISMATCH')
            need(all(e[k] is True for k in ('prior_assets_preserved','prior_experiment_pool_preserved','no_OOS_read','no_new_fees')),'TOPIC_SCOPE')
            linked=[r for r in asset_docs[e['new_asset_id']]['evidence_refs'] if r['ref']==topic['result_ref'] and r['sha256']==topic['result_sha256']]
            need(len(linked)==1,'TOPIC_RESULT_LINK')
            need(len(parent_set)==len(parents) and parent_set<=set(assets)|set(deltas),'TOPIC_PARENT_NOT_PREVIOUS')
        elif primary_group:
            primary=set(pool[e['experiment_id']]['assets'])
            need(len(parent_set)==len(parents) and parent_set<=set(assets) and primary<=set(assets) and bool(parent_set & primary),'DELTA_MISSING_PARENT')
        else:
            need(False,'TOPIC_UNREVIEWED')
        for k,v in asset_docs.items():need(k not in assets and k not in deltas,'DELTA_ASSET_CONFLICT');deltas[k]=v
        if primary_group:updates.setdefault(e['experiment_id'],[]).append(e)
    need(len(deltas)==len(manifest['additive_deltas']),'DELTA_COUNT_MISMATCH')
    # Re-read all referenced files and the manifest before returning, so
    # this query cannot silently mix two mutable directory revisions.
    for name,h in manifest['base_files'].items():read(root,name,h)
    for d in manifest['additive_deltas']:
        read(root,d['asset_file'],d['asset_sha256']);read(root,d['evidence_file'],d['evidence_sha256'])
    need(read(root,MANIFEST_NAME,pin,MAX_MANIFEST_BYTES)==raw,'MANIFEST_CHANGED_DURING_READ')
    return manifest,assets,rows,pool,index,matrix,deltas,updates

def load(root,pin):
    try:return _load(root,pin)
    except UraReferenceError:raise
    except (OSError,ValueError,KeyError,TypeError,AttributeError,RecursionError) as ex:
        raise UraReferenceError('REFERENCE_FORMAT_OR_PATH_MISMATCH') from ex

def _summary(m,a,p,d,pin):
    return {'scope':'RESEARCH_ONLY_NO_ESA','delivery_commit':m['delivery_commit'],
            'manifest_sha256':pin,'base_asset_count':len(a),'additive_asset_count':len(d),
            'experiment_count':len(p),'esa_granted':False,'real_execution_authorized':False,
            'real_orders':0,'registry_admission':False,'task_admission':False}

def summary(root,pin):
    m,a,r,p,i,e,d,u=load(root,pin)
    return _summary(m,a,p,d,pin)

def lookup(root,selector,pin):
    m,a,r,p,i,e,d,u=load(root,pin);out=_summary(m,a,p,d,pin)
    if selector in p:
        experiment=p[selector];ids=experiment['assets'];need(set(ids)<=set(a),'EXPERIMENT_ASSET_MISMATCH');records=[r[k] for k in ids]
        components=sorted({z for rec in records for z in rec['components']});evidence=sorted({z for rec in records for z in rec['engineering_context']})
        return {**out,'experiment':experiment,'assets':[a[k] for k in ids],'matrix_rows':records,'component_sources':{k:i['sources'][k] for k in components},'engineering_evidence':{k:e['evidence'][k] for k in evidence},'additive_updates':u.get(selector,[]),'additive_assets':[d[x['new_asset_id']] for x in u.get(selector,[])]}
    if selector in a:return {**out,'asset':a[selector],'matrix_row':r[selector],'linked_experiments':[x for x,v in p.items() if selector in v['assets']]}
    if selector in d:
        found={**out,'asset':d[selector],'additive_parent_experiments':[k for k,v in u.items() if any(x['new_asset_id']==selector for x in v)]}
        for topic in REVIEWED_TOPICS.values():
            if topic['asset_id']==selector:
                found['research_topic_reference']={'topic_id':topic['experiment_id'],'parent_asset_ids':topic['parent_assets'],'result_commit':topic['manifest_entry']['result_commit'],'result_ref':topic['result_ref'],'result_sha256':topic['result_sha256'],'catalog_sha256':REVIEWED_TOPIC_CATALOG_SHA256,'scope':'REFERENCE_ONLY_NOT_EXPERIMENT_POOL','task_admission':False,'real_execution_authorized':False,'esa_granted':False}
                break
        return found
    raise UraReferenceError('REFERENCE_NOT_FOUND')
