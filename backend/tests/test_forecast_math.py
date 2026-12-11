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
    assert result['folds'] == 8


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
