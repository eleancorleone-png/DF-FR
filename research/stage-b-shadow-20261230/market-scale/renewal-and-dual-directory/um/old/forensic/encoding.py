import pathlib,json,re,collections,unicodedata,os
P=pathlib.Path('/home/northstarlab/df-fr-market-scale-um-directory-r1-20261230-private');D=pathlib.Path('/home/northstarlab/df-fr-market-scale-um-directory-r1-forensic-20261230-synthetic')
obj=json.loads((P/'UM-raw.private.json').read_bytes())
bad=[r['symbol'] for r in obj['symbols'] if type(r.get('symbol'))is str and not re.fullmatch(r'[A-Z0-9_-]{1,96}',r['symbol'],re.ASCII)]
out={'status':'LOCAL_ENCODING_FORENSIC_ONLY','invalid_under_old_ascii_whitelist_count':len(bad),'non_ascii_count':sum(not s.isascii() for s in bad),'ascii_invalid_count':sum(s.isascii() for s in bad),'non_string_symbol_count':sum(type(r.get('symbol'))is not str for r in obj['symbols']),'all_non_ascii_are_letter_category':all(all(ch.isascii() or unicodedata.category(ch).startswith('L') for ch in s) for s in bad),'all_utf8_roundtrip':all(s.encode('utf-8').decode('utf-8')==s for s in bad),'over_length_count':sum(len(s)>96 for s in bad),'all_symbols_distinct_count':len(set(r['symbol'] for r in obj['symbols'])),'raw_identities_output':0,'network_requests':0}
print(json.dumps(out,sort_keys=True))
with (D/'encoding-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())

