# Seat Lock

A ticket-booking app built to stay correct when many people try to grab the same seats at the same time.

**Live demo:** _add your Vercel link here_ · **API docs:** _your Render link_/docs

## What it does

- Browse events, pick seats on a seat map, and hold them for 5 minutes while you pay
- Two people clicking the same seat at the same instant: exactly one gets it (Postgres row locks with `FOR UPDATE SKIP LOCKED`, all-or-nothing holds)
- Payments are idempotent: retrying "Pay" with the same `Idempotency-Key` never charges twice
- Emails (welcome + booking confirmation) go through a **transactional outbox**, so a confirmed booking always gets its email, with retries
- Background workers release expired holds and bookings
- Organizers create events and generate seat grids; JWT auth with access + refresh tokens and roles
- Anyone can apply to become an organizer; an admin reviews the details and approves or rejects, and the applicant is emailed either way

**Stack:** FastAPI · SQLAlchemy 2 (async) · PostgreSQL · Alembic · React + TypeScript + Vite · Brevo (email) · Docker · pytest

Payments use a built-in **mock gateway** (the "Pay" page lets you choose success or failure), so the demo never takes real money.

---

## Run it locally

You need Docker Desktop, Python 3.12 and Node 20+.

**1. Start Postgres, Redis and Mailpit** (from the project root, with Docker Desktop running)
```powershell
copy .env.example .env      # first time only, then edit the passwords
docker compose up -d
```
Mailpit catches every email the app sends. Read them at http://localhost:8025.

Keep `DATABASE_URL` in `.env` pointing at `localhost:5435`. The Neon URL belongs only in Render's settings (see Deploy).

**Optional: send real emails locally.** Only signing up (welcome email) and booking (confirmation) send email; logging in doesn't. To deliver them to a real inbox instead of Mailpit, set these in `.env` and restart the backend:
```
EMAIL_BACKEND=brevo
BREVO_API_KEY=xkeysib-...
EMAIL_FROM=Seat Lock <the-email-you-verified-in-brevo>
```
Use real addresses when testing this way, because bounces from made-up ones count against your Brevo account. With Gmail you can make many test accounts from one inbox: `you+test1@gmail.com`, `you+test2@gmail.com`, ….

**2. Start the backend** (new terminal)
```powershell
cd backend
python -m venv .venv                  # first time only
.venv\Scripts\activate
pip install -r requirements-dev.txt   # first time only
alembic upgrade head                  # create/update the tables
python -m scripts.seed                # 10 demo events (resets events, keeps users)
uvicorn app.main:app --reload
```
API: http://localhost:8000 · interactive docs: http://localhost:8000/docs

**3. Start the frontend** (another terminal)
```powershell
cd frontend
npm install       # first time only
npm run dev
```
Website: http://localhost:5173 · organizer login: `organizer@example.com` / `organizer123`

To review organizer applications, sign up on the site, then make that account an admin:
```powershell
python -m scripts.make_admin you@example.com
```
Log out and back in, and an **Admin** tab appears.

**4. Run the tests**
```powershell
cd backend
.venv\Scripts\activate
pytest
```
Tests use their own database (`seatlock_test`), so your data is safe.

---

## Deploy (free)

| Part | Service | Free plan |
|---|---|---|
| Database | **Neon** (Postgres) | free forever, 0.5 GB |
| Backend | **Render** (Docker web service) | free, sleeps after 15 min idle (~1 min to wake) |
| Frontend | **Vercel** | free |
| Email | **Brevo** | 300 emails/day |

Redis isn't needed in production.

### 0. Push to GitHub
Commit everything and push. Render and Vercel deploy from your GitHub repo. Never commit `.env`; it's already in `.gitignore`.

### 1. Database: Neon
1. Sign up at https://neon.tech and create a project. Pick a region that Render also offers (e.g. AWS US East 2 (Ohio) or Singapore), because the backend should run next to its database.
2. On the dashboard click **Connect**, turn **Connection pooling OFF**, and copy the connection string.
   It looks like `postgresql://user:pass@ep-xxx.ap-southeast-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require`.
   Paste it as-is; the app converts it for asyncpg itself.

### 2. Email: Brevo
1. Sign up at https://www.brevo.com.
2. **Senders, Domains & Dedicated IPs → Senders → Add a sender**: use your own email address and click the verification link Brevo sends you.
3. **SMTP & API → API Keys → Generate a new API key**. Copy it (it's shown only once).
   The key the app needs starts with `xkeysib-`. If Brevo gives you a long string starting with `eyJ`, that is the key wrapped in base64. Unwrap it with:
   ```powershell
   python -c "import base64,json;print(json.loads(base64.b64decode(input('key: ')))['api_key'])"
   ```

### 3. Backend: Render
1. Sign up at https://render.com with GitHub. **New → Web Service** → pick your repo.
2. Settings:
   - **Region:** the same one as your Neon database (e.g. Ohio for Neon's US East 2)
   - **Root Directory:** `backend`
   - **Language:** Docker (it finds `backend/Dockerfile`)
   - **Instance type:** Free
   - **Health Check Path** (under Advanced): `/health`
3. **Environment variables:**

   | Key | Value |
   |---|---|
   | `DATABASE_URL` | the Neon connection string |
   | `JWT_SECRET` | a long random string (see the tip below) |
   | `PAYMENT_WEBHOOK_SECRET` | another long random string |
   | `MOCK_GATEWAY_ENABLED` | `true` |
   | `EMAIL_BACKEND` | `brevo` |
   | `BREVO_API_KEY` | the Brevo key |
   | `EMAIL_FROM` | `Seat Lock <the-email-you-verified-in-brevo>` |
   | `FRONTEND_URL` | `https://placeholder.vercel.app` (fixed in step 6) |
   | `CORS_ORIGINS` | `https://placeholder.vercel.app` (fixed in step 6) |

   Tip, to make a random string: `python -c "import secrets; print(secrets.token_urlsafe(48))"`
4. **Create Web Service.** The first build takes a few minutes. Every deploy runs `alembic upgrade head` automatically.
5. Open `https://<your-service>.onrender.com/health/db`. You should see `{"db":1}`.

### 4. Put the demo events in the production database (once)
From your laptop, in a **new** PowerShell window:
```powershell
cd backend
.venv\Scripts\activate
$env:DATABASE_URL = "<the Neon connection string>"
$env:SEED_ORGANIZER_PASSWORD = "<a password only you know>"
python -m scripts.seed --production
```
Then **close that window**, so the Neon URL doesn't stay set while you run local commands like `pytest`.

If this fails with `socket.gaierror: [Errno 11001] getaddrinfo failed`, your internet provider's DNS can't resolve the Neon host (some providers, e.g. Jio, refuse these lookups). Set your network adapter's DNS to `8.8.8.8` / `1.1.1.1` (Windows Settings → Network & internet → your connection → DNS server assignment → Manual) and try again. Check with `nslookup <your-neon-host>`.
Organizer login on the live site: `organizer@example.com` / the password you just chose.

To review organizer applications on the live site, sign up there with your own email, then in that same window:
```powershell
python -m scripts.make_admin you@example.com --production
```

### 5. Frontend: Vercel
1. Sign up at https://vercel.com with GitHub. **Add New → Project** → import your repo.
2. **Root Directory:** `frontend`. Vercel detects Vite by itself.
3. **Environment Variables:** `VITE_API_URL` = `https://<your-service>.onrender.com` (no trailing slash).
4. **Deploy.** You get a URL like `https://seat-lock-xyz.vercel.app`.

### 6. Connect the two
Back in Render → your service → **Environment**, set both `FRONTEND_URL` and `CORS_ORIGINS` to your Vercel URL (no trailing slash) and save. Render redeploys by itself.

### 7. Check the live site
Sign up with your real email (the welcome email arrives within seconds; check spam the first time), pick seats, pay with "succeed", and you get the confirmation email.

**If something fails:**
- *Events never load:* open the Render URL `/health` directly. The free server may be waking up (~1 min).
- *CORS error in the browser console:* `CORS_ORIGINS` on Render must match the Vercel URL exactly: `https://`, no trailing `/`.
- *No email:* check Render's **Logs** for `outbox event ... failed`. The message after it says what Brevo rejected (usually an unverified sender in `EMAIL_FROM`).
- *Changed `VITE_API_URL`?* Redeploy on Vercel. Vite bakes it in at build time.
