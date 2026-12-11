from core.forecast_math import choose_forecast, purchase_quantity, moving_average, exponential


def test_constant_series():
    model = choose_forecast([4]*14)
    assert model['prediction'] == 4
    assert model['mae'] == model['rmse'] == 0
    assert len({c['folds'] for c in model['candidates']}) == 1


def test_zero_and_short_history():
    assert choose_forecast([0]) is None
    assert choose_forecast([2,4])['prediction'] == 3
    assert choose_forecast([0]*8)['wape'] is None
    assert purchase_quantity(0,0,0,5) == 0


def test_reorder_rule():
    assert purchase_quantity(12,3,5,2) == 18
    assert purchase_quantity(12,15,20,2) == 0
    assert moving_average([1,2,3],2) == 2.5
    assert exponential([1,3],.5) == 2


def test_models_use_same_folds():
    history=[1,3,2,4,5,8,9,6,3,2,8,5,7,4]
    result=choose_forecast(history)
    assert result['mae'] == min(x['mae'] for x in result['candidates'])
    assert result['folds'] == 2


def test_seasonal_reference_requires_repeated_years():
    from datetime import date
    from core.forecast_math import seasonal_reference, planning_quantity
    assert seasonal_reference([(date(2026,1,1),20)],date(2027,1,1)) == {'observations':1,'last_year':20,'average':None}
    assert seasonal_reference([(date(2025,1,1),10),(date(2026,1,1),20)],date(2027,1,1))['average']==15
    assert planning_quantity(3,5,2,2,0)==4
    assert planning_quantity(0,0,0,0,5)==0

def test_two_step_projection():
    model=choose_forecast([3]*14)
    assert model['prediction']==model['next_prediction']==3


def test_seasonal_models_and_common_folds():
    from core.forecast_math import seasonal_naive, seasonal_blend, linear_trend, weighted_average, holt
    values = [20, 100, 3, 7, 1, 2, 4, 9, 3, 5, 8, 12, 20, 100]
    result = choose_forecast(values)
    assert result['method'] == 'Previsão sazonal ingênua (12 meses)'
    assert result['prediction'] == 3 and result['next_prediction'] == 7
    assert result['mae'] == 0
    assert {c['folds'] for c in result['candidates']} == {2}
    assert seasonal_naive(values) == 3
    assert seasonal_blend(values) == (3 + (12+20+100)/3)/2
    assert weighted_average([1,2,3],3) == 14/6
    assert linear_trend([1,2,3]) == 4
    assert linear_trend([3,2,1,0]) == 0
    assert holt([1,2,3]) == 4
    assert all('sazonal' not in c['method'].lower() for c in choose_forecast(values[:13])['candidates'])
