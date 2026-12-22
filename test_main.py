from main import read_orders, validate_rows, convert_amounts, count_malformed, aggregate_daily, format_report
import pytest
from decimal import Decimal

#validate_rows tests
def test_valid_row():
    rows = [{'amount':'234','status':'paid','created_at':'2026-01-15'}]
    assert validate_rows(rows)[0]['Valid'] is True

def test_invalid_date():
    rows = [{'id':'44534%','amount':'5.0','status':'paid','created_at':'2026/01/15'}]
    assert validate_rows(rows)[0]['Valid'] is False

def test_empty_status():
    rows = [{'amount':'234','status':'','created_at':'2026-01-15'}]
    assert validate_rows(rows)[0]['Valid'] is False

def test_incorrect_amount():
    rows = [{'amount':'spam','status':'paid','created_at':'2026-01-15'}]
    assert validate_rows(rows)[0]['Valid'] is False

def test_empty_input():
    rows = []
    assert validate_rows(rows) == []

#convert_amounts tests
def test_convert_malformed():
    rows = [{'amount':'spam','status':'paid','created_at':'2026-01-15', 'Valid':False}]
    assert convert_amounts(rows)[0]['amount'] == 'spam' #malformed amount value left untouched

def test_convert_valid():
    rows = [{'amount':'234','status':'paid','created_at':'2026-01-15', 'Valid':True}]
    assert convert_amounts(rows)[0]['amount'] == Decimal('234')

def test_convert_empty_input():
    rows = []
    assert convert_amounts(rows) == []

#count_malformed tests
@pytest.mark.parametrize("amount, Valid, expected", [
    ('234', True, 0), ('spam', False, 1)
])

def test_count_malformed(amount, Valid, expected):
    rows = [{'amount': amount,'status':'paid','created_at':'2026-01-15', 'Valid': Valid}]
    assert count_malformed(rows) == expected

def test_count_malformed_empty():
    rows = []
    assert count_malformed(rows) == 0

#aggreagate_daily tests
def test_aggregate_daily_valid_paid():
    rows = [{'amount':Decimal('234'),'status':'paid','created_at':'2026-01-15', 'Valid':True}, {'amount':Decimal('876'),'status':'paid','created_at':'2026-01-14', 'Valid':True}]
    assert aggregate_daily(rows) == [{'date':'2026-01-14', 'count':1, 'total':Decimal('876')}, {'date':'2026-01-15', 'count':1, 'total':Decimal('234')}]

def test_aggregate_daily_invalid_notpaid():
    rows = [{'amount':'spam','status':'pending','created_at':'2026-01-15', 'Valid':False}]
    assert aggregate_daily(rows) == []

def test_aggregate_daily_empty_input():
    rows = []
    assert aggregate_daily(rows) == []

def test_aggregate_daily_sort_dates_correct():
    rows = [{'amount':Decimal('234'),'status':'paid','created_at':'2026-01-15', 'Valid':True}, {'amount':Decimal('876'),'status':'paid','created_at':'2026-01-14', 'Valid':True}]
    assert aggregate_daily(rows)[0]['date'] == '2026-01-14'

#format_report_tests
def test_format_report_ok_header():
    daily = [{'date':'2026-01-14', 'count':1, 'total':Decimal('876')}, {'date':'2026-01-15', 'count':1, 'total':Decimal('234')}]
    malformed_count = 0
    assert f"Daily paid orders summary (2026-01-14..2026-01-15)" in format_report(daily,malformed_count)

def test_format_report_empty():
    daily =[]
    malformed_count = 0
    assert format_report(daily,malformed_count) == "There are no paid orders for the period\nSkipped malformed rows: 0"

def test_format_report_one_date_input():
    daily = [{'date':'2026-01-14', 'count':1, 'total':Decimal('876')}]
    malformed_count = 0
    assert f"Daily paid orders summary (2026-01-14..2026-01-14)" in format_report(daily,malformed_count)

#read_orders tests
def test_read_orders_ok(tmp_path):
    p = tmp_path / "orders.csv"
    p.write_text("created_at,amount,status\n2026-01-01,10,paid\n", encoding="utf-8")
    rows = read_orders(str(p))
    assert len(rows) == 1
    assert rows[0]['amount'] == '10'

def test_read_orders_mis_col(tmp_path):
    p = tmp_path / "orders.csv"
    p.write_text("amount,status\n10,paid\n", encoding="utf-8")
    with pytest.raises(ValueError):
        read_orders(p)





