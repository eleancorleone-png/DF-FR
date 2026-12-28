import pathlib,zipfile,csv,io,re,json
p=pathlib.Path('/home/northstarlab/df-fr-fusion-f05-long-reversal-20261228-private')
with zipfile.ZipFile(p/'source.zip') as z:
 s=z.read(z.namelist()[0]).decode('utf-8-sig')
marker=False;head=None;dates=[]
for line in s.splitlines():
 if not marker:
  if re.search(r'average\s+value\s+weighted\s+returns\s*[-–]+\s*monthly',line,re.I):marker=True
  continue
 r=[x.strip() for x in next(csv.reader([line]))]
 if head is None:
  if len(r)==7:head=r;continue
  continue
 if len(r)==7 and re.fullmatch(r'\d{6}',r[0]):dates.append(r[0])
 elif dates:break
out={'header':head,'monthly_date_count':len(dates),'first_month':dates[0] if dates else None,'last_month':dates[-1] if dates else None,'no_return_values_evaluated_or_reported':True}
(p/'schema-receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
