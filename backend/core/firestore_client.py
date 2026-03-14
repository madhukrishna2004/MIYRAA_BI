import os, logging
import firebase_admin
from firebase_admin import credentials, firestore

logger = logging.getLogger(__name__)
_db = None


def init_firestore():
    global _db
    if _db:
        return _db
    cred_path  = os.getenv("FIREBASE_CREDENTIALS_PATH", "serviceAccountKey.json")
    project_id = os.getenv("FIREBASE_PROJECT_ID", "miyraa-59c25")
    if not firebase_admin._apps:
        if os.path.exists(cred_path):
            cred = credentials.Certificate(cred_path)
            firebase_admin.initialize_app(cred, {"projectId": project_id})
            logger.info(f"Firebase initialised from {cred_path}")
        else:
            firebase_admin.initialize_app(options={"projectId": project_id})
            logger.warning(f"No service account found at {cred_path}, using ADC")
    _db = firestore.client()
    return _db


def get_db():
    global _db
    if not _db:
        _db = init_firestore()
    return _db


# ── Collection references (exact names matching schema) ──────────────────────
def col(name):                   return get_db().collection(name)

# Core users
users_col                = lambda: col("users")
usernames_col            = lambda: col("usernames")
user_badges_col          = lambda: col("userBadges")
user_settings_col        = lambda: col("userSettings")
user_safety_col          = lambda: col("userSafety")
parent_links_col         = lambda: col("parentLinks")

# Social graph
follows_col              = lambda: col("follows")
follow_requests_col      = lambda: col("followRequests")
blocks_col               = lambda: col("blocks")

# Content
posts_col                = lambda: col("posts")
comments_col             = lambda: col("comments")
likes_col                = lambda: col("likes")
reels_col                = lambda: col("reels")
stories_col              = lambda: col("stories")
explore_items_col        = lambda: col("exploreItems")

# Chat
conversations_col        = lambda: col("conversations")
messages_col             = lambda: col("messages")

# Calls
calls_col                = lambda: col("calls")
call_signals_col         = lambda: col("callSignals")

# Emotions
emotion_signals_col      = lambda: col("emotionSignals")

# Business & Ads
business_profiles_col    = lambda: col("businessProfiles")
business_verif_col       = lambda: col("businessVerifications")
ad_campaigns_col         = lambda: col("adCampaigns")
ad_metrics_col           = lambda: col("adMetrics")
ad_spend_logs_col        = lambda: col("adSpendLogs")

# Wallet
wallets_col              = lambda: col("wallets")
wallet_transactions_col  = lambda: col("walletTransactions")
