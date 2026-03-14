"""
THE FIX — TypeError: 'Cache' object is not subscriptable

Root cause of the original bug:
    cache = Cache(app)
    app.extensions["cache"] = cache   ← overwrites flask-caching's own
                                        internal {Cache: backend} dict

Fix: use Cache() singleton + init_app() — never touch app.extensions["cache"]
"""
from flask_caching import Cache

# Module-level singleton shared by all route files
cache = Cache()


def init_cache(app):
    app.config.setdefault("CACHE_TYPE", "SimpleCache")
    app.config.setdefault("CACHE_DEFAULT_TIMEOUT", 180)
    cache.init_app(app)          # flask-caching registers itself internally


def get_cached(key: str, fn, ttl: int = 180):
    """Return cached value or compute + store it. Never raises."""
    try:
        hit = cache.get(key)
        if hit is not None:
            return hit
        data = fn()
        cache.set(key, data, timeout=ttl)
        return data
    except Exception:
        # Cache failure must never break an API response
        return fn()
