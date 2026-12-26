import json,pathlib,sys
p=pathlib.Path(__file__).parent;d=pathlib.Path(sys.argv[1]);a=json.loads((p/'baseline.json').read_bytes());b=json.loads((p/'stream.json').read_bytes())
dynamic={'replay_wall_ns','peak_rss_kib'}
assert {k:v for k,v in a.items() if k not in dynamic}=={k:v for k,v in b.items() if k not in dynamic}
actual=[(d/n).read_bytes() for n in ('q3/x05c-baseline-states.json','q3/x05c-stream-states.json','private-native-digests.json')]
assert actual[0]==actual[1]==actual[2]
assert len(json.loads(actual[0]))==2
assert b['groups']==4589 and b['source_rows']==935663 and b['crossed_checkpoints']==0
assert not b['raw_exported'] and not b['real_orders']
prep=json.loads((p/'prepare-result.json').read_bytes());assert prep['canonical_array_sha_exact'] and prep['complete_groups']==4855 and prep['rows']==1000377
prep.pop('ndjson_sha256');(p/'prepare-public.json').write_text(json.dumps(prep,sort_keys=True)+'\n')
print(json.dumps({'status':'PASS_SCOPED','private_two_boundary_state_matches_baseline_and_historical':True,'semantic_receipt_equal_excluding_telemetry':True,'actual_groups':4589,'actual_rows':935663,'peak_rss_reduction_fraction':1-b['peak_rss_kib']/a['peak_rss_kib'],'wall_time_ratio_stream_over_baseline':b['replay_wall_ns']/a['replay_wall_ns'],'raw_state_exported':False},sort_keys=True))
