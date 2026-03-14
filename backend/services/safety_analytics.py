import logging
from collections import defaultdict
from core.firestore_client import (users_col, business_verif_col, user_badges_col,
                                    user_safety_col, posts_col)

logger = logging.getLogger(__name__)


def get_safety_overview():
    total = blocked = suspended = minors = 0
    for doc in users_col().stream():
        d = doc.to_dict() or {}
        total += 1
        if d.get("isBlocked"):   blocked   += 1
        if d.get("isSuspended"): suspended += 1
        if d.get("isMinor"):     minors    += 1

    posts_pending = posts_deleted = 0
    for doc in posts_col().stream():
        d = doc.to_dict() or {}
        if not d.get("isApproved", True) and not d.get("isDeleted"):
            posts_pending += 1
        if d.get("isDeleted"): posts_deleted += 1

    block_sexual = block_violence = block_self_harm = 0
    for doc in user_safety_col().stream():
        d = doc.to_dict() or {}
        if d.get("blockSexual"):   block_sexual   += 1
        if d.get("blockViolence"): block_violence += 1
        if d.get("blockSelfHarm"): block_self_harm += 1

    bv_total = bv_approved = bv_pending = bv_rejected = 0
    for doc in business_verif_col().stream():
        d  = doc.to_dict() or {}
        bv_total += 1
        st = d.get("status", "pending")
        if st == "approved":   bv_approved += 1
        elif st == "pending":  bv_pending  += 1
        else:                  bv_rejected += 1

    badge_counts = defaultdict(int)
    for doc in user_badges_col().stream():
        d = doc.to_dict() or {}
        badge_counts[d.get("badgeType") or "unknown"] += 1

    return {
        "users": {
            "total":       total,
            "blocked":     blocked,
            "suspended":   suspended,
            "minors":      minors,
            "block_rate":  round(blocked   / total * 100, 2) if total else 0,
            "suspend_rate":round(suspended / total * 100, 2) if total else 0,
        },
        "content": {
            "posts_pending_review": posts_pending,
            "posts_deleted":        posts_deleted,
        },
        "safety_settings": {
            "block_sexual":   block_sexual,
            "block_violence": block_violence,
            "block_self_harm":block_self_harm,
        },
        "business_verification": {
            "total":        bv_total,
            "approved":     bv_approved,
            "pending":      bv_pending,
            "rejected":     bv_rejected,
            "approval_rate":round(bv_approved / bv_total * 100, 1) if bv_total else 0,
        },
        "badges": dict(badge_counts),
    }
