# Code generated with the help of Claude (Anthropic; Sonnet and Opus models). Output reviewed by Karthik and Tejesh.
import openpyxl
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter as L
src='/mnt/user-data/uploads/81483e7e-Future_Energy_Scenarios_2025_Data_Workbook_V006.xlsx'
wb=openpyxl.load_workbook(src,read_only=True,data_only=True)
rows=list(wb['ES1'].iter_rows(values_only=True))
hdr=rows[8]; yc=[i for i,v in enumerate(hdr) if isinstance(v,int)]; yrs=[hdr[i] for i in yc]
T=['Offshore Wind','Onshore Wind','Solar PV']
P=['Holistic Transition','Electric Engagement','Hydrogen Evolution','Falling Behind','Ten Year Forecast']
data=[]
for n,r in enumerate(rows,1):
    if n<10 or not r[8] or r[10] not in T: continue
    if r[8] in('Generation (TWh)','Curtailment (TWh)') and not(r[8]=='Generation (TWh)' and r[6]=='Both'):
        data.append((P.index(r[7]) if r[7] in P else 9,T.index(r[10]),r[8],r[6],n,r))
data.sort(key=lambda d:(d[0],d[1],d[2]!='Generation (TWh)',d[3]))
o=openpyxl.Workbook(); a=o.active; a.title='Raw_Data'
bold=Font(bold=True); hf=PatternFill('solid',fgColor='D9E1F2'); blue=Font(color='0000FF')
a['A1']='Raw inputs: NESO Future Energy Scenarios (FES) 2025 Data Workbook (V006), sheet "ES1: Electricity supply data table"'; a['A1'].font=Font(bold=True,size=12)
a['A2']='Source: NESO, Future Energy Scenarios 2025, Data Workbook V006 (file: Future_Energy_Scenarios_2025_Data_Workbook_V006.xlsx). Values copied unchanged from ES1; "ES1 row" gives the source row. Units: TWh per calendar year, GB.'
a['A3']='Notes (NESO ES3/F.19): dispatch model captures energy-balancing curtailment only; excludes redispatch/network-constraint curtailment. Single weather year (2013). Curtailment rows are system-wide ("Both" connection). Blank = no data in source.'
h=['Pathway','Technology','Variable','Connection','ES1 row']+yrs
for j,x in enumerate(h,1):
    c=a.cell(5,j,x); c.font=bold; c.fill=hf
for i,d in enumerate(data,6):
    r=d[5]
    for j,v in enumerate([r[7],r[10],r[8],r[6],d[4]],1): a.cell(i,j,v)
    for k,ci in enumerate(yc):
        v=r[ci]
        c=a.cell(i,6+k,v); c.font=blue; c.number_format='0.000'
last=5+len(data)
a.freeze_panes='F6'
for j,w in enumerate([22,15,18,20,9],1): a.column_dimensions[L(j)].width=w
b=o.create_sheet('Calculated')
b['A1']='Curtailment rates by technology (derived from Raw_Data; formulas live)'; b['A1'].font=Font(bold=True,size=12)
b['A2']='Rate (% of generation) = curtailed TWh / delivered generation TWh (same convention as NESO F.19). Potential-based rate = curtailed / (generation + curtailed). Generation = sum of Distributed, Distributed-Micro, Transmission and Non-Networked connections.'
b['A3']='These rates are derived by the author, not published by NESO. Ten Year Forecast only runs to ~2035 (blank after).'
hh=['Pathway','Technology','Metric']+yrs
for j,x in enumerate(hh,1):
    c=b.cell(5,j,x); c.font=bold; c.fill=hf
R=f'Raw_Data!$%s$6:$%s$%d'
r=6
for p in P:
  for t in T:
    start=r
    for m in ['Generation (TWh)','Curtailment (TWh)','Curtailment rate (% of generation)','Curtailment rate (% of potential generation)']:
        b.cell(r,1,p);b.cell(r,2,t);b.cell(r,3,m)
        for k in range(len(yrs)):
            col=L(6+k); rc=L(4+k)
            rng=f'Raw_Data!{col}$6:{col}${last}'
            crit=f'Raw_Data!$A$6:$A${last},$A{r},Raw_Data!$B$6:$B${last},$B{r}'
            if m.startswith('Generation'):
                f=f'=SUMIFS({rng},{crit},Raw_Data!$C$6:$C${last},"Generation (TWh)")';nf='0.000'
            elif m.startswith('Curtailment (TWh)'):
                f=f'=SUMIFS({rng},{crit},Raw_Data!$C$6:$C${last},"Curtailment (TWh)")';nf='0.000'
            elif 'of generation' in m:
                f=f'=IF({rc}{start}>0,{rc}{start+1}/{rc}{start},"")';nf='0.0%'
            else:
                f=f'=IF({rc}{start}+{rc}{start+1}>0,{rc}{start+1}/({rc}{start}+{rc}{start+1}),"")';nf='0.0%'
            c=b.cell(r,4+k,f);c.number_format=nf
        if 'rate' in m:
            for j in range(1,4+len(yrs)): b.cell(r,j).font=bold if j<=3 else Font(bold=True)
        r+=1
    r+=1
b.freeze_panes='D6'
for j,w in enumerate([22,15,40],1): b.column_dimensions[L(j)].width=w
o.save('/home/claude/outputs/FES2025_Curtailment_Rates_by_Technology.xlsx')
print(len(data),last)
