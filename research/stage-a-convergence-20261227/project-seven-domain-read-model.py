"""Deterministic Owner console read model from pinned public aggregate receipts; never raw market records."""
import json, pathlib, datetime, hashlib
P=pathlib.Path(__file__).resolve().parent
src={x['key']:x for x in json.loads((P/'fixed-source-receipts.json').read_text())}
d={k:v['data'] for k,v in src.items()}
assert d['backend']['actual']['cases']==d['metrics']['actual_projection']['actual_cases']
assert d['perf']['all_exact_prior_results'] and d['fast']['all_six_exact']
assert d['gap']['stage_A']=='HOLD' and d['gap']['qualified_strategies']==0 and d['gap']['real_orders']==0
now=datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00','Z')
def row(key,label,val,source,unit='',status='OBSERVED_SCOPED'):
 assert source in src and isinstance(val,(str,int,float)) and not isinstance(val,bool)
 return dict(key=key,label=label,value=val,unit=unit,status=status,source=source)
def gen(version):
 a=d['annual'];b=d['backend']['actual'];m=d['metrics']['actual_projection'];n=d['controls']['aggregate'];o=d['oos'];h=d['historical']['actual_conditional_rule_audit'];g=d['gap'];p=d['perf'];f=d['fast'];br=d['bridge']['actual_control']
 domains={
 'overview':[row('stage','正式 Stage A',g['stage_A'],'gap',status='HOLD'),row('qualified','合格策略',g['qualified_strategies'],'gap','项'),row('real-orders','真实订单',g['real_orders'],'gap','项'),row('complete-jobs','已完成独立科研任务',sum(x['status']=='COMPLETE' for x in b['jobs']),'backend','项'),row('cases','已提交有效研究结果',b['cases'],'backend','项'),row('control-cases','预期控制测试',n['committed_controls'],'controls','项'),row('failed','故意失败控制任务',sum(v['status']=='FAILED' for v in d['controls']['job_states'].values()),'controls',status='OBSERVED_SCOPED'),row('current','当前活动科研任务','请见实控区实际状态','bridge',status='READ_LIVE_SEPARATELY')],
 'arena':[row('arena-cases','策略竞技案例',m['actual_cases'],'metrics','项'),row('curve-samples','实有净值图采样',m['derived_normalized_daily_samples'],'metrics','点'),row('curve-checks','独立曲线/回撤核验',m['exact_curve_terminal_and_return_drawdown_checks'],'metrics','项'),row('oos','独立新样本结果',o['status'],'oos',status='NOT_RUN'),row('arena-qualified','合格策略',g['qualified_strategies'],'gap','项')],
 'market':[row('ledger','实际虚拟账本事件',b['events'],'backend','条'),row('proxy-orders','虚拟订单代理',sum(x['proxy_order_count'] for x in b['jobs']),'backend','条'),row('unknown-fills','实际成交未知案例',sum(x['unknown_fill_cases'] for x in b['jobs']),'backend','项',status='UNKNOWN'),row('zero-order','实际非市场化虚拟 IOC',n['actual_native_virtual_orders'],'controls','项'),row('zero-fill','该控制实际虚拟成交',n['native_virtual_fills'],'controls','项'),row('margin-envelope','保守虚拟保证金不约束案例',h['nonbinding_100pct_conservative_cases'],'historical','项'),row('rules','真实历史规则',d['historical']['status'],'historical',status='HOLD')],
 'research':[row('research-complete','已完成科研案例',b['cases'],'backend','项'),row('independent-checks','独立账本复算',b['independent_checks'],'backend','项'),row('engine-checks','引擎核验',b['engine_checks'],'backend','项'),row('oos-open','冻结样本外起点',o['target_start_utc'],'oos',status='FROZEN'),row('oos-end','冻结样本外结束',o['target_end_utc'],'oos',status='FROZEN'),row('score-not-before','允许首次独立评分时间',o['not_before_scoring_utc'],'oos',status='FROZEN'),row('plan-policy-count','冻结原策略/基线数量',len(o['unchanged_policies']),'oos','项')],
 'resources':[row('price-rows','合法实际历史价格记录',a['actual_chart_rows_total'],'annual','条'),row('funding-rows','实际历史资金事件',a['actual_funding_rows_total'],'annual','条'),row('funding-gap','每资产资金事件缺口',max(x['funding_missing_hours'] for x in a['asset_results']),'annual','小时'),row('coverage','真实历史覆盖',a['period_days'],'annual','日'),row('actual-fees','实际计算费用','UNKNOWN','backend',status='UNKNOWN')],
 'attention':[row('formal','正式 Stage A',g['stage_A'],'gap',status='HOLD'),row('market-hold','历史真实规则',d['historical']['status'],'historical',status='HOLD'),row('unknown-fee-cases','历史费率等级未知',h['fee_scope_counts']['UNKNOWN_HISTORICAL_TIER'],'historical','项',status='UNKNOWN'),row('oos-wait','锁定新样本结果',o['status'],'oos',status='NOT_RUN'),row('no-champion','合格策略数量',g['qualified_strategies'],'gap','项'),row('failed-control','故意失败任务结果提交数',n['failed_job_committed'],'controls','项')],
 'controls':[row('bridge-pause','真实后端已确认暂停位置',br['paused_case_cursor'],'bridge','/32'),row('bridge-acks','实际后台控制确认',br['actual_ack_count'],'bridge','项'),row('bridge-pending','归档时尚未确认请求',br['pending_remaining'],'bridge','项'),row('bridge-result','真实后端完成结果',br['backend_output_records'],'bridge','项'),row('live-controls','当前运行时状态','以同页实际后端读取为准','bridge',status='READ_LIVE_SEPARATELY')]
 }
 if version==2:
  domains['overview'] += [row('precision-total','已执行完整精验任务',p['actual_total_tasks'],'perf','次'),row('screen-paths','快筛每轮不同路径',f['distinct_signal_paths_per_pass'],'fast','条')]
  domains['research'] += [row('precision-checks','精验独立核验',p['independent_checks'],'perf','项'),row('screen-calcs','六轮候选事件计算',f['actual_candidate_event_evaluations'],'fast','次')]
  domains['resources'] += [row('native-cold','四进程冷启动中位',round(p['cold_median'],3),'perf','秒'),row('native-warm','四进程暖启动中位',round(p['warm_median'],3),'perf','秒'),row('native-rss','精验实测峰值RSS',p['peak_sampled_total_rss_kib'],'perf','KiB'),row('fast-cold','快筛冷启动中位',round(f['cold_median_seconds'],3),'fast','秒'),row('fast-warm','快筛暖启动中位',round(f['warm_median_seconds'],3),'fast','秒'),row('fast-rss','快筛实测峰值RSS',f['worst_peak_rss_kib'],'fast','KiB')]
  domains['attention'] += [row('precision-status','原精验数值性能',p['disposition']['native_full_precision_performance_gap'],'perf'),row('screen-status','原快筛冷暖性能',f['status'],'fast'),row('warm-slow','精验暖缓存较冷慢','三对全部发生' if p['all_warm_slower'] else '未全部发生','perf')]
 used=sorted(set(r['source'] for rows in domains.values() for r in rows))
 sources={k:{'commit':src[k]['ref'],'path':src[k]['path'],'blob':src[k]['blob']} for k in used}
 return {'version':version,'read_at':now,'scope':'ACTUAL_PINNED_RESEARCH_READ_MODEL','domains':domains,'sources':sources}
for version in (1,2):
 v=gen(version);out=P/f'overview-revision-{version}.json';out.write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')));print(version,sum(map(len,v['domains'].values())),len(v['sources']),hashlib.sha256(out.read_bytes()).hexdigest(),out.stat().st_size)
