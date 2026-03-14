import logging
from datetime import datetime, timedelta, timezone
from collections import defaultdict
from core.firestore_client import wallet_transactions_col, wallets_col, ad_spend_logs_col

logger = logging.getLogger(__name__)


def _utc(ts):
    if ts is None: return None
    if hasattr(ts, "tzinfo") and ts.tzinfo is None:
        return ts.replace(tzinfo=timezone.utc)
    return ts


def get_revenue_overview():
    now    = datetime.now(timezone.utc)
    cut30  = now - timedelta(days=30)
    cut60  = now - timedelta(days=60)
    by_src = defaultdict(float)
    by_mon = defaultdict(float)
    cur30  = prev30 = 0.0

    for doc in wallet_transactions_col().stream():
        d   = doc.to_dict() or {}
        amt = float(d.get("amount", 0))
        if amt <= 0: continue
        src = d.get("source") or "other"
        by_src[src] += amt
        ca = _utc(d.get("createdAt"))
        if ca:
            by_mon[ca.strftime("%b %Y")] += amt
            if ca >= cut30:  cur30  += amt
            elif ca >= cut60: prev30 += amt

    for doc in ad_spend_logs_col().stream():
        d   = doc.to_dict() or {}
        amt = float(d.get("amount", 0))
        if amt <= 0: continue
        by_src["ads"] += amt
        ca = _utc(d.get("createdAt"))
        if ca:
            by_mon[ca.strftime("%b %Y")] += amt
            if ca >= cut30:  cur30  += amt
            elif ca >= cut60: prev30 += amt

    total    = sum(by_src.values())
    growth   = round((cur30 - prev30) / prev30 * 100, 2) if prev30 else 0
    timeline = []
    for i in range(11, -1, -1):
        m = (now - timedelta(days=30 * i)).strftime("%b %Y")
        timeline.append({"month": m, "revenue": round(by_mon.get(m, 0), 2)})

    sources = [{"source": k, "amount": round(v, 2),
                "pct": round(v / total * 100, 1) if total else 0}
               for k, v in sorted(by_src.items(), key=lambda x: x[1], reverse=True)]

    return {
        "total_revenue":     round(total, 2),
        "current_30d":       round(cur30, 2),
        "previous_30d":      round(prev30, 2),
        "growth_rate":       growth,
        "revenue_by_source": sources,
        "revenue_timeline":  timeline,
        "timeline_labels":   [t["month"] for t in timeline],
        "timeline_values":   [t["revenue"] for t in timeline],
    }


def get_wallet_summary():
    total_balance = 0.0
    count = 0
    for doc in wallets_col().stream():
        d = doc.to_dict() or {}
        total_balance += float(d.get("balance", 0))
        count += 1
    return {
        "total_wallet_balance": round(total_balance, 2),
        "wallet_count":         count,
        "avg_balance":          round(total_balance / count, 2) if count else 0,
    }
