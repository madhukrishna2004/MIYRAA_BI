# Miyraa BI — Frontend Deployment Guide

Backend is live ✅  →  `https://miyraa-bi.onrender.com/api/health`

---

## Step 1 — Update firebase-config.js

Before deploying the frontend, open `frontend/firebase-config.js` and set the
production backend URL:

```js
const API_BASE = 'https://miyraa-bi.onrender.com';   // ← your live backend
```

Save, commit and push:

```bash
git add frontend/firebase-config.js
git commit -m "chore: point frontend to production backend"
git push
```

---

## Step 2 — Deploy Frontend on Render (Static Site)

1. Go to **[render.com](https://render.com)** → click **New +** → **Static Site**

2. Connect the same GitHub repository you used for the backend

3. Fill in these settings exactly:

| Field | Value |
|-------|-------|
| **Name** | `miyraa-bi-frontend` |
| **Branch** | `main` |
| **Root Directory** | `frontend` |
| **Build Command** | *(leave completely empty)* |
| **Publish Directory** | `.` |

4. Click **Create Static Site**

5. Render will deploy in about 1–2 minutes.

Your frontend will be live at:
```
https://miyraa-bi-frontend.onrender.com
```

---

## Step 3 — Fix CORS on the Backend

Now that the frontend has a URL, tell the backend to allow it.

Go to Render → **miyraa-bi** (your backend service) → **Environment** → add:

| Key | Value |
|-----|-------|
| `ALLOWED_ORIGINS` | `https://miyraa-bi-frontend.onrender.com` |

Click **Save Changes** — Render will automatically redeploy the backend.

---

## Step 4 — Set Your Admin Password

If you haven't already, create your admin user and set the claim:

```bash
# Run this once locally from your backend/ folder
python admin_setup.py admin@miyraa.com
```

Then go to Firebase Console → Authentication and set a password for that user.

---

## ✅ What the User Opens (Entry Point)

The **only URL** you share with your team is the **login page**:

```
https://miyraa-bi-frontend.onrender.com/login.html
```

That's the starting point. After signing in with their admin email and password,
they land on the dashboard automatically.

**Do NOT share** the bare root URL `https://miyraa-bi-frontend.onrender.com/`
because it will show a directory listing, not the app. Always link to `/login.html`.

---

## What each URL is for

| URL | Purpose |
|-----|---------|
| `https://miyraa-bi-frontend.onrender.com/login.html` | **User entry point — share this** |
| `https://miyraa-bi-frontend.onrender.com/dashboard.html` | Main BI dashboard (auto-redirect after login) |
| `https://miyraa-bi.onrender.com/api/health` | Backend health check (internal use) |
| `https://miyraa-bi.onrender.com/api/dashboard/overview` | Raw API (requires token) |

---

## Bookmark for your team

> 🔗 **Miyraa BI Dashboard**
> `https://miyraa-bi-frontend.onrender.com/login.html`
>
> Sign in with your `@miyraa.com` admin account.

---

## Troubleshooting

**Login works but dashboard shows "Error loading"**
→ Check that `ALLOWED_ORIGINS` is set correctly on the backend.
→ Open browser DevTools → Console — look for a CORS error.
→ The exact frontend URL must match (no trailing slash).

**Frontend shows a blank page or file listing**
→ Make sure **Publish Directory** is set to `.` not `frontend` (since Root Directory
is already `frontend`, the publish dir is relative to it).

**Render free tier goes to sleep**
→ After 15 minutes of no traffic the service sleeps. First visit after sleep
takes ~30 seconds to wake up. Upgrade to Starter ($7/mo) for always-on.
Or ping the health endpoint every 10 minutes using a free service like
[cron-job.org](https://cron-job.org) to keep it awake:
`GET https://miyraa-bi.onrender.com/api/health`
