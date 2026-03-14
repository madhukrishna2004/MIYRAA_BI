import logging
from datetime import datetime, timedelta, timezone
from collections import defaultdict
from core.firestore_client import (posts_col, comments_col, likes_col, reels_col,
                                    stories_col, calls_col, emotion_signals_col)

logger = logging.getLogger(__name__)


def _utc(ts):
    if ts is None: return None
    if hasattr(ts, "tzinfo") and ts.tzinfo is None:
        return ts.replace(tzinfo=timezone.utc)
    return ts


def get_content_stats():
    now   = datetime.now(timezone.utc)
    cut30 = now - timedelta(days=30)

    posts_total = posts_approved = posts_deleted = posts_30d = 0
    total_likes = total_comments = total_shares = 0
    media_types = defaultdict(int)
    by_mon_posts = defaultdict(int)

    for doc in posts_col().stream():
        d = doc.to_dict() or {}
        posts_total += 1
        if d.get("isApproved"):  posts_approved += 1
        if d.get("isDeleted"):   posts_deleted  += 1
        total_likes    += int(d.get("likesCount", 0))
        total_comments += int(d.get("commentsCount", 0))
        total_shares   += int(d.get("sharesCount", 0))
        media_types[d.get("mediaType") or "unknown"] += 1
        ca = _utc(d.get("createdAt"))
        if ca:
            if ca >= cut30: posts_30d += 1
            by_mon_posts[ca.strftime("%b %Y")] += 1

    reels_total = reels_sponsored = total_views = total_reel_likes = 0
    for doc in reels_col().stream():
        d = doc.to_dict() or {}
        reels_total += 1
        if d.get("isSponsored"): reels_sponsored += 1
        total_views      += int(d.get("viewsCount", 0))
        total_reel_likes += int(d.get("likesCount", 0))

    stories_total = stories_active = 0
    for doc in stories_col().stream():
        d   = doc.to_dict() or {}
        stories_total += 1
        exp = _utc(d.get("expiresAt"))
        if exp and exp > now: stories_active += 1

    posts_trend = []
    for i in range(11, -1, -1):
        m = (now - timedelta(days=30 * i)).strftime("%b %Y")
        posts_trend.append({"month": m, "posts": by_mon_posts.get(m, 0)})

    likes_count    = len(list(likes_col().stream()))
    comments_count = len(list(comments_col().stream()))

    return {
        "posts": {
            "total":         posts_total,
            "approved":      posts_approved,
            "deleted":       posts_deleted,
            "new_30d":       posts_30d,
            "approval_rate": round(posts_approved / posts_total * 100, 1) if posts_total else 0,
            "total_likes":   total_likes,
            "total_comments":total_comments,
            "total_shares":  total_shares,
            "media_types":   dict(media_types),
            "trend":         posts_trend,
        },
        "reels": {
            "total":       reels_total,
            "sponsored":   reels_sponsored,
            "total_views": total_views,
            "total_likes": total_reel_likes,
            "avg_views":   round(total_views / reels_total, 1) if reels_total else 0,
        },
        "stories": {"total": stories_total, "active": stories_active},
        "likes":            likes_count,
        "comments":         comments_count,
        "total_engagement": total_likes + total_comments + total_shares,
    }


def get_call_stats():
    total = video = audio = missed = completed = ongoing = 0
    durations = []
    for doc in calls_col().stream():
        d  = doc.to_dict() or {}
        total += 1
        if d.get("callType") == "video": video += 1
        else: audio += 1
        st = d.get("status", "")
        if st == "completed": completed += 1
        elif st == "missed":  missed    += 1
        elif st == "ongoing": ongoing   += 1
        start = _utc(d.get("startedAt"))
        end   = _utc(d.get("endedAt"))
        if start and end:
            sec = (end - start).total_seconds()
            if sec > 0: durations.append(sec)
    avg_dur = round(sum(durations) / len(durations), 1) if durations else 0
    return {
        "total": total, "video": video, "audio": audio,
        "completed": completed, "missed": missed, "ongoing": ongoing,
        "avg_duration_seconds": avg_dur,
        "completion_rate": round(completed / total * 100, 1) if total else 0,
    }


def get_emotion_stats():
    counts = defaultdict(int)
    for doc in emotion_signals_col().stream():
        d = doc.to_dict() or {}
        counts[d.get("emotion") or "unknown"] += 1
    total = sum(counts.values())
    return {
        "total_signals": total,
        "by_emotion":    [{"emotion": e, "count": c,
                           "pct": round(c / total * 100, 1) if total else 0}
                          for e, c in sorted(counts.items(), key=lambda x: x[1], reverse=True)],
        "labels":        list(counts.keys()),
        "values":        list(counts.values()),
    }
