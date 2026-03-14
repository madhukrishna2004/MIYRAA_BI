import os, logging, time
from functools import wraps
from flask import request, jsonify, g
from firebase_admin import auth

logger      = logging.getLogger(__name__)
BYPASS_AUTH = os.getenv("BYPASS_AUTH", "true").lower() == "true"

_activity_log: list = []

def _log_activity(uid, path, method):
    _activity_log.append({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                           "uid": uid, "path": path, "method": method})
    if len(_activity_log) > 500:
        _activity_log.pop(0)

def get_activity_log():
    return list(reversed(_activity_log))


def analytics_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if BYPASS_AUTH:
            g.uid = "dev-admin"; g.admin = True
            _log_activity("dev-admin", request.path, request.method)
            return f(*args, **kwargs)

        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return jsonify({"error": "Missing Authorization header"}), 401
        token = header.split("Bearer ", 1)[1].strip()
        try:
            decoded = auth.verify_id_token(token)
            g.uid   = decoded["uid"]
            g.admin = decoded.get("admin", False) or decoded.get("role") == "admin"
        except auth.ExpiredIdTokenError:
            return jsonify({"error": "Token expired"}), 401
        except Exception as e:
            logger.warning(f"Auth failed: {e}")
            return jsonify({"error": "Invalid token"}), 401

        if not g.admin:
            return jsonify({"error": "Admin access required"}), 403

        _log_activity(g.uid, request.path, request.method)
        return f(*args, **kwargs)
    return decorated
