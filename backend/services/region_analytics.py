import logging
from collections import defaultdict
from core.firestore_client import users_col, wallet_transactions_col, ad_spend_logs_col

logger = logging.getLogger(__name__)


def get_region_stats():
    users_by_country   = defaultdict(int)
    verified_by_country = defaultdict(int)
    acct_by_country    = defaultdict(lambda: defaultdict(int))

    for doc in users_col().stream():
        d = doc.to_dict() or {}
        c = (d.get("country") or "Unknown").strip() or "Unknown"
        users_by_country[c] += 1
        acct_by_country[c][d.get("accountType", "personal")] += 1
        if d.get("isVerified"): verified_by_country[c] += 1

    rev_by_country = defaultdict(float)
    for doc in wallet_transactions_col().stream():
        d = doc.to_dict() or {}
        if float(d.get("amount", 0)) > 0:
            c = (d.get("country") or "Unknown").strip() or "Unknown"
            rev_by_country[c] += float(d.get("amount", 0))

    ads_by_country = defaultdict(float)
    for doc in ad_spend_logs_col().stream():
        d = doc.to_dict() or {}
        c = (d.get("country") or "Unknown").strip() or "Unknown"
        ads_by_country[c] += float(d.get("amount", 0))

    stats = []
    for c in set(list(users_by_country) + list(rev_by_country)):
        stats.append({
            "country":      c,
            "users":        users_by_country.get(c, 0),
            "revenue":      round(rev_by_country.get(c, 0), 2),
            "ads_revenue":  round(ads_by_country.get(c, 0), 2),
            "verified":     verified_by_country.get(c, 0),
            "account_types":dict(acct_by_country.get(c, {})),
        })

    stats.sort(key=lambda x: x["users"], reverse=True)
    return {
        "total_countries": len(stats),
        "country_stats":   stats,
        "top_by_users":    stats[:10],
        "top_by_revenue":  sorted(stats, key=lambda x: x["revenue"], reverse=True)[:10],
    }
