"""Local static Owner report. No data sharing, network, scripts, raw export or model output."""
from pathlib import Path
import os,sys,stat,json,math,html
HERE=Path(__file__).resolve().parent
INPUT=Path.home()/'df-fr-closed-window-econ-adapter-20270101-r2/actual-economic.private.json'
ARMS=('adaptive','fixed','static','random','cash')
LABELS={'adaptive':'动态选择','fixed':'固定候选','static':'静态风险腿','random':'随机候选','cash':'现金'}
COST={'GROSS_EDGE_ERASED_BY_MODELED_COST':'相对毛优势被模型费用抹去','RELATIVE_COST_DRAG':'相对费用拖累','RELATIVE_COST_BENEFIT':'相对费用受益','TIE':'相对费用持平'}
UNKNOWN='UNKNOWN（证据不足）'
def need(v):
 if not v:raise ValueError("HOLD")
def esc(x):return html.escape(str(x),quote=True)
def finite(v):return type(v) in (float,int) and math.isfinite(v)
def pct(v):return f'{v:.4%}' if finite(v) else UNKNOWN
def num(v):return f'{v:.8f}' if finite(v) else UNKNOWN
def count(v):return str(v) if type(v)is int and v>=0 else UNKNOWN
def obj(v):return v if type(v)is dict else {}
def uniq(pairs):
 out={}
 for k,v in pairs:need(k not in out);out[k]=v
 return out
def scope_gate(doc,evidence):
 need(type(doc)is dict and set(doc)=={'scope','terminal_local_check','prospective_inference','report'})
 need(doc['scope']=='DESCRIPTIVE_REFERENCE_ONLY_NO_FINANCIAL_QUALIFICATION' and doc['terminal_local_check']=='NORMAL_SERVICE_AND_CHILD' and doc['prospective_inference']=='UNKNOWN')
 r=doc['report'];need(type(r)is dict and r.get('status')=='DESCRIPTIVE_COMMON_PREFIX' and r.get('evidence')==evidence and r.get('terminal')=='UNKNOWN')
 for k,n in {'witnessed_decisions':191,'mature_intervals':189,'paired_intervals':189,'pending_unscored':2,'unwitnessed_tail':0,'unpaired_mature_tail':0}.items():
  need(type(r.get(k))is int and r[k]==n)
 need(obj(r.get('uncertainty')).get('prospective_replication')=='UNKNOWN')
 need(obj(r.get('diagnosis')).get('identifiable_root_cause')=='UNKNOWN')
 need(obj(obj(r.get('diagnosis')).get('matching')).get('market_context_causal_effect')=='UNKNOWN')
 return r
def table(head,rows):
 return '<table border="1"><thead><tr>'+''.join('<th>'+esc(x)+'</th>' for x in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table>'
def render(doc,*,evidence):
 r=scope_gate(doc,evidence);arms=obj(r.get('arms'));contrasts=obj(r.get('contrasts'));diag=obj(r.get('diagnosis'));lineage=obj(r.get('lineage'))
 # Whitelist the existing analyzer fields. No arbitrary strings, IDs, bytes or hashes included.
 fixed=obj(arms.get('fixed'));fixed_net=fixed.get('net_compounded') if type(fixed.get('intervals'))is int and fixed['intervals']==189 else None
 fixed_text=('固定候选参考臂在本窗口观察为正净值；不是可成交收益或正式资格。' if finite(fixed_net) and fixed_net>0 else
             '固定候选参考臂本窗口为非正净值；不代表其他候选均失败。' if finite(fixed_net) else UNKNOWN)
 rows=[]
 for a in ARMS:
  x=obj(arms.get(a))
  if type(x.get('intervals'))is not int or x['intervals']!=189:x={}
  rows.append((LABELS[a],count(x.get('intervals')),pct(x.get('net_compounded')),pct(x.get('max_period_end_drawdown')),num(x.get('turnover_l1_sum')),pct(x.get('mean_target_risk'))))
 cr=[]
 for a in ARMS[1:]:
  x=obj(contrasts.get(a));effect=x.get('cost_effect')
  cr.append((LABELS[a],num(x.get('gross_log_delta')),num(x.get('fee_log_delta')),num(x.get('net_log_delta')),COST.get(effect,UNKNOWN) if type(effect)is str else UNKNOWN))
 supply=obj(diag.get('supply'));selection=obj(diag.get('selection'));matching=obj(diag.get('matching'))
 diagnose_rows=[
 ('存在可观察风险计划的区间',count(supply.get('observed_risky_plan'))),
 ('无已知风险计划区间',count(supply.get('no_known_risky_plan'))),
 ('事后单步风险计划更优次数',count(selection.get('ex_post_risky_plan_net_better'))),
 ('事后单步现金更优次数',count(selection.get('ex_post_cash_net_better'))),
 ('有正排序风险计划被跳过次数',count(selection.get('ranked_risky_plan_skipped'))),
 ('风险计划排序信息未知次数',count(matching.get('risky_plan_rank_unknown'))),
 ('市场上下文状态非 VALID 次数',count(matching.get('context_not_valid')))]
 return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
 '<meta name="viewport" content="width=device-width, initial-scale=1">'
 '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; base-uri \'none\'; form-action \'none\'">'
 '<title>DF-FR 本机参考经济报告</title></head><body>'
 '<h1>DF-FR 本机私有参考经济报告</h1>'
 '<p>仅一个闭合参考窗口：191 次见证决策、189 个五臂共同成熟区间、2 个待成熟决策未计价。'
 '无真实成交、无可执行价格证明、无年化、无前瞻有效性证明。请勿上传、共享至外部 AI 或外部服务。</p>'
 '<h2>1. 有无正向净值候选？</h2><p>'+esc(fixed_text)+
 ' 全体个体候选是否有正净值：'+esc(UNKNOWN)+'。该报告不包含全体候选可比较净值路径。</p>'
 '<h2>2. 五臂参考经济表现</h2><p>同一共同成熟前缀；净复合收益含既有参考模型费用，回撤为区间末记录，L1 换手为双腿口径。</p>'+
 table(('参考臂','成熟区间','净复合收益','最大期末回撤','累计 L1 换手','平均风险腿'),rows)+
 '<h2>3. 子代是否优于父代？</h2><p>窗口末接受候选数 '+esc(count(lineage.get('accepted_candidates_at_window_end')))+
 '，其中父代派生 '+esc(count(lineage.get('parent_derived_at_window_end')))+
 '。派生数量不是改进；没有同区间同经济口径的父子配对收益，改进判定：'+esc(UNKNOWN)+'。</p>'
 '<h2>4. 亏损与诊断</h2><p>下表均为动态选择相对于各对照的对数收益差；毛差 + 费用差 = 净差。'
 '不是个体候选绝对亏损分解。</p>'+
 table(('对照','毛对数差','参考费用对数差','净对数差','模型费用诊断'),cr)+
 '<p>诊断仅观察同一共同成熟前缀，单步事后机会差不可累加解释为可交易收益；供给全集与匹配/选择因果归因均为 UNKNOWN。</p>'+
 table(('描述性诊断','区间次数'),diagnose_rows)+
 '<h2>5. 是否值得培育？</h2><p>'+esc(UNKNOWN)+'。本报告没有配对父子持续改进或候选级独立前瞻证据；不把参考臂表现直接标记为培育通过。</p>'
 '<h2>6. 正式资格</h2><p>NOT_EVALUATED。源窗口本机终端正常验证不等于前瞻计划绑定或金融有效性；前瞻推断 UNKNOWN。</p>'
 '</body></html>')
def private_input(path):
 need(not path.parent.is_symlink() and path.parent.stat().st_uid==os.getuid() and stat.S_IMODE(path.parent.stat().st_mode)==0o700)
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid() and 0<st.st_size<=1048576)
  with os.fdopen(os.dup(fd),'rb') as f:raw=f.read(1048577)
  need(len(raw)<=1048576)
  return json.loads(raw,object_pairs_hook=uniq)
 finally:os.close(fd)
def save(path,body):
 need(path.parent.is_dir() and not path.parent.is_symlink() and path.parent.stat().st_uid==os.getuid() and stat.S_IMODE(path.parent.stat().st_mode)==0o700)
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(body.encode('utf-8'));f.flush();os.fsync(f.fileno())
 dfd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try:os.fsync(dfd)
 finally:os.close(dfd)
def actual():
 need(os.getuid()==1000 and HERE==Path.home()/'df-fr-owner-local-economic-report-20270101-r2')
 doc=private_input(INPUT);body=render(doc,evidence='REFERENCE_ONLY')
 save(HERE/'owner-economic-report.private.html',body)
def main():
 fd=os.dup(1);null=os.open(os.devnull,os.O_WRONLY)
 os.dup2(null,1);os.dup2(null,2);os.close(null)
 result={'status':'HOLD_LOCAL_OWNER_RENDER','economic_values_output':0,'raw_values_output':0,'private_hashes_output':0,'new_requests':0,'real_orders':0,'qualification':'NOT_EVALUATED'};rc=1
 try:
  need(sys.argv[1:]==['--actual']);actual()
  result.update(status='PASS_OWNER_LOCAL_STATIC_REPORT_ONLY',items=6,paired_intervals=189,pending_unscored=2,prospective_inference='UNKNOWN');rc=0
 except BaseException:pass
 with os.fdopen(fd,'w') as f:f.write(json.dumps(result,sort_keys=True)+'\n')
 return rc
if __name__=='__main__':sys.exit(main())
