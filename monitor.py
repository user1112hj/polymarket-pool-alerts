import html
import json
import re
from datetime import datetime, timedelta
from typing import List, Dict, Optional

from database import get_previous_snapshot
from fetch_data import fetch_event

EXCLUDED_TAGS = {"crypto", "politics", "pop-culture", "weather"}

def is_sports_event(event: Dict) -> bool:
    """True for events tagged sports and none of the excluded categories"""
    tags = {tag.get('slug') for tag in event.get('tags') or []}
    return 'sports' in tags and not tags & EXCLUDED_TAGS

def detect_changes(events: List[Dict], threshold_usd: float, max_age_minutes: float) -> List[Dict]:
    """
    Find matches whose volume or liquidity grew by at least threshold_usd

    Args:
        events: Current event data from Polymarket API
        threshold_usd: Minimum increase in dollars to trigger an alert
        max_age_minutes: Ignore older snapshots, their growth built up over too long

    Returns:
        One alert per match, biggest spike first
    """
    oldest = datetime.utcnow() - timedelta(minutes=max_age_minutes)
    matches = {}

    for event in events:
        if not is_sports_event(event) or event.get('ended'):
            continue

        previous = get_previous_snapshot(event['id'])
        if previous is None or datetime.fromisoformat(previous['timestamp']) < oldest:
            continue

        # Polymarket splits one game into several events (e.g. "- Exact Score")
        match = matches.setdefault(event.get('gameId') or event['id'],
                                   {'events': [], 'volume': 0, 'liquidity': 0})
        match['events'].append(event)
        match['volume'] += event.get('volume', 0) - previous['volume']
        match['liquidity'] += event.get('liquidity', 0) - previous['liquidity']

    alerts = []
    for match in matches.values():
        # Volume takes priority when both spiked
        for kind in ('volume', 'liquidity'):
            if match[kind] >= threshold_usd:
                alert = build_alert(match['events'], kind, match[kind])
                if alert:
                    alerts.append(alert)
                break

    return sorted(alerts, key=lambda a: a['spike_amount'], reverse=True)

def has_moneyline(event: Dict) -> bool:
    return any(m.get('sportsMarketType') == 'moneyline' for m in event.get('markets') or [])

def build_alert(events: List[Dict], kind: str, amount: float) -> Optional[Dict]:
    """Describe a spike using the match's main (winner) event"""
    event = next((e for e in events if has_moneyline(e)), None)

    if event is None:
        event = events[0]
        # Only side markets spiked: look up the main event of the game
        base = re.match(r'(.+-\d{4}-\d{2}-\d{2})-', event.get('slug', ''))
        if event.get('gameId') and base:
            event = fetch_event(base.group(1)) or event

    leader = leading_outcome(event)
    if leader is None:
        return None

    name, price = leader
    return {
        'type': kind,
        'spike_amount': amount,
        'title': event.get('title', 'Unknown'),
        'outcome': name,
        'decimal_odds': 1 / price,
        'url': f"https://polymarket.com/event/{event['slug']}",
    }

def leading_outcome(event: Dict) -> Optional[tuple]:
    """Return (name, price) of the favourite, or None if nothing is priced"""
    markets = [m for m in event.get('markets') or []
               if not m.get('closed') and m.get('outcomePrices')]
    markets = [m for m in markets if m.get('sportsMarketType') == 'moneyline'] or markets

    candidates = []
    for market in markets:
        outcomes = json.loads(market['outcomes'])
        prices = [float(p) for p in json.loads(market['outcomePrices'])]
        label = market.get('groupItemTitle')

        if outcomes[0] == 'Yes' and label:
            # One Yes/No market per contender (soccer 1X2, outright winners)
            candidates.append(('Равенство' if label.startswith('Draw') else label, prices[0]))
        elif outcomes[0] == 'Yes' and len(markets) > 1:
            candidates.append((market.get('question', 'Yes'), prices[0]))
        else:
            candidates.extend(zip(outcomes, prices))

    candidates = [c for c in candidates if c[1] > 0]
    return max(candidates, key=lambda c: c[1]) if candidates else None

def format_alert_message(alert: Dict) -> str:
    """Format an alert in Bulgarian (Telegram HTML mode)"""
    spike = 'ОБЕМА' if alert['type'] == 'volume' else 'ЛИКВИДНОСТТА'

    return (
        f"🌊 СКОК В {spike}: +${alert['spike_amount']:,.0f}\n"
        f"🏆 Мач: {html.escape(alert['title'])}\n"
        f"👑 Водещ изход: {html.escape(alert['outcome'])}\n"
        f"📊 Коефициент: {alert['decimal_odds']:.2f}\n"
        f"🔗 {alert['url']}"
    )
