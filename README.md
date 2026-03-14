# PDF Studio — Web Version

## Deploy to Railway (free, 5 minutes)

### Step 1 — Create a free Railway account
Go to https://railway.app and sign up with GitHub or email.

### Step 2 — Install Railway CLI (optional but easiest)
Or just use the website dashboard — no CLI needed.

### Step 3 — Deploy via Railway Dashboard

1. Go to https://railway.app/new
2. Click **"Deploy from GitHub repo"** — OR — click **"Empty project"**
3. If using Empty project:
   - Click **"+ Add a service"** → **"GitHub Repo"**
   - Upload this folder as a GitHub repo (see Step 3b below)

### Step 3b — Push to GitHub (one time)

Install Git if you don't have it: https://git-scm.com

Open terminal in the `pdfstudio_web` folder:

```bash
git init
git add .
git commit -m "PDF Studio initial deploy"
```

Go to https://github.com/new → create a new repo (call it `pdfstudio`)
Then run:

```bash
git remote add origin https://github.com/YOUR_USERNAME/pdfstudio.git
git push -u origin main
```

### Step 4 — Connect to Railway

1. In Railway dashboard → New Project → Deploy from GitHub repo
2. Select your `pdfstudio` repo
3. Railway auto-detects Python and deploys
4. Click **"Generate Domain"** to get your public URL

### Step 5 — Done!

Your app will be live at something like:
`https://pdfstudio-production.up.railway.app`

Share this URL with anyone who needs access.

---

## Alternative: Deploy to Render.com (also free)

1. Go to https://render.com → New → Web Service
2. Connect your GitHub repo
3. Settings:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --timeout 120`
4. Click Deploy

---

## Run locally (same as before)

```bash
pip install -r requirements.txt
python app.py
```
Open: http://localhost:5050

---

## Important notes

- Uploaded files are stored in the `data/uploads/` folder on the server
- Library data is stored in `data/library.json`
- On Railway free tier, data persists as long as the service is running
- For permanent storage, add a Railway Volume (Settings → Volumes → Mount at `/app/data`)

