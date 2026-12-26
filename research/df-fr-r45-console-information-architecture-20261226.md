# R45 console information architecture
R24 full read North-Star fixed 73d68307a70ccd11da3d6cc7d59e6e34923e78a8 blob 2da754cf4f86199a6e15c1df04db0054eaada4c1. Retrieved R25 b240a6f1f7c11774993af4e758eff46c68e8177c, R34 dc80aa0103965abaa3f7e730f4abab444eaac1d7, R43 c2d1da0465eae50c8194d65c8d39852e34199a0a, R44 c18a235c5965103dc4b0da1d740e76e61fb48854, Dot review 8d130d163b62132adfa1fb3c070f218383baa471; inspected filtered console-related lines, not full reread. R43/44 context inherited.
Actual web: https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/manage-dashboard-links/ and https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/best-practices/ . Context-preserving links and overview/detail support design, not human outcome. Baldonado coordinated views, Wickens, information foraging and situation awareness primary literature not independently retrieved this round; Dot references inherited. No native installation/license audit.
Executed Python:
```python
import random,statistics
for n in (24,240):
 a=[[],[],[]]; wrong=[0,0,0]; local=[[],[],[]]
 for seed in range(100):
  r=random.Random(seed); rows=[(m,i) for m in range(3) for i in range(n)];r.shuffle(rows)
  for i in range(n):
   m=r.randrange(3); target=(m,i); pos=rows.index(target)+1; subset=[x for x in rows if x[0]==m]; p=subset.index(target)+1
   for j,v in enumerate((pos,1+p,2)):local[j].append(v)
   for j,v in enumerate((pos+rows.index(((m+1)%3,i))+1,2+p+[x for x in rows if x[0]==(m+1)%3].index(((m+1)%3,i))+1,3)):a[j].append(v)
   for j,v in enumerate((next(x for x in rows if x[1]==i)[0]!=m,False,False)):wrong[j]+=v
 print(n,[statistics.mean(x) for x in local],[statistics.mean(x) for x in a],wrong)
```
Actual output:
24 [36.295,13.403333333333334,2] [72.1525,26.69625,3] [1599,0,0]
240 [361.42404166666665,121.82958333333333,2] [721.449125,243.16395833333334,3] [15959,0,0]
A flat scan, B mode-filtered scan plus navigation, C ideal direct indexed link with assumed constant steps. 26400 target tasks each with local and cross-mode proxy, not human clicks or measured latency. Wrong-mode test deliberately uses ambiguous ID for A and composite identity for B/C; demonstrates identity design not UI superiority. B/C zero by construction. C counts assumed, not implemented index. No separate anomaly or status task, no real browser or user study. A with indexed search may match C; C broken links may worsen results. No actual cognitive load claim.
Design retain seven M11 domains, one private overview with distinct simulation/research/shadow views, explicit mode/run/source/version/time/metric units, freshness and UNKNOWN, no aggregation of incompatible ledgers, evidence links preserve context. UI projection not authoritative. Reuse existing projection; Grafana optional operations only, MLflow optional research adapter. 
NOT_RUN E02 equal search/index capabilities across three prototypes, randomized anomaly/status/evidence tasks with stale/missing/broken links and duplicate IDs, measure actual steps, latency, accuracy, bytes, CPU and backend overhead. E03 counterbalanced human within-subject desktop/mobile, same data and matched tasks, pilot then power calculation, task success and wrong-mode errors primary, time/clicks and NASA-TLX secondary, report paired uncertainty and learning effects, no N=1 generalization. E04 actual M11 two old + one new experiment, seven domains, reconcile source fields, authorized synthetic pause/resume/stop with backend receipt, stale/unknown states and recovery, independent reviewer. No real orders, PRD or production changes, paid resources. R46 component selection and integration consolidation.
