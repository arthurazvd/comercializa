"""Pure functions: chronological forecast comparison, no information leakage."""
from math import sqrt, ceil


def moving_average(values, k):
    return sum(values[-k:]) / k


def exponential(values, alpha):
    level = float(values[0])
    for value in values[1:]:
        level = alpha * value + (1-alpha) * level
    return level


def choose_forecast(values):
    """Use identical expanding-window one-step folds for every eligible model."""
    n = len(values)
    if n < 2:
        return None
    if n < 5:
        return {'method': 'Média simples (histórico curto)', 'prediction': sum(values)/n, 'next_prediction': sum(values)/n,
                'mae': None, 'rmse': None, 'wape': None, 'folds': 0, 'candidates': []}
    ks = [k for k in (2,3,4,6) if k <= n-3]
    candidates = [(f'MM k={k}', lambda v,k=k: moving_average(v,k)) for k in ks]
    candidates += [(f'SES α={a:g}', lambda v,a=a: exponential(v,a)) for a in (.2,.5,.8)]
    start = max(ks)
    scored=[]
    for name, fn in candidates:
        errors=[fn(values[:i])-values[i] for i in range(start,n)]
        mae=sum(abs(e) for e in errors)/len(errors)
        rmse=sqrt(sum(e*e for e in errors)/len(errors))
        total=sum(values[start:]); wape=100*sum(abs(e) for e in errors)/total if total else None
        prediction=fn(values)
        scored.append({'method':name,'prediction':prediction,'next_prediction':fn([*values,prediction]),'mae':mae,'rmse':rmse,'wape':wape,'folds':len(errors)})
    best=min(scored,key=lambda x:(x['mae'],x['rmse'],x['method']))
    return {**best,'candidates':scored}


def purchase_quantity(prediction, sold_current, available, minimum):
    """Cover remaining current month + next month + minimum reserve."""
    if prediction <= 0:
        return 0
    remaining=max(0,ceil(prediction)-sold_current)
    return max(0,remaining+ceil(prediction)+minimum-available)


def seasonal_reference(history, target, *, min_previous=2):
    """Same calendar month, only available historical observations; no implicit event recurrence."""
    values=[v for m,v in history if m.month==target.month and m<target]
    return {'observations':len(values),'last_year':values[-1] if values else None,
            'average':sum(values)/len(values) if len(values)>=min_previous else None}

def planning_quantity(current_prediction, next_prediction, sold_current, available, minimum):
    if next_prediction<=0 and current_prediction<=sold_current:
        return 0
    return max(0,max(0,ceil(current_prediction)-sold_current)+ceil(next_prediction)+minimum-available)
