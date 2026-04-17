# Railway Deployment Guide

## 🚀 Deploy Flask App to Railway

Railway is one of the easiest platforms to deploy Flask applications. Here's how to make your helpdesk system public:

# Deploying This Flask App

This project is ready to deploy. The easiest permanent options are **Render** or **Railway**.

## 1) One-time local prep

From the project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python second.py
```

Confirm it runs at `http://127.0.0.1:5000`.

## 2) Push to GitHub

```powershell
git init
git add .
git commit -m "Initial deploy-ready helpdesk app"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

## 3) Deploy on Render (recommended)

1. Go to https://render.com and sign in.
2. Click **New +** → **Web Service**.
3. Connect your GitHub repository.
4. Use these settings:
   - **Runtime**: Python
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn second:app`
5. Add environment variables:
   - `SECRET_KEY` = a long random value
   - `FLASK_DEBUG` = `False`
   - `SESSION_COOKIE_SECURE` = `True`
6. Click **Create Web Service**.

Render will provide a public URL like `https://your-app.onrender.com`.

## 4) Deploy on Railway (alternative)

1. Go to https://railway.app and sign in.
2. Create **New Project** → **Deploy from GitHub Repo**.
3. Select this repository.
4. Set environment variables:
   - `SECRET_KEY`
   - `FLASK_DEBUG=False`
   - `SESSION_COOKIE_SECURE=True`
5. Railway automatically builds and assigns a public URL.

## 5) Important production notes

- Default admin account is created as `admin` (change the password immediately after first login).
- App uses `tickets.db` (SQLite). For larger production use, migrate to PostgreSQL.
- File uploads are saved in `uploads/`. Ensure your platform provides persistent disk if you need upload persistence.

## 6) Quick health check after deployment

1. Open your public URL.
2. Log in as admin.
3. Submit a test ticket.
4. Open the ticket and add a comment.
5. Verify report page loads.

If you want, the next step is adding PostgreSQL support so your data won’t be tied to local SQLite file storage.