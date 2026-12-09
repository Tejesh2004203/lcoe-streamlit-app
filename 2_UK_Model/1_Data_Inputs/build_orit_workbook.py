# Code generated with the help of Claude (Anthropic; Sonnet and Opus models). Output reviewed by Karthik and Tejesh.
import openpyxl
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter as L
o=openpyxl.Workbook(); a=o.active; a.title='Inputs'
B=Font(bold=True); H=PatternFill('solid',fgColor='D9E1F2'); blue=Font(color='0000FF')
per=['2026-2029','2030-2034','2035-2039','2040-2044','2045-2050']
a['A1']='GB wholesale price and capture price discounts (as published)';a['A1'].font=Font(bold=True,size=12)
a['A2']='Source: Octopus Renewables Infrastructure Trust plc (ORIT), Half-Year Results to 30 June 2026 (22 Sep 2026), "Portfolio Valuation" section, GB rows of the baseload price / capture price discount table (labelled Figure 11 on the page retrieved).'
a['A3']='URL: https://www.theaic.co.uk/companydata/octopus-renewables-infrastructure/announcements/9783189  (same RNS is reposted on London South East, investegate). Verify figure number, units and values against the original PDF before citing.'
a['A4']='Basis: baseload price in real 2026 (source unit "/MWh (real2026)"; currency symbol not shown on the page, GBP assumed for GB market). Discounts are capture price discounts to baseload from independent third-party advisers (unnamed), per ORIT.'
for j,x in enumerate(['Variable','Units']+per,1):
    c=a.cell(6,j,x);c.font=B;c.fill=H
rows=[('Baseload price','GBP/MWh (real 2026)',[79,73,75,71,68],'0'),
('Capture price discount - Solar PV','%',[.24,.28,.27,.29,.32],'0%'),
('Capture price discount - Onshore wind','%',[.14,.19,.22,.24,.25],'0%'),
('Capture price discount - Offshore wind','%',[.12,.19,.21,.24,.24],'0%')]
for i,(n,u,v,f) in enumerate(rows,7):
    a.cell(i,1,n);a.cell(i,2,u)
    for k,x in enumerate(v):
        c=a.cell(i,3+k,x);c.number_format=f;c.font=blue
a.column_dimensions['A'].width=40;a.column_dimensions['B'].width=22
for k in range(5): a.column_dimensions[L(3+k)].width=12
c=o.create_sheet('Calculated')
c['A1']='Value factors and captured prices (formulas from Inputs)';c['A1'].font=Font(bold=True,size=12)
c['A2']='Value factor = 1 - capture price discount.  Captured price = baseload price x value factor.  Merchant only: excludes CfD, subsidies, PPA premia.'
for j,x in enumerate(['Technology','Metric','Units']+per,1):
    cc=c.cell(4,j,x);cc.font=B;cc.fill=H
r=5
for t,src in [('Solar PV',8),('Onshore wind',9),('Offshore wind',10)]:
    for m,u in [('Value factor','ratio'),('Captured price','GBP/MWh (real 2026)')]:
        c.cell(r,1,t);c.cell(r,2,m);c.cell(r,3,u)
        for k in range(5):
            col=L(3+k)
            f=f'=1-Inputs!{col}{src}' if m=='Value factor' else f'=Inputs!{col}$7*(1-Inputs!{col}{src})'
            x=c.cell(r,4+k,f);x.number_format='0.00' if m=='Value factor' else '0.00'
        r+=1
c.column_dimensions['A'].width=16;c.column_dimensions['B'].width=16;c.column_dimensions['C'].width=22
for k in range(5): c.column_dimensions[L(4+k)].width=12
o.save('/home/claude/outputs/GB_Capture_Prices_ORIT_H1_2026.xlsx')
