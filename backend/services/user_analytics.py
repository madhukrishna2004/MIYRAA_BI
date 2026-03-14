import logging
from datetime import datetime, timedelta, timezone
from collections import defaultdict
from core.firestore_client import (users_col, follows_col, follow_requests_col,
                                    blocks_col, parent_links_col, user_badges_col)

logger = logging.getLogger(__name__)
ACCOUNT_TYPES = ["personal", "creator", "business", "brand", "organization", "government"]


def _utc(ts):
    if ts is None: return None
    if hasattr(ts, "tzinfo") and ts.tzinfo is None:
        return ts.replace(tzinfo=timezone.utc)
    return ts


def get_user_overview():
    now     = datetime.now(timezone.utc)
    dau_cut = now - timedelta(days=1)
    mau_cut = now - timedelta(days=30)
    total = dau = mau = verified = minors = blocked = suspended = 0
    type_counts    = defaultdict(int)
    country_counts = defaultdict(int)
    monthly_new    = defaultdict(int)

    for doc in users_col().stream():
        d = doc.to_dict() or {}
        total += 1
        type_counts[d.get("accountType", "personal")] += 1
        country_counts[d.get("country") or "Unknown"] += 1

        la = _utc(d.get("lastActive") or d.get("updatedAt"))
        if la:
            if la >= dau_cut: dau += 1
            if la >= mau_cut: mau += 1

        if d.get("isVerified"): verified += 1
        if d.get("isMinor"):    minors   += 1
        if d.get("isBlocked"):  blocked  += 1
        if d.get("isSuspended"):suspended += 1

        ca = _utc(d.get("createdAt"))
        if ca: monthly_new[ca.strftime("%b %Y")] += 1

    growth = []
    cumul  = 0
    for i in range(11, -1, -1):
        m     = (now - timedelta(days=30 * i)).strftime("%b %Y")
        cumul += monthly_new.get(m, 0)
        growth.append({"month": m, "new_users": monthly_new.get(m, 0), "cumulative": cumul})

    return {
        "total_users":          total,
        "dau":                  dau,
        "mau":                  mau,
        "dau_mau_ratio":        round(dau / mau * 100, 1) if mau else 0,
        "verified_accounts":    verified,
        "minors":               minors,
        "blocked":              blocked,
        "suspended":            suspended,
        "account_type_labels":  ACCOUNT_TYPES,
        "account_type_counts":  [type_counts.get(t, 0) for t in ACCOUNT_TYPES],
        "account_type_distribution": {t: type_counts.get(t, 0) for t in ACCOUNT_TYPES},
        "top_countries":        sorted(country_counts.items(), key=lambda x: x[1], reverse=True)[:15],
        "user_growth":          growth,
    }


def get_follower_stats():
    top = []
    total_followers = 0
    for doc in users_col().stream():
        d  = doc.to_dict() or {}
        fc = int(d.get("followersCount", 0))
        total_followers += fc
        top.append({
            "uid":           doc.id,
            "username":      d.get("username", "—"),
            "displayName":   d.get("displayName", ""),
            "followersCount":fc,
            "followingCount":int(d.get("followingCount", 0)),
            "postsCount":    int(d.get("postsCount", 0)),
            "accountType":   d.get("accountType", "personal"),
            "isVerified":    d.get("isVerified", False),
            "isBlocked":     d.get("isBlocked", False),
            "isSuspended":   d.get("isSuspended", False),
            "isMinor":       d.get("isMinor", False),
        })
    top.sort(key=lambda x: x["followersCount"], reverse=True)
    total_users = len(top)
    return {
        "total_followers":       total_followers,
        "avg_followers":         round(total_followers / total_users, 1) if total_users else 0,
        "top_creators":          top[:20],
        "total_follows":         len(list(follows_col().stream())),
        "pending_follow_requests":len(list(follow_requests_col().where("status", "==", "pending").stream())),
        "total_blocks":          len(list(blocks_col().stream())),
    }


def get_minor_stats():
    total = minors = 0
    for doc in users_col().stream():
        d = doc.to_dict() or {}
        total  += 1
        if d.get("isMinor"): minors += 1
    links = list(parent_links_col().stream())
    return {
        "total_minors":  minors,
        "parent_links":  len(links),
        "minor_pct":     round(minors / total * 100, 1) if total else 0,
    }
