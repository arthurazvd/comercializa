from collections import defaultdict
from datetime import date
from decimal import Decimal
from math import ceil
from django.db.models import Sum, F, DecimalField, ExpressionWrapper
from django.db.models.functions import TruncMonth
from django.utils import timezone
from .models import Product, SaleItem
from .stock_lots import stock_snapshot
from .forecast_math import choose_forecast, planning_quantity, seasonal_reference


def shift_month(d, n):
    y, m = divmod(d.year*12+d.month-1+n,12)
    return date(y,m+1,1)


def demand_forecast(today=None):
    today=today or timezone.localdate(); current=today.replace(day=1); next_month=shift_month(current,1)
    start=shift_month(current,-24)
    tz=timezone.get_current_timezone()
    items=SaleItem.objects.filter(sale__canceled_at__isnull=True,sale__created_at__date__gte=start,sale__created_at__date__lte=today)
    rows=items.annotate(month=TruncMonth('sale__created_at',tzinfo=tz)).values('product_id','month').annotate(units=Sum('quantity'),gross=Sum(ExpressionWrapper(F('quantity')*F('unit_price'),output_field=DecimalField(max_digits=18,decimal_places=2))))
    history=defaultdict(dict)
    for r in rows: history[r['product_id']][r['month'].date()]=(r['units'],r['gross'] or Decimal(0))
    result=[]; limited=0
    for p in Product.objects.filter(active=True).prefetch_related('lots'):
        hist=history[p.pk]
        created=timezone.localtime(p.created_at).date(); first=created.replace(day=1)
        # Exclude the product's first incomplete month, but never erase imported dated sales.
        if created.day!=1: first=shift_month(first,1)
        if hist and min(hist)<created.replace(day=1): first=min(first,min(hist))
        first=max(first,start)
        months=[]; cursor=first
        while cursor<current:
            months.append(cursor); cursor=shift_month(cursor,1)
        values=[hist.get(m,(0,0))[0] for m in months]
        if len(values)<2: limited+=1; continue
        model=choose_forecast(values)
        current_prediction=model['prediction']; pred=model.get('next_prediction',current_prediction); current_sold=hist.get(current,(0,0))[0]
        reference=seasonal_reference(list(zip(months,values)),next_month)
        # Only blend calendar seasonality when repeated observations exist. A single year is context, not proof.
        if reference['average'] is not None: pred=(pred+reference['average'])/2
        available=stock_snapshot(p,today)['available_stock']
        # Exclude stock expiring before the end of the target month from the conservative purchase position.
        target_end=shift_month(next_month,1)
        lots=list(p.lots.all()); legacy=max(0,p.stock-sum(l.quantity for l in lots))
        usable=sum(l.quantity for l in lots if not l.expiration_date or l.expiration_date>=target_end)
        if not p.expiration_date or p.expiration_date>=target_end: usable+=legacy
        recent=[hist.get(m,(0,Decimal(0))) for m in months[-3:]]
        recent_units=sum(v[0] for v in recent); recent_gross=sum(v[1] for v in recent)
        unit_price=recent_gross/recent_units if recent_units else p.sale_price
        margin=unit_price-p.purchase_price
        reserve=p.minimum_stock if recent_units>=6 else 0
        q=planning_quantity(current_prediction,pred,current_sold,usable,reserve) if margin>0 else 0
        # Avoid speculative restocking when recent demand is absent.
        if not recent_units: q=0
        contribution=margin*min(q,ceil(pred)) if q else Decimal(0)
        result.append({'id':p.pk,'name':p.name,'sku':p.sku,'months':len(values),'last_month':values[-1],
                       'series':[{'month':m.isoformat()[:7],'units':v} for m,v in zip(months,values)],
                       'method':model['method'],'forecast':round(pred,2),'mae':round(model['mae'],2) if model['mae'] is not None else None,
                       'rmse':round(model['rmse'],2) if model['rmse'] is not None else None,'wape':round(model['wape'],2) if model['wape'] is not None else None,
                       'folds':model['folds'],'candidates':[{**x,'prediction':round(x['prediction'],2),'mae':round(x['mae'],2),'rmse':round(x['rmse'],2),'wape':round(x['wape'],2) if x['wape'] is not None else None} for x in model['candidates']],
                       'current_sold':current_sold,'current_month':current.isoformat()[:7],'current_prediction':round(current_prediction,2),'last_year_same_month':reference['last_year'],'seasonal_observations':reference['observations'],'seasonal_average':reference['average'],'stock':available,'usable_stock':usable,'minimum':reserve,'purchase':q,'purchase_cost':round(float(p.purchase_price*q),2),
                       'unit_margin_before_discounts':round(float(margin),2),'potential_gross_contribution':round(float(contribution),2),
                       'action':'Comprar' if q else 'Reavaliar sazonalidade' if reference['last_year'] and reference['last_year']>usable else 'Sem reposição sugerida' if recent_units else 'Reavaliar / sem giro recente'})
    result.sort(key=lambda r:(-r['potential_gross_contribution'],-r['purchase'],r['name']))
    return {'as_of':today.isoformat(),'target_month':next_month.isoformat()[:7],'training_end':shift_month(current,-1).isoformat()[:7],
            'limited_history':limited,'recommended_count':sum(r['purchase']>0 for r in result),'purchase_cost':round(sum(r['purchase_cost'] for r in result),2),'products':result}
