"""Gera cenário sintético reproduzível, não fiscal, a partir do catálogo exportado."""
import calendar, csv, random, sys, math
from collections import defaultdict, Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from decimal import Decimal
import xml.etree.ElementTree as ET
import zipfile
R=random.Random(20261209)
START=date(2025,10,1); END=date(2026,12,9)
TARGETS=[5200,6200,7100,6600,5600,3500,4250,4900,6800,6300,3700,4700,5600,6450,1650]
HSHARE=[.36,.43,.48,.50,.44,.30,.32,.40,.49,.47,.30,.28,.30,.40,.46]
P={}; sales=[]; receipts=[]; expenses=[]
def cents(x): return int(round(float(x)*100))
def m(x): return f'{x/100:.2f}'
def add(sku,name,cat,cost,retail,start=START,kind='normal',minimum=2,opening=0,expiry=None):
 P[sku]=dict(sku=sku,name=name,category=cat,cost=cents(cost),retail=cents(retail),start=start,kind=kind,minimum=minimum,opening=opening,expiry=expiry)
def read_stock(path):
 # Read only this export's data, including inline and shared strings.
 ns={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
 with zipfile.ZipFile(path) as z:
  strings=[]
  if 'xl/sharedStrings.xml' in z.namelist():
   strings=[''.join(t.text or '' for t in si.findall('.//x:t',ns)) for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('x:si',ns)]
  root=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
  for row in root.findall('.//x:row',ns)[2:]:
   d={}
   for c in row.findall('x:c',ns):
    key=''.join(i for i in c.attrib['r'] if i.isalpha()); v=c.find('x:v',ns); val=v.text if v is not None else ''
    if c.get('t')=='s': val=strings[int(val)]
    if c.get('t')=='inlineStr': val=''.join(t.text or '' for t in c.findall('.//x:t',ns))
    d[key]=val
   if d.get('B'): yield d
for i,d in enumerate(read_stock(sys.argv[1]),1):
 n=d['B']; cost=float(d['J']); cat=d['C']; k='normal'; start=START
 if n=='Chaleira Elétrica': k='kettle'; start=date(2026,4,1)
 elif n=='Boné': k='cap'
 elif n in ('Caxa maxmidia','Cuzedor de ovos','Fita de led','Microfone','Máquina de cortar cabelo top'): k='slow'
 elif n=='Natgel Spray': k='slow'
 elif n=='Cabo de celular': k='cable'
 retail=math.ceil(cost*1.65)-.10
 if k=='kettle': retail=59.90
 if k=='cap': retail=24.90
 add(f'DEMO-REF-{i:03}',n,cat,cost,retail,start,k,min(10,max(1,int(float(d['H'] or 0)))) if k!='cap' else 12,min(12,int(float(d['D']))), '2029-05-01' if n=='Natgel Spray' else None)
for j,(n,c,p,k,month) in enumerate([
 ('Bacia plástica 3 L',4.4,8.9,'normal',0),('Bacia plástica 10 L',10.5,19.9,'normal',0),('Boneca infantil',18,34.9,'toy',0),('Boneca com acessórios',26,49.9,'toy',0),('Cabo USB-C 1 m',5.5,12.9,'cable',0),('Carregador USB 2 portas',12,24.9,'cable',0),('Pendrive 32 GB',18,34.9,'slow',0),('Multímetro digital',24,44.9,'slow',0),('Adaptador USB OTG',5,12.9,'slow',0),('Cabo HDMI 1,5 m',8,16.9,'slow',0),('Suporte celular mesa',7.5,15.9,'slow',4),('Garrafa térmica 1 L',21,39.9,'normal',4),('Mini ventilador USB',17,32.9,'fail',8),('Garrafa térmica inox 500 ml',22,42.9,'normal',8),('Luminária USB',10,22.9,'slow',8),('Organizador plástico',8,16.9,'normal',8)]):
 cat='Eletrônico' if k in ('cable','slow','fail') else 'Brinquedos' if k=='toy' else 'Utensílios domésticos'
 add(f'DEMO-NOVO-{j+1:03}',n,cat,c,p,date(2026,month,1) if month else START,k,2,3)
for model,base,ret,whole in [('Tradicional',16.70,27.90,22.90),('Top',21.50,34.90,28.90),('Brasil',32.00,54.90,42.90)]:
 for color in ['Branca','Preta','Azul']:
  for size in ['35/36','37/38','39/40','41/42']:
   sku=f'DEMO-HAV-{model[:3].upper()}-{color[:2].upper()}-{size[:2]}'
   add(sku,f'Havaianas {model} {color} {size}','Havaianas',base,ret,START,'hav',2,0)
   P[sku]['wholesale']=cents(whole); P[sku]['model']=model; P[sku]['color']=color; P[sku]['size']=size
for color in ['Branca','Preta','Azul']:
 for size in ['27/28','29/30','31/32','33/34']:
  sku=f'DEMO-HAV-KID-{color[:2].upper()}-{size[:2]}'
  add(sku,f'Havaianas Top Infantil {color} {size}','Havaianas',19.5,32.9,START,'hav',1,0)
  P[sku].update(wholesale=2590,model='Infantil',color=color,size=size)
def stamp(day, morning=False):
 if morning: minute=R.randrange(7*60+3,8*60)
 else:
  period=R.choices([(8*60,11*60+55),(13*60+5,17*60+55),(18*60,19*60+5)],[.69,.27,.04])[0]; minute=R.randrange(*period)
 return f'{day.isoformat()}T{minute//60:02}:{minute%60:02}:{R.randrange(60):02}-03:00'
def month_date(i): return date(2025+(9+i)//12,(9+i)%12+1,1)
def price(sku,i,channel):
 p=P[sku]; base=p.get('wholesale',int(p['retail']*.88)) if channel=='atacado' else p['retail']; return base+(100 if i>=10 and base>=1500 else 0)
def make_sale(day, items,channel,i):
 lines=[(sku,q,price(sku,i,channel)) for sku,q in items]; val=sum(q*v for sku,q,v in lines)
 discount=R.choice([0,0,0,0,0,100,200]) if channel=='varejo' and val>=3000 else 0
 sales.append(dict(at=stamp(day),channel=channel,lines=lines,discount=discount)); return val-discount
for i,target in enumerate(TARGETS):
 mo=month_date(i); last=min(END,mo.replace(day=calendar.monthrange(mo.year,mo.month)[1])); days=[mo+timedelta(days=x) for x in range((last-mo).days+1) if (mo+timedelta(days=x)).weekday()!=6]
 day=lambda:R.choice(days)
 target*=100; hv=0; other=0; active=[sku for sku,p in P.items() if p['start']<=mo]
 hav=[s for s in active if P[s]['kind']=='hav']; groups=defaultdict(list)
 for s in hav: groups[(P[s]['model'],P[s]['color'])].append(s)
 weights=lambda s: 5 if P[s]['model']=='Brasil' and mo.year==2026 and mo.month in (5,6,7) else (1.1 if P[s]['model']=='Infantil' else 2)
 # Wholesale orders are assorted 12-pair packs, then retail fills the remaining target.
 hv_goal=int(target*HSHARE[i]); pack_goal=hv_goal*R.uniform(.40,.62)
 while hv<pack_goal:
  g=R.choices(list(groups),[weights(groups[k][0]) for k in groups])[0]; arr=groups[g]; q=Counter(R.choices(arr,weights=[2,4,4,2],k=12))
  estimate=sum(price(s,i,'atacado')*n for s,n in q.items())
  if hv+estimate>hv_goal: break
  hv+=make_sale(day(),list(q.items()),'atacado',i)
 while hv<hv_goal-1800:
  s=R.choices(hav,[weights(x) for x in hav])[0]; hv+=make_sale(day(),[(s,1)],'varejo',i)
 for s in active:
  p=P[s]; k=p['kind']; q=0
  if k=='slow': q=R.choices([0,1,2],[.43,.44,.13])[0] if i!=14 else R.choice([0,0,1])
  elif k=='kettle': q={4:0}.get(mo.month,0) if mo.year==2025 else {4:3,5:8,6:10,7:7,8:3,9:3,10:4,11:9,12:2}.get(mo.month,0)
  elif k=='fail': q={8:2,9:1,10:0,11:0,12:0}.get(mo.month,0)
  elif k=='cap': q=R.randint(6,12) if mo.month not in (9,10) or mo.year!=2026 else (42 if mo.month==9 else 38); q=min(q,3) if i==14 else q
  elif k=='cable': q=R.randint(2,6) if i!=14 else 1
  if k=='cap' and q>=30:
   other+=make_sale(day(),[(s,24)],'atacado',i); q-=24
  for _ in range(q): other+=make_sale(day(),[(s,1)],'varejo',i)
 normal=[s for s in active if P[s]['kind'] in ('normal','toy')]
 goal=target-hv
 while other<goal-900:
  def wt(s):
   p=P[s]; n=p['name']; return (5 if p['kind']=='toy' and mo.month in (10,12) else 1.5 if p['kind']=='toy' else 4 if n in ('Rasteirinha','Óculos','Cueca Box','Perfume','Bacia plástica 3 L') else 2)
  s=R.choices(normal,[wt(s) for s in normal])[0]; q=R.choices([1,2,3],[.85,.12,.03])[0]; ch='varejo'
  if P[s]['name'] in ('Rasteirinha','Cueca Box') and R.random()<.18 and goal-other>12000: q=R.choice([6,8,10]); ch='atacado'
  if other+price(s,i,ch)*q>goal+1800: q=1; ch='varejo'
  other+=make_sale(day(),[(s,q)],ch,i)
 for cat,n,amount in [('frete','Frete local',R.randint(85,170)),('contas','Energia e comunicação',R.randint(110,185)),('outros','Material de embalagem',R.randint(25,65))]:
  if i==14: amount=round(amount*.3)
  expenses.append((day().isoformat(),cat,n,amount*100))
# Purchases before sales, with cost movement and opening stock, batch demand and inventory buffers.
sales.sort(key=lambda s:s['at']); demands=defaultdict(Counter)
for s in sales:
 for sku,q,v in s['lines']: demands[s['at'][:7]][sku]+=q
stock=Counter(); purchase_cost={}; last_cost={}; monthly_purchases=Counter()
for i in range(len(TARGETS)):
 mo=month_date(i); key=mo.isoformat()[:7]
 for sku,p in P.items():
  if p['start']>mo: continue
  d=demands[key][sku]; first=p['start']==mo
  buffer=(R.randint(1,4) if p['kind']=='hav' else R.randint(2,5) if p['kind'] not in ('slow','fail') else 1)
  desired=d+buffer
  if first: desired=max(desired,p['opening'], 10 if p['kind']=='fail' else 0)
  if p['kind']=='fail' and not first: continue
  if p['kind']=='hav' and p.get('model')=='Brasil' and mo==date(2026,5,1): desired+=3
  # Leave several low stock signals at cutoff rather than overfill everything.
  if i==14 and R.random()<.60: desired=d
  q=max(0,desired-stock[sku]);
  if q==0: continue
  base=p['cost']; drift=round(base*(i/14)*.045); variation=R.choice([-30,-10,0,15,35,60]) if base<2500 else R.choice([-75,-25,0,50,100,150]); cost=max(100,base+drift+variation)
  receipts.append(dict(at=stamp(mo,True),sku=sku,q=q,cost=cost)); monthly_purchases[key]+=q*cost; stock[sku]+=q; last_cost[sku]=cost
 for sku,q in demands[key].items():
  stock[sku]-=q; assert stock[sku]>=0,(sku,key)
root=ET.Element('comercializa_demo',version='1',origin='simulated',start=str(START),end=str(END),scenario='variedades RN; nao fiscal')
cat=ET.SubElement(root,'products')
for sku,p in P.items():
 attrs=dict(sku=sku,name=p['name'],category=p['category'],purchase_price=m(p['cost']),sale_price=m(price(sku,14,'varejo')),minimum_stock=str(p['minimum']),introduced=str(p['start']))
 if p['expiry']: attrs['expiration_date']=p['expiry']
 ET.SubElement(cat,'product',attrs)
events=ET.SubElement(root,'events')
for r in sorted(receipts,key=lambda r:r['at']): ET.SubElement(events,'receipt',at=r['at'],sku=r['sku'],quantity=str(r['q']),unit_cost=m(r['cost']))
for s in sales:
 e=ET.SubElement(events,'sale',at=s['at'],channel=s['channel'],discount=m(s['discount']))
 for sku,q,v in s['lines']: ET.SubElement(e,'item',sku=sku,quantity=str(q),unit_price=m(v))
for dt,c,n,a in expenses: ET.SubElement(events,'expense',date=dt,category=c,description=n,amount=m(a))
ET.indent(root); out=Path(__file__).parent; ET.ElementTree(root).write(out/'historico_simulado.xml',encoding='utf-8',xml_declaration=True)
# independent FIFO replay and summary
lots=defaultdict(list); monthly=defaultdict(Counter); all_events=sorted([(r['at'],0,r) for r in receipts]+[(s['at'],1,s) for s in sales],key=lambda x:(x[0],x[1]))
for ts,typ,obj in all_events:
 key=ts[:7]
 if typ==0: lots[obj['sku']].append([obj['q'],obj['cost']]); continue
 rev=0; cmv=0; h=0
 for sku,q,v in obj['lines']:
  rev+=q*v; h+=q*v if P[sku]['kind']=='hav' else 0; left=q
  for lot in lots[sku]:
   take=min(left,lot[0]); lot[0]-=take; left-=take; cmv+=take*lot[1]
   if not left: break
  assert not left
 net=rev-obj['discount']; b=monthly[key]; b.update(receita=net,cmv=cmv,havaianas=round(h*net/rev),vendas=1,atacado=net if obj['channel']=='atacado' else 0,unidades=sum(x[1] for x in obj['lines']))
for dt,c,n,a in expenses: monthly[dt[:7]]['despesas']+=a
with (out/'resumo_mensal.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,delimiter=';'); w.writerow(['mes','receita','havaianas','atacado','CMV','lucro_bruto','compras','despesas','resultado','vendas','unidades'])
 for key,b in sorted(monthly.items()): w.writerow([key,*[m(v).replace('.',',') for v in [b['receita'],b['havaianas'],b['atacado'],b['cmv'],b['receita']-b['cmv'],monthly_purchases[key],b['despesas'],b['receita']-b['cmv']-b['despesas']]],b['vendas'],b['unidades']])
print('Produtos',len(P),'vendas',len(sales),'recebimentos',len(receipts),'receita',sum(b['receita'] for b in monthly.values())/100,'havaianas',sum(b['havaianas'] for b in monthly.values())/sum(b['receita'] for b in monthly.values()),'saldo',sum(stock.values()))
