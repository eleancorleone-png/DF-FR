import xlrd, pathlib, hashlib, re, datetime as dt, json, collections
p=pathlib.Path('dmo-d1a-20130102-original.xls')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='b8c5e51912124758a82e98ad42e3fc9f0a5bea84cd6fdfed490d2e59ab3fad8a'
b=xlrd.open_workbook(str(p),on_demand=True,ignore_workbook_corruption=False);s=b.sheet_by_index(0)
assert s.cell_value(0,2).strip()=='GILTS IN ISSUE ON 02 JANUARY 2013'
def ident(c):
 if c.ctype!=xlrd.XL_CELL_TEXT:return None
 x=c.value.strip().upper()
 if not re.fullmatch(r'GB[A-Z0-9]{9}[0-9]',x):return None
 d=''.join(str(ord(k)-55) if k.isalpha() else k for k in x)
 if sum((int(k) if i%2==0 else (int(k)*2)//10+(int(k)*2)%10) for i,k in enumerate(d[::-1]))%10:return None
 return x
def cell_present(c):return c.ctype not in (xlrd.XL_CELL_EMPTY,xlrd.XL_CELL_BLANK) and not (c.ctype==xlrd.XL_CELL_TEXT and not c.value.strip())
def date(c,book):
 if c.ctype==xlrd.XL_CELL_DATE:return xlrd.xldate_as_datetime(c.value,book.datemode).date()
 if c.ctype==xlrd.XL_CELL_TEXT:
  for f in ('%d/%m/%Y','%d-%b-%Y','%d %b %Y','%Y-%m-%d'):
   try:return dt.datetime.strptime(c.value.strip(),f).date()
   except ValueError:pass
 return None
headings=[(8,'CONVENTIONAL'),(53,'INDEX_LINKED_3M'),(70,'INDEX_LINKED_8M'),(79,'UNDATED_NON_RUMP'),(83,'RUMP')]
expected=['Conventional Gilts','Index-linked Gilts (3-month Indexation Lag)','Index-linked Gilts (8-month Indexation Lag)','Undated Gilts (non "rump")','"Rump" Gilts']
assert all(' '.join(s.cell_value(i,0).split())==e and s.cell_value(i,1).strip()=='ISIN Code' for (i,_),e in zip(headings,expected))
result={}; sets={}; all_ids=set(); dup=0; invalid_present_id=0; extra_non_id_present=0
for ix,(i,k) in enumerate(headings):
 c=collections.Counter(); ids=set(); end=headings[ix+1][0] if ix+1<len(headings) else s.nrows
 for row in range(i+1,end):
  x=ident(s.cell(row,1)); 
  if not x:
   if cell_present(s.cell(row,1)):c['nonISIN_text_or_other_rows']+=1
   elif cell_present(s.cell(row,0)):c['nonrecord_first_column_rows']+=1
   else:c['blank_or_summary_rows']+=1
   continue
  c['valid_identity_rows']+=1
  if x in all_ids or x in ids:dup+=1
  ids.add(x);all_ids.add(x)
  for label,col in [('redemption_date',2),('first_issue_date',3),('dividend_dates',4),('current_next_ex_dividend_date',5)]:
   if cell_present(s.cell(row,col)):c[label+'_present']+=1
   if label!='dividend_dates' and date(s.cell(row,col),b) is not None:c[label+'_parsed_full_date']+=1
  issue=date(s.cell(row,3),b);mat=date(s.cell(row,2),b)
  if issue is not None and issue>dt.date(2013,1,2):c['issue_after_report_date']+=1
  if mat is not None and mat<dt.date(2013,1,2):c['redemption_before_report_date']+=1
 sets[k]=ids;result[k]=dict(c)|{'unique_isin':len(ids)}
# Actual D1A and prior same day price source match identities only; no price or issuer name used.
prev=pathlib.Path('RETAINED_DMO_2013_PRIVATE.xls')
assert hashlib.sha256(prev.read_bytes()).hexdigest()=='39d74ea51de60e1279fe47c30470b2e39dd9152d5e2cc1d4e7aa192e72f0eb58'
bp=xlrd.open_workbook(str(prev),on_demand=True);sp=bp.sheet_by_index(0);px=set();nrows=0
for i in range(5,sp.nrows-3):
 if date(sp.cell(i,3),bp)==dt.date(2013,1,2):
  x=ident(sp.cell(i,1))
  if x:px.add(x);nrows+=1
assert len(px)==nrows
print(json.dumps({'actual_report_date':'2013-01-02','sheet_count':b.nsheets,'report_shape':[s.nrows,s.ncols],'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source_bytes':p.stat().st_size,'categories':result,'total_unique_d1a_isin':len(all_ids),'duplicate_across_categories_or_rows':dup,'reference_same_day_identity_rows':nrows,'reference_all_D1A_matches':len(px&all_ids),'reference_matches_by_explicit_category':{k:len(px&v) for k,v in sets.items()},'reference_unmatched':len(px-all_ids),'d1a_unmatched_reference':len(all_ids-px),'separate_coupon_numeric_column':False,'contract_return_status':'HOLD_COUPON_ISSUER_TERMS_EX_DIV_HISTORICAL_ENTITLEMENT','raw_rows_output':0,'real_orders':0},sort_keys=True,indent=2))
bp.release_resources();b.release_resources()
