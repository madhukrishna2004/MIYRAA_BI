"""
ALL API routes — registered at /api/ prefix.
Frontend calls /api/dashboard/overview, /api/users/overview etc.

The cache fix is in core/cache.py — imported as 'cache' singleton.
Every route uses get_cached(key, fn, ttl) which never touches app.extensions.
"""
import time, os
from flask import Blueprint, jsonify, request, Response
from core.auth  import analytics_auth, get_activity_log
from core.cache import cache, get_cached
from core.firestore_client import get_db

from services.user_analytics      import get_user_overview, get_follower_stats, get_minor_stats
from services.revenue_analytics   import get_revenue_overview, get_wallet_summary
from services.ad_analytics        import get_ad_analytics
from services.engagement_analytics import get_content_stats, get_call_stats, get_emotion_stats
from services.safety_analytics    import get_safety_overview
from services.region_analytics    import get_region_stats

api = Blueprint("api", __name__)


def ok(data):
    return jsonify({"ok": True, "data": data})

def err(msg, code=400):
    return jsonify({"ok": False, "error": msg}), code


# ════════════════════════════════════════════════════════
#  HEALTH  (public)
# ════════════════════════════════════════════════════════
@api.route("/health")
def health():
    t0    = time.perf_counter()
    fs_ok = False
    try:
        get_db().collection("users").limit(1).get()
        fs_ok = True
    except Exception:
        pass
    lat = round((time.perf_counter() - t0) * 1000, 1)
    return jsonify({
        "status":    "healthy" if fs_ok else "degraded",
        "firestore": "connected" if fs_ok else "error",
        "latency_ms": lat,
        "project":   os.getenv("FIREBASE_PROJECT_ID", "miyraa-59c25"),
        "bypass_auth": os.getenv("BYPASS_AUTH", "true"),
    }), 200 if fs_ok else 503


# ════════════════════════════════════════════════════════
#  DASHBOARD
# ════════════════════════════════════════════════════════
def _build_overview():
    users   = get_user_overview()
    rev     = get_revenue_overview()
    ads     = get_ad_analytics()
    content = get_content_stats()
    follow  = get_follower_stats()
    safety  = get_safety_overview()
    wallet  = get_wallet_summary()
    return {
        "kpis": {
            "total_users":       users["total_users"],
            "dau":               users["dau"],
            "mau":               users["mau"],
            "dau_mau_ratio":     users["dau_mau_ratio"],
            "verified_accounts": users["verified_accounts"],
            "total_revenue":     rev["total_revenue"],
            "revenue_growth":    rev["growth_rate"],
            "total_posts":       content["posts"]["total"],
            "total_reels":       content["reels"]["total"],
            "total_likes":       content["likes"],
            "total_comments":    content["comments"],
            "total_follows":     follow["total_follows"],
            "active_campaigns":  ads["active"],
            "total_campaigns":   ads["total_campaigns"],
            "ad_impressions":    ads["total_impressions"],
            "ad_ctr":            ads["ctr"],
            "wallet_balance":    wallet["total_wallet_balance"],
            "blocked_users":     safety["users"]["blocked"],
            "suspended_users":   safety["users"]["suspended"],
            "minors":            safety["users"]["minors"],
        },
        "charts": {
            "user_growth":       users["user_growth"],
            "revenue_timeline":  rev["revenue_timeline"],
            "account_types":     {"labels": users["account_type_labels"],
                                  "counts": users["account_type_counts"]},
            "posts_trend":       content["posts"]["trend"],
            "revenue_by_source": rev["revenue_by_source"],
            "ad_timeline":       {"labels": ads["timeline_labels"],
                                  "values": ads["timeline_values"]},
        },
        "tables": {
            "top_creators":  follow["top_creators"][:10],
            "top_countries": users["top_countries"][:10],
            "top_campaigns": ads["campaigns"][:8],
        },
    }


@api.route("/dashboard/overview")
@analytics_auth
def dashboard_overview():
    return ok(get_cached("dash_overview", _build_overview, 180))


# ════════════════════════════════════════════════════════
#  USERS
# ════════════════════════════════════════════════════════
@api.route("/users/overview")
@analytics_auth
def users_overview():
    return ok(get_cached("users_overview", get_user_overview, 180))

@api.route("/users/followers")
@analytics_auth
def users_followers():
    return ok(get_cached("users_followers", get_follower_stats, 180))

@api.route("/users/minors")
@analytics_auth
def users_minors():
    return ok(get_cached("users_minors", get_minor_stats, 300))


# ════════════════════════════════════════════════════════
#  REVENUE
# ════════════════════════════════════════════════════════
@api.route("/revenue/overview")
@analytics_auth
def revenue_overview():
    return ok(get_cached("revenue_overview", get_revenue_overview, 180))

@api.route("/revenue/wallets")
@analytics_auth
def revenue_wallets():
    return ok(get_cached("revenue_wallets", get_wallet_summary, 300))


# ════════════════════════════════════════════════════════
#  ADS
# ════════════════════════════════════════════════════════
@api.route("/ads/analytics")
@analytics_auth
def ads_analytics():
    return ok(get_cached("ads_analytics", get_ad_analytics, 180))


# ════════════════════════════════════════════════════════
#  ENGAGEMENT
# ════════════════════════════════════════════════════════
@api.route("/engagement/content")
@analytics_auth
def engagement_content():
    return ok(get_cached("engagement_content", get_content_stats, 180))

@api.route("/engagement/calls")
@analytics_auth
def engagement_calls():
    return ok(get_cached("engagement_calls", get_call_stats, 120))

@api.route("/engagement/emotions")
@analytics_auth
def engagement_emotions():
    return ok(get_cached("engagement_emotions", get_emotion_stats, 120))


# ════════════════════════════════════════════════════════
#  SAFETY
# ════════════════════════════════════════════════════════
@api.route("/safety/overview")
@analytics_auth
def safety_overview():
    return ok(get_cached("safety_overview", get_safety_overview, 120))

@api.route("/safety/alerts")
@analytics_auth
def safety_alerts():
    def _alerts():
        d   = get_safety_overview()
        u   = d["users"]; c = d["content"]; bv = d["business_verification"]
        items = []
        if u["blocked"]              > 0: items.append({"level":"warn", "msg":f"{u['blocked']} blocked users",              "category":"users"})
        if u["suspended"]            > 0: items.append({"level":"warn", "msg":f"{u['suspended']} suspended users",            "category":"users"})
        if c["posts_pending_review"] > 0: items.append({"level":"info", "msg":f"{c['posts_pending_review']} posts need moderation","category":"content"})
        if bv["pending"]             > 0: items.append({"level":"info", "msg":f"{bv['pending']} business verifications pending","category":"business"})
        if u["minors"]               > 0: items.append({"level":"info", "msg":f"{u['minors']} minor accounts active",         "category":"users"})
        return {"alerts": items, "count": len(items)}
    return ok(get_cached("safety_alerts", _alerts, 60))


# ════════════════════════════════════════════════════════
#  REGIONS
# ════════════════════════════════════════════════════════
@api.route("/regions/stats")
@analytics_auth
def regions_stats():
    return ok(get_cached("regions_stats", get_region_stats, 300))


# ════════════════════════════════════════════════════════
#  REALTIME  (10s TTL — fast poll)
# ════════════════════════════════════════════════════════
@api.route("/realtime/metrics")
@analytics_auth
def realtime_metrics():
    from datetime import datetime, timedelta, timezone
    from core.firestore_client import users_col, calls_col, emotion_signals_col, posts_col
    def _rt():
        now    = datetime.now(timezone.utc)
        cut1h  = now - timedelta(hours=1)
        cut24h = now - timedelta(hours=24)
        active_24h = new_1h = emotions_1h = posts_1h = 0
        for doc in users_col().stream():
            d  = doc.to_dict() or {}
            la = d.get("lastActive") or d.get("updatedAt")
            ca = d.get("createdAt")
            def utc(ts):
                if ts is None: return None
                if hasattr(ts,"tzinfo") and ts.tzinfo is None: return ts.replace(tzinfo=timezone.utc)
                return ts
            if utc(la) and utc(la) >= cut24h: active_24h += 1
            if utc(ca) and utc(ca) >= cut1h:  new_1h     += 1
        live_calls = sum(1 for _ in calls_col().where("status","==","ongoing").stream())
        for doc in emotion_signals_col().stream():
            d  = doc.to_dict() or {}
            ca = d.get("createdAt")
            if ca:
                if hasattr(ca,"tzinfo") and ca.tzinfo is None: ca = ca.replace(tzinfo=timezone.utc)
                if ca >= cut1h: emotions_1h += 1
        for doc in posts_col().stream():
            d  = doc.to_dict() or {}
            ca = d.get("createdAt")
            if ca:
                if hasattr(ca,"tzinfo") and ca.tzinfo is None: ca = ca.replace(tzinfo=timezone.utc)
                if ca >= cut1h: posts_1h += 1
        return {"ts": now.isoformat(), "active_24h": active_24h,
                "new_users_1h": new_1h, "live_calls": live_calls,
                "emotions_1h": emotions_1h, "posts_1h": posts_1h}
    return ok(get_cached("realtime", _rt, 10))


# ════════════════════════════════════════════════════════
#  EXPORT
# ════════════════════════════════════════════════════════
def _export_response(rows, dataset, fmt):
    import csv, io
    if fmt == "excel":
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill
            wb = openpyxl.Workbook(); ws = wb.active; ws.title = dataset
            if rows:
                flat_rows = []
                for r in rows:
                    fr = {}
                    for k,v in r.items():
                        fr[k] = str(v) if isinstance(v,(dict,list)) else v
                    flat_rows.append(fr)
                cols = list(flat_rows[0].keys())
                for ci,c in enumerate(cols,1):
                    cell = ws.cell(row=1,column=ci,value=c)
                    cell.font = Font(bold=True,color="FFFFFF")
                    cell.fill = PatternFill("solid",fgColor="7C3AED")
                for ri,row in enumerate(flat_rows,2):
                    for ci,c in enumerate(cols,1):
                        ws.cell(row=ri,column=ci,value=row.get(c,""))
            buf = io.BytesIO(); wb.save(buf)
            return Response(buf.getvalue(),
                mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={"Content-Disposition":f'attachment;filename="miyraa_{dataset}.xlsx"'})
        except ImportError:
            pass  # fall through to csv
    # CSV
    if not rows: return Response(b"No data\n", mimetype="text/csv")
    def flat(r):
        out = {}
        for k,v in r.items():
            out[k] = str(v) if isinstance(v,(dict,list)) else v
        return out
    flat_rows = [flat(r) for r in rows]
    buf = io.StringIO()
    w   = csv.DictWriter(buf, fieldnames=list(flat_rows[0].keys()), extrasaction="ignore")
    w.writeheader(); w.writerows(flat_rows)
    return Response(buf.getvalue().encode(), mimetype="text/csv",
        headers={"Content-Disposition":f'attachment;filename="miyraa_{dataset}.csv"'})

@api.route("/export/<dataset>")
@analytics_auth
def export_data(dataset):
    fmt = request.args.get("format","csv").lower()
    DATASETS = {
        "users":     lambda: get_follower_stats()["top_creators"],
        "revenue":   lambda: get_revenue_overview()["revenue_by_source"],
        "campaigns": lambda: get_ad_analytics()["campaigns"],
        "regions":   lambda: get_region_stats()["country_stats"],
    }
    if dataset not in DATASETS:
        return err(f"Unknown dataset '{dataset}'. Choose: {', '.join(DATASETS)}", 404)
    return _export_response(DATASETS[dataset](), dataset, fmt)


# ════════════════════════════════════════════════════════
#  ADMIN
# ════════════════════════════════════════════════════════
@api.route("/admin/activity")
@analytics_auth
def admin_activity():
    return ok(get_activity_log())

@api.route("/admin/health")
@analytics_auth
def admin_health():
    t0    = time.perf_counter()
    fs_ok = False
    try:
        get_db().collection("users").limit(1).get()
        fs_ok = True
    except Exception:
        pass
    cache_ok = False
    try:
        cache.set("__ping__", 1, timeout=5)
        cache_ok = cache.get("__ping__") == 1
    except Exception:
        pass
    return ok({
        "firestore": {"status": "ok" if fs_ok else "error",
                      "latency_ms": round((time.perf_counter()-t0)*1000,1)},
        "cache":     {"status": "ok" if cache_ok else "error"},
        "api":       {"status": "ok"},
    })

@api.route("/admin/cache/clear", methods=["POST"])
@analytics_auth
def admin_cache_clear():
    try:
        cache.clear()
        return ok({"msg": "Cache cleared successfully"})
    except Exception as e:
        return err(str(e), 500)
