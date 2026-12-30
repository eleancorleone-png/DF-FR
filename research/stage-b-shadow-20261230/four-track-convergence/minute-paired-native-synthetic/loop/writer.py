"""Pinned journal seam: enrich bar passed to existing atomic consumer transaction.
No market or transport. Synthetic entry point only."""
import hashlib,types
from pathlib import Path
BASE=Path('/home/northstarlab/df-fr-market-scale-native-20261230-synthetic')
PIN='7a337880a140beceb53697be572e632d2b259d25d0b903e6f015689665756fc1'
def build(root):
 raw=(BASE/'journal_candidate.py').read_bytes()
 if hashlib.sha256(raw).hexdigest()!=PIN:raise ValueError('JOURNAL_PIN')
 text=raw.decode()
 before="ev={'session_id':f'GEN-{g}-SEG-{segment}','record_index':idx,'received_mono_ns':rx_mono,'open_ms':label,'event_ms':event,'open':k['o'],'close':k['c']}"
 after="ev={'session_id':f'GEN-{g}-SEG-{segment}','record_index':idx,'received_mono_ns':rx_mono,'open_ms':label,'event_ms':event,'open':k['o'],'high':k['h'],'low':k['l'],'close':k['c'],'base_qty':k['v'],'source':self.source,'prior_witness':None if segment_started else prev[0]}"
 if text.count(before)!=1:raise ValueError('JOURNAL_ANCHOR')
 m=types.ModuleType('pinned_enriched_native_journal')
 exec(compile(text.replace(before,after),'<exact-journal-enriched-event>','exec'),m.__dict__);m.R=root;return m
