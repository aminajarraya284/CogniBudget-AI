import math
import pandas as pd
import pytest
from cognibudget.engine import compare, context_tokens, projection, total_seconds

def row(**kw):
    return pd.Series(dict(energy=10., carbon=5., water=20., latency=2., code=62., terminal=63., scicode=64., instructions=65., **kw))

def test_reject_known_regression_even_when_another_capability_unknown():
    a = row()
    b = a.copy(); b['energy'] = 4.; b['terminal'] = 13.; b['code'] = math.nan
    result = compare(a, b, ['code', 'terminal'])
    assert result['verdict'] == 'REJECT'
    assert result['unknowns'] == ['code']
    assert result['violations'] == ['terminal']

def test_missing_required_evidence_abstains():
    a = row(); b = a.copy(); b['energy'] = 4.; b['code'] = math.nan
    assert compare(a, b, ['code'])['verdict'] == 'EVALUATE'

def test_resource_context_and_units():
    a = row(); b = a.copy(); b['energy'] = 5.; b['carbon'] = 6.; b['ContextWindow'] = '128k'
    assert compare(a, b, ['code'], protect_carbon=True)['verdict'] == 'REJECT'
    assert compare(a, b, ['code'], min_context=128000)['verdict'] == 'RECOMMEND'
    assert compare(a, b, ['code'], min_context=129000)['verdict'] == 'REJECT'
    assert context_tokens('1m') == 1000000
    assert projection(a, b, 1000)['énergie kWh'] == 5
    assert projection(a, b, 1000)['carbone kgCO2e'] == -1

def test_latency_and_input_validation():
    a = row(); a['MedianTokens/s'] = '50'; a['Query Length'] = 1500
    assert total_seconds(a, 1500) == 32
    b = a.copy(); b['energy'] = 4.; b['MedianTokens/s'] = '--'
    assert compare(a, b, ['code'], latency_mode='total')['verdict'] == 'EVALUATE'
    with pytest.raises(ValueError): compare(a, b, [])

def test_absolute_floor_rejects_even_if_reference_unknown():
    a = row(); b = a.copy(); a['code'] = math.nan; b['energy'] = 4.; b['code'] = 40.
    assert compare(a, b, ['code'], thresholds={'code': 50.})['verdict'] == 'REJECT'
