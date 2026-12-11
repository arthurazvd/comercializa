"""Pure functions: chronological forecast comparison, no information leakage."""
from math import sqrt, ceil


def moving_average(values, k):
    return sum(values[-k:]) / k


def exponential(values, alpha):
    level = float(values[0])
    for value in values[1:]:
        level = alpha * value + (1-alpha) * level
    return level


def weighted_average(values, k):
    weights = range(1, k+1)
    return sum(v*w for v, w in zip(values[-k:], weights)) / sum(weights)


def linear_trend(values):
    n = len(values)
    mean_x = (n-1)/2
    mean_y = sum(values)/n
    slope = sum((i-mean_x)*(v-mean_y) for i,v in enumerate(values)) / sum((i-mean_x)**2 for i in range(n))
    return max(0, mean_y + slope*(n-mean_x))


def holt(values, alpha=.5, beta=.3):
    level, trend = float(values[0]), float(values[1]-values[0])
    for value in values[1:]:
        previous = level
        level = alpha*value + (1-alpha)*(level+trend)
        trend = beta*(level-previous) + (1-beta)*trend
    return max(0, level+trend)


def seasonal_naive(values):
    return values[-12]


def seasonal_blend(values):
    return (seasonal_naive(values) + moving_average(values, 3))/2


def choose_forecast(values):
    """Use identical expanding-window one-step folds for every eligible model."""
    n = len(values)
    if n < 2:
        return None
    if n < 5:
        return {'method': 'Média simples (histórico curto)', 'prediction': sum(values)/n, 'next_prediction': sum(values)/n,
                'mae': None, 'rmse': None, 'wape': None, 'folds': 0, 'candidates': []}
    ks = [k for k in (2,3,4,6) if k <= n-3]
    candidates = [(f'Média móvel simples ({k} meses)', lambda v,k=k: moving_average(v,k)) for k in ks]
    candidates += [(f'Suavização exponencial simples (α={a:g})', lambda v,a=a: exponential(v,a)) for a in (.2,.5,.8)]
    candidates += [(f'Média móvel ponderada ({k} meses)', lambda v,k=k: weighted_average(v,k)) for k in ks]
    candidates += [('Regressão linear', linear_trend), ('Método de Holt (α=0,5; β=0,3)', holt)]
    start = max(ks)
    if n >= 14:
        candidates += [('Previsão sazonal ingênua (12 meses)', seasonal_naive),
                       ('Combinação sazonal (50% anual + 50% média de 3 meses)', seasonal_blend)]
        start = 12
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
