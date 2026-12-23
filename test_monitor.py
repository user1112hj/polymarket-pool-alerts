import json
import pytest

import database
from database import init_db, save_snapshot
from monitor import detect_changes, format_alert_message

@pytest.fixture(autouse=True)
def test_db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, 'DB_FILE', str(tmp_path / 'test.db'))
    init_db()

def market(label, price, outcomes=("Yes", "No"), kind='moneyline'):
    return {'groupItemTitle': label, 'sportsMarketType': kind,
            'outcomes': json.dumps(list(outcomes)),
            'outcomePrices': json.dumps([str(price), str(1 - price)])}

def event(volume=10000, liquidity=10000, tags=('sports',), **extra):
    return {'id': '1', 'slug': 'epl-ars-che', 'title': 'Arsenal vs. Chelsea',
            'volume': volume, 'liquidity': liquidity,
            'tags': [{'slug': t} for t in tags],
            'markets': [market('Arsenal', 0.5), market('Draw', 0.2), market('Chelsea', 0.3)],
            **extra}

def run(before, after):
    save_snapshot([before])
    return detect_changes([after], threshold_usd=5000, max_age_minutes=60)

def test_volume_spike_message():
    alerts = run(event(), event(volume=15000))
    assert format_alert_message(alerts[0]) == (
        "🌊 СКОК В ОБЕМА: +$5,000\n"
        "🏆 Мач: Arsenal vs. Chelsea\n"
        "👑 Водещ изход: Arsenal\n"
        "📊 Коефициент: 2.00\n"
        "🔗 https://polymarket.com/event/epl-ars-che")

def test_liquidity_only_spike():
    assert run(event(), event(liquidity=20000))[0]['type'] == 'liquidity'

def test_small_change_or_drop_is_ignored():
    assert run(event(), event(volume=14999, liquidity=0)) == []

@pytest.mark.parametrize('tag', ['crypto', 'politics', 'pop-culture', 'weather'])
def test_excluded_categories(tag):
    assert run(event(), event(volume=50000, tags=('sports', tag))) == []

def test_non_sports_and_ended_are_ignored():
    assert run(event(), event(volume=50000, tags=('business',))) == []
    assert detect_changes([event(volume=50000, ended=True)], 5000, 60) == []

def test_new_event_does_not_alert():
    assert detect_changes([event(volume=900000)], 5000, 60) == []

def test_stale_snapshot_is_ignored():
    save_snapshot([event()])
    assert detect_changes([event(volume=50000)], 5000, max_age_minutes=0) == []
