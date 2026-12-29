"""Targeted synthetic normalization controls, no real source bytes."""
from xml.etree.ElementTree import Element,SubElement,tostring
import normalize_epu as n
N=n.N
def fixture():
    ss=Element(N+'sst');st=[]
    def shared(s):
        if s not in st:
            st.append(s);SubElement(SubElement(ss,N+'si'),N+'t').text=s
        return str(st.index(s))
    sh=Element(N+'worksheet');data=SubElement(sh,N+'sheetData')
    def cel(row,col,i,v,t=None):
        at={'r':f'{col}{i}'}
        if t:at['t']=t
        c=SubElement(row,N+'c',at)
        if v is not None:SubElement(c,N+'v').text=v
        return c
    row=SubElement(data,N+'row',{'r':'1'})
    for k,v in zip('ABC',['Year','Month','Baseline_overall_index']):cel(row,k,1,shared(v),'s')
    dates=[];y,m=1985,1
    while y*100+m<=201209:
        dates.append(y*100+m);m+=1
        if m==13:y,m=y+1,1
    cs={}
    for i,d in enumerate(dates,2):
        row=SubElement(data,N+'row',{'r':str(i)})
        a=cel(row,'A',i,shared(str(d//100)),'s');b=cel(row,'B',i,str(d%100));c=cel(row,'C',i,'123.450000000' if d in n.INPUT else 'UNPARSED_OUTSIDE_REQUIRED')
        cs[d]=(a,b,c)
    row=SubElement(data,N+'row',{'r':'335'})
    cel(row,'A',335,shared('Source: Scott Baker, Nicholas Bloom and Steven J. Davis at www.PolicyUncertainty.com.  These data can be used freely with attribution to the authors and the website.'),'s')
    cel(row,'B',335,None);cel(row,'C',335,None)
    return sh,ss,cs
def run(sh,ss):return n.rows_from(tostring(sh),tostring(ss))
def reject(change):
    sh,ss,cs=fixture();change(cs[n.INPUT[0]])
    try:run(sh,ss)
    except ValueError:return
    raise AssertionError('negative control accepted')
def main():
    sh,ss,cs=fixture();cs[n.INPUT[-1]][2].find(N+'v').text='1.2345E+2'
    v=run(sh,ss);assert len(v)==300 and [x[0]for x in v]==n.INPUT and all(x[1]=='123.45'for x in v)
    reject(lambda c:c[2].remove(c[2].find(N+'v')))
    reject(lambda c:SubElement(c[2],N+'f'))
    reject(lambda c:setattr(c[1].find(N+'v'),'text','12'))
    reject(lambda c:setattr(c[2].find(N+'v'),'text','1.12345678901234567'))
    print('5 NEW targeted source-normalizer controls passed; zero actual data, returns or scoring')
if __name__=='__main__':main()
