# Miyraa BI Dashboard

Internal business intelligence platform for the Miyraa social platform. Real-time analytics powered by Firebase Firestore, Flask backend, and a warm-themed frontend.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11 · Flask 3.0 · Flask-Caching · Flask-CORS |
| Database | Google Firestore (miyraa-59c25) |
| Auth | Firebase Admin SDK · Firebase Auth (ID tokens) |
| Frontend | HTML5 · Vanilla JS · Chart.js 4.4 · Inter + Outfit fonts |
| Deploy | Render (backend) · Render Static Site (frontend) |

---

## Project Structure

```
miyraa-v3/
├── backend/
│   ├── app.py                    # Flask app factory
│   ├── requirements.txt
│   ├── gunicorn_config.py
│   ├── .env                      # Local dev only — never commit secrets
│   ├── serviceAccountKey.json    # ← NEVER commit this
│   ├── core/
│   │   ├── cache.py              # Flask-Caching singleton (cache bug fix)
│   │   ├── auth.py               # Firebase token verification
│   │   └── firestore_client.py   # Firestore collection refs
│   ├── api/
│   │   └── routes.py             # All API endpoints at /api/*
│   └── services/
│       ├── user_analytics.py
│       ├── revenue_analytics.py
│       ├── ad_analytics.py
│       ├── engagement_analytics.py
│       ├── safety_analytics.py
│       └── region_analytics.py
└── frontend/
    ├── firebase-config.js        # Firebase web config + API_BASE
    ├── js/app.js                 # Shared JS: auth, fetch, charts, export
    ├── shared.css
    ├── login.html
    ├── dashboard.html
    ├── users.html
    ├── content.html
    ├── engagement.html
    ├── regions.html
    ├── revenue.html
    ├── ads.html
    ├── wallets.html
    └── safety.html
```

---

## API Endpoints

All endpoints require `Authorization: Bearer <firebase_id_token>` with `admin: true` claim.

```
GET  /api/health                  — Public health check
GET  /api/dashboard/overview      — Full BI overview (KPIs + charts + tables)
GET  /api/users/overview          — User growth, DAU/MAU, account types
GET  /api/users/followers         — Top creators, follow graph stats
GET  /api/users/minors            — Minor accounts + parent links
GET  /api/revenue/overview        — Revenue timeline + source breakdown
GET  /api/revenue/wallets         — Wallet balances
GET  /api/ads/analytics           — Campaigns, CTR, CPC, ROAS
GET  /api/engagement/content      — Posts, reels, stories stats
GET  /api/engagement/calls        — Call volume + duration
GET  /api/engagement/emotions     — Emotion signal distribution
GET  /api/safety/overview         — Blocked, suspended, moderation
GET  /api/safety/alerts           — Active items needing attention
GET  /api/regions/stats           — Users + revenue by country
GET  /api/realtime/metrics        — Live metrics (10s TTL)
GET  /api/export/<dataset>        — CSV or Excel download
POST /api/admin/cache/clear       — Bust all cached responses
GET  /api/admin/activity          — Last 500 admin actions
GET  /api/admin/health            — Firestore + cache status
```

---

## Local Development Setup

### Prerequisites
- Python 3.11+
- A Firebase project (`miyraa-59c25`)
- `serviceAccountKey.json` from Firebase Console

### 1. Clone the repo

```bash
git clone https://github.com/YOUR_USERNAME/miyraa-bi.git
cd miyraa-bi
```

### 2. Get your Firebase service account key

1. Go to [Firebase Console](https://console.firebase.google.com)
2. Select **miyraa-59c25** → Project Settings → **Service accounts**
3. Click **Generate new private key** → download JSON
4. Rename it `serviceAccountKey.json` and place it in `backend/`

> ⚠️ This file contains secrets. It is in `.gitignore` and must **never** be committed.

### 3. Set up the backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Create `backend/.env`:
```env
FIREBASE_PROJECT_ID=miyraa-59c25
FIREBASE_CREDENTIALS_PATH=serviceAccountKey.json
BYPASS_AUTH=true
PORT=5000
```

### 4. Create your admin user

In Firebase Console → Authentication → Add user (e.g. `admin@miyraa.com`).

Then set the admin custom claim:
```bash
cd backend
python admin_setup.py admin@miyraa.com
```

The user must sign out and back in for the new token to take effect.

### 5. Start the backend

```bash
cd backend
python app.py
# Running on http://localhost:5000
```

Verify: open `http://localhost:5000/api/health` — you should see `"status": "healthy"`.

### 6. Configure the frontend

Edit `frontend/firebase-config.js`:
```js
const FIREBASE_CONFIG = {
  apiKey:            "YOUR_API_KEY",
  authDomain:        "miyraa-59c25.firebaseapp.com",
  projectId:         "miyraa-59c25",
  storageBucket:     "miyraa-59c25.firebasestorage.app",
  messagingSenderId: "813233038080",
  appId:             "YOUR_APP_ID"
};

// For local dev — bare server URL, no /api suffix
const API_BASE = 'http://localhost:5000';
```

### 7. Start the frontend

```bash
cd frontend
python -m http.server 8080
# Open http://localhost:8080/login.html
```

---

## GitHub Setup

### .gitignore

Create `backend/.gitignore`:
```
serviceAccountKey.json
serviceAccountKey.json.*
.env
__pycache__/
*.pyc
venv/
.venv/
*.egg-info/
dist/
```

### Push to GitHub

```bash
git init
git add .
git commit -m "feat: Miyraa BI dashboard initial commit"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/miyraa-bi.git
git push -u origin main
```

> Double-check `serviceAccountKey.json` is NOT included before pushing:
> ```bash
> git status
> ```

---

## Deploy to Render

The backend (Flask API) and frontend (static HTML) are deployed as two separate Render services.

---

### Part 1 — Deploy the Backend (Web Service)

#### Step 1 — Create a new Web Service

1. Go to [render.com](https://render.com) → **New** → **Web Service**
2. Connect your GitHub repo
3. Set the **Root Directory** to `backend`

#### Step 2 — Configure the service

| Setting | Value |
|---------|-------|
| **Name** | `miyraa-bi-api` |
| **Region** | Your closest region |
| **Branch** | `main` |
| **Root Directory** | `backend` |
| **Runtime** | `Python 3` |
| **Build Command** | `pip install -r requirements.txt` |
| **Start Command** | `gunicorn -c gunicorn_config.py app:app` |
| **Instance Type** | Starter ($7/mo) or free tier |

#### Step 3 — Add environment variables

In Render dashboard → **Environment** tab, add:

| Key | Value |
|-----|-------|
| `FIREBASE_PROJECT_ID` | `miyraa-59c25` |
| `BYPASS_AUTH` | `false` |
| `FLASK_ENV` | `production` |
| `SECRET_KEY` | `generate-a-random-32-char-string` |

#### Step 4 — Add the service account key as a Secret File

Since `serviceAccountKey.json` can't be committed to GitHub, use Render's **Secret Files**:

1. In Render dashboard → **Environment** → **Secret Files**
2. Click **Add Secret File**
3. **Filename**: `serviceAccountKey.json`
4. **Contents**: paste the entire contents of your `serviceAccountKey.json`
5. Add the environment variable:

| Key | Value |
|-----|-------|
| `FIREBASE_CREDENTIALS_PATH` | `/etc/secrets/serviceAccountKey.json` |

#### Step 5 — Deploy

Click **Create Web Service**. Render will build and deploy automatically.

Your backend URL will be: `https://miyraa-bi-api.onrender.com`

Verify: `https://miyraa-bi-api.onrender.com/api/health`

---

### Part 2 — Deploy the Frontend (Static Site)

#### Step 1 — Update API_BASE for production

Before deploying, update `frontend/firebase-config.js`:
```js
const API_BASE = 'https://miyraa-bi-api.onrender.com';  // ← your Render backend URL
```

Commit and push:
```bash
git add frontend/firebase-config.js
git commit -m "chore: set production API_BASE"
git push
```

#### Step 2 — Create a Static Site on Render

1. Go to Render → **New** → **Static Site**
2. Connect the same GitHub repo

#### Step 3 — Configure the static site

| Setting | Value |
|---------|-------|
| **Name** | `miyraa-bi-frontend` |
| **Root Directory** | `frontend` |
| **Build Command** | *(leave empty)* |
| **Publish Directory** | `frontend` |

#### Step 4 — Deploy

Click **Create Static Site**.

Your frontend URL will be: `https://miyraa-bi-frontend.onrender.com`

---

### Part 3 — Fix CORS for Production

Once both services are deployed, update the backend's CORS setting.

In Render → **miyraa-bi-api** → **Environment**, add:

| Key | Value |
|-----|-------|
| `ALLOWED_ORIGINS` | `https://miyraa-bi-frontend.onrender.com` |

Then redeploy the backend (Render does this automatically on env var changes).

---

## Environment Variables Reference

### Backend

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `FIREBASE_PROJECT_ID` | ✅ | `miyraa-59c25` | Firebase project ID |
| `FIREBASE_CREDENTIALS_PATH` | ✅ | `serviceAccountKey.json` | Path to service account JSON |
| `BYPASS_AUTH` | — | `true` | Set `false` in production |
| `FLASK_ENV` | — | `development` | Set `production` on Render |
| `SECRET_KEY` | ✅ prod | auto | Flask secret key |
| `ALLOWED_ORIGINS` | — | `*` | Comma-separated CORS origins |
| `CACHE_TYPE` | — | `SimpleCache` | Cache backend |
| `CACHE_TIMEOUT` | — | `180` | Cache TTL in seconds |
| `PORT` | — | `5000` | Server port |

---

## Updating the Deployment

Every `git push` to `main` triggers an automatic redeploy on Render for both services.

```bash
# Make changes, then:
git add .
git commit -m "feat: your change description"
git push
# Render auto-deploys within ~2 minutes
```

---

## Troubleshooting

**Dashboard shows "Error loading — check backend"**
- Check `https://YOUR-BACKEND.onrender.com/api/health`
- Verify `FIREBASE_CREDENTIALS_PATH` points to the secret file
- Check Render logs: Dashboard → miyraa-bi-api → **Logs**

**401 Unauthorized on all API calls**
- Make sure `BYPASS_AUTH=false` in production
- Run `python admin_setup.py admin@miyraa.com` again
- User must sign out and back in after the admin claim is set

**CORS errors in browser console**
- Set `ALLOWED_ORIGINS` to your exact frontend URL (no trailing slash)
- Redeploy the backend after changing env vars

**Render free tier spins down after inactivity**
- Upgrade to Starter ($7/mo) for always-on service
- Or use Render's **Cron Job** to ping `/api/health` every 10 minutes

---

## License

Internal tool — Miyraa team use only. Not for public distribution.
