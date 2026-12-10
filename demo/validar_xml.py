"""Validação independente do Django: datas, FIFO, saldos, receita e canais."""
from pathlib import Path
from datetime import datetime, date
from decimal import Decimal
from collections import defaultdict, Counter
from xml.etree import ElementTree as ET
root=ET.parse(Path(__file__).with_name('historico_comercial.xml')).getroot()
assert root.get('origin')=='simulated'
start,end=map(date.fromisoformat,(root.get('start'),root.get('end')))
p={e.get('sku'):e for e in root.find('products')}
assert len(p)==len(root.find('products'))
stock=defaultdict(list); receipts=sales=0; revenue=hv=wholesale=Decimal(0); months=Counter(); cap=Counter(); kettle=Counter(); costs=defaultdict(set); neg=0
for e in sorted((e for e in root.find('events') if e.tag!='expense'),key=lambda e:e.get('at')):
 t=datetime.fromisoformat(e.get('at')); assert start<=t.date()<=end
 if e.tag=='receipt':
  sku=e.get('sku'); q=int(e.get('quantity')); c=Decimal(e.get('unit_cost')); assert q>0 and c>0 and c<=Decimal(p[sku].get('sale_price'))
  assert t.date()>=date.fromisoformat(p[sku].get('introduced')); stock[sku].append([q,c]); costs[sku].add(c); receipts+=1
 else:
  assert e.get('channel') in ('varejo','atacado'); sales+=1; seen=set(); net=-Decimal(e.get('discount')); cmv=Decimal(0); h=False
  assert t.hour!=12 and t.hour>=8 and t.hour<=19 and t.weekday()!=6
  for l in e:
   sku=l.get('sku'); assert sku not in seen; seen.add(sku); q=int(l.get('quantity')); assert q>0 and t.date()>=date.fromisoformat(p[sku].get('introduced')); left=q
   net+=q*Decimal(l.get('unit_price')); h|=p[sku].get('category')=='Havaianas'
   if p[sku].get('name')=='Boné': cap[t.strftime('%Y-%m')]+=q
   if p[sku].get('name')=='Chaleira Elétrica': kettle[t.strftime('%Y-%m')]+=q
   for lot in stock[sku]:
    n=min(left,lot[0]); lot[0]-=n; left-=n; cmv+=n*lot[1]
    if not left: break
   assert left==0
  assert net>=0
  if net<cmv: neg+=1
  revenue+=net; months[t.strftime('%Y-%m')]+=net
  if h: hv+=net
  if e.get('channel')=='atacado': wholesale+=net
assert 0.38<=float(hv/revenue)<=0.42
assert all(m>= '2026-04' for m in kettle)
assert cap['2026-09']>cap['2026-08'] and cap['2026-10']>cap['2026-08']
print(f'OK: {len(p)} produtos; {sales} vendas; {receipts} recebimentos; {sum(q for lots in stock.values() for q,c in lots)} unidades finais.')
print(f'Receita {revenue}; Havaianas {hv} ({hv/revenue:.2%}); atacado {wholesale} ({wholesale/revenue:.2%}); vendas abaixo do custo {neg}.')
print('Chaleiras por mês:',dict(kettle)); print('Bonés por mês:',dict(cap)); print('SKUs com variação de custo:',sum(len(s)>1 for s in costs.values()))
