import logging
from datetime import datetime, timedelta, timezone
from collections import defaultdict
from core.firestore_client import ad_campaigns_col, ad_metrics_col, ad_spend_logs_col

logger = logging.getLogger(__name__)


def _utc(ts):
    if ts is None: return None
    if hasattr(ts, "tzinfo") and ts.tzinfo is None:
        return ts.replace(tzinfo=timezone.utc)
    return ts


def get_ad_analytics():
    now    = datetime.now(timezone.utc)
    total  = active = paused = ended = 0
    budget = spent  = 0.0
    campaigns = []

    for doc in ad_campaigns_col().stream():
        d = doc.to_dict() or {}
        total += 1
        st = (d.get("status") or "draft").lower()
        if st == "active": active += 1
        elif st == "paused": paused += 1
        elif st == "ended": ended  += 1
        b = float(d.get("totalBudget", 0))
        s = float(d.get("spent", 0))
        budget += b; spent += s
        campaigns.append({
            "id":          doc.id,
            "title":       d.get("title", "—"),
            "businessId":  d.get("businessId", ""),
            "status":      st,
            "dailyBudget": float(d.get("dailyBudget", 0)),
            "totalBudget": round(b, 2),
            "spent":       round(s, 2),
            "createdAt":   str(d.get("createdAt", "")),
        })

    total_impr = total_clicks = total_conv = 0
    for doc in ad_metrics_col().stream():
        d = doc.to_dict() or {}
        total_impr   += int(d.get("impressions", 0))
        total_clicks += int(d.get("clicks", 0))
        total_conv   += int(d.get("conversions", 0))

    by_mon = defaultdict(float)
    for doc in ad_spend_logs_col().stream():
        d  = doc.to_dict() or {}
        ca = _utc(d.get("createdAt"))
        if ca:
            by_mon[ca.strftime("%b %Y")] += float(d.get("amount", 0))

    timeline = []
    for i in range(11, -1, -1):
        m = (now - timedelta(days=30 * i)).strftime("%b %Y")
        timeline.append({"month": m, "spend": round(by_mon.get(m, 0), 2)})

    campaigns.sort(key=lambda x: x["spent"], reverse=True)

    return {
        "total_campaigns":   total,
        "active":            active,
        "paused":            paused,
        "ended":             ended,
        "total_budget":      round(budget, 2),
        "total_spent":       round(spent, 2),
        "budget_utilization":round(spent / budget * 100, 1) if budget else 0,
        "total_impressions": total_impr,
        "total_clicks":      total_clicks,
        "total_conversions": total_conv,
        "ctr":               round(total_clicks / total_impr * 100, 2) if total_impr else 0,
        "avg_cpc":           round(spent / total_clicks, 4) if total_clicks else 0,
        "roas":              round(total_conv / spent, 4) if spent else 0,
        "timeline_labels":   [t["month"] for t in timeline],
        "timeline_values":   [t["spend"] for t in timeline],
        "campaigns":         campaigns[:50],
    }
