"""
Miyraa BI — Production Backend
Fix applied: TypeError: 'Cache' object is not subscriptable
  Old code: app.extensions["cache"] = cache  ← WRONG, breaks flask-caching
  Fix:      cache.init_app(app)              ← correct, in core/cache.py
"""
import os, sys, logging, time
sys.path.insert(0, os.path.dirname(__file__))

from flask import Flask, jsonify, g, request
from flask_cors import CORS

from core.cache          import init_cache         # THE FIX
from core.firestore_client import init_firestore
from api.routes          import api


def create_app():
    app = Flask(__name__)

    # ── Config from .env ───────────────────────────────
    app.config["SECRET_KEY"]            = os.getenv("SECRET_KEY", "miyraa-bi-dev-secret")
    app.config["CACHE_TYPE"]            = os.getenv("CACHE_TYPE", "SimpleCache")
    app.config["CACHE_DEFAULT_TIMEOUT"] = int(os.getenv("CACHE_TIMEOUT", "180"))

    # propagate BYPASS_AUTH so core/auth.py reads it at import time
    bypass = os.getenv("BYPASS_AUTH", "true")
    os.environ["BYPASS_AUTH"] = bypass

    # ── CORS ───────────────────────────────────────────
    CORS(app, resources={r"/api/*": {"origins": "*"},
                          r"/health": {"origins": "*"}})

    # ── Cache (FIXED) ──────────────────────────────────
    init_cache(app)

    # ── Firestore ──────────────────────────────────────
    try:
        init_firestore()
        app.logger.info("Firestore connected ✓")
    except Exception as e:
        app.logger.warning(f"Firestore init deferred: {e}")

    # ── Structured request logging ─────────────────────
    logging.basicConfig(
        level=logging.INFO,
        format='{"ts":"%(asctime)s","level":"%(levelname)s","msg":"%(message)s"}',
        datefmt="%Y-%m-%dT%H:%M:%S"
    )

    @app.before_request
    def _start(): g._t0 = time.perf_counter()

    @app.after_request
    def _log(resp):
        dur = round((time.perf_counter() - getattr(g, "_t0", time.perf_counter())) * 1000, 1)
        resp.headers["X-Response-Time"] = f"{dur}ms"
        app.logger.info(f"{request.method} {request.path} → {resp.status_code} [{dur}ms]")
        return resp

    # ── Blueprints — all at /api/ ──────────────────────
    app.register_blueprint(api, url_prefix="/api")

    # ── Error handlers ─────────────────────────────────
    @app.errorhandler(404)
    def e404(e): return jsonify({"error": "Not found", "path": request.path}), 404
    @app.errorhandler(500)
    def e500(e): return jsonify({"error": "Internal server error"}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(
        host  = "0.0.0.0",
        port  = int(os.getenv("PORT", 5000)),
        debug = False,
    )
