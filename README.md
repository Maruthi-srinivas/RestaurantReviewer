use this as readme file and go accordingly

# Table Return — setup, run, and WhatsApp

Bring restaurant guests back with WhatsApp offers from **the restaurant’s own number**. The POS stays; guests come in via CSV/Excel or a table QR.

Everything runs in **Docker**. Do not install Node, Python, or Postgres on the machine.

---

## 1. What you need

- **Docker Desktop** (running)
- A browser
- Optional for **live** WhatsApp: a Meta Business account and WhatsApp Cloud API access

Copy env once (only if `.env` is missing):

```bash
copy .env.example .env
```

On Mac/Linux: `cp .env.example .env`

---

## 2. Start the app

From the project folder:

```bash
docker compose up --build
```

Wait until the API has started and the web app is ready, then open:

**http://localhost**

Laptop: phone-sized frame. Phone: full screen.

Stop: `Ctrl+C` in that terminal, or:

```bash
docker compose down
```

Start again later (no rebuild): `docker compose up`

---

## 3. Who uses what

### Owner (restaurant staff)

| Page | URL |
|------|-----|
| Login | http://localhost/login |
| New restaurant | http://localhost/register |
| Home | http://localhost/home |
| Guests | http://localhost/customers |
| Redeem coupon | http://localhost/redeem |
| Offers / Send now | http://localhost/campaigns |
| More | http://localhost/more |
| Import CSV | http://localhost/more/import |
| Table QR | http://localhost/more/qr |
| WhatsApp connect | http://localhost/more/whatsapp |
| Redemptions | http://localhost/more/coupons |
| Brand / quiet hours | http://localhost/more/settings |

**Demo owner**

- Email: `owner@demo.local`
- Password: `DemoOwner123!`

Do **not** use the guest QR page to log in as owner.

### Guest (customer)

| Page | URL |
|------|-----|
| Join Demo Kitchen | http://localhost/r/demo |
| Other restaurant | http://localhost/r/{slug} |

Name, phone, optional birthday/favourite dish, **WhatsApp consent required**.

### API docs

http://localhost/api/docs

---

## 4. Day-to-day without live WhatsApp

Campaigns still work. Sends are **mocked** (logs + Offers list). Guests do **not** get a real chat.

1. Log in as owner.
2. Import guests: More → Import (`backend/sample_data/customers.csv`) or share the QR.
3. Offers: turn rules **On**. Five rules: 30-day lapse, birthday, high spender, frequent, weekend.
4. Tap **Send now**. Coupon codes are created.
5. Redeem tab: enter the code when the guest arrives.

Hourly job in Docker does the same as Send now (it skips **quiet hours**; Send now does not).

```bash
docker compose exec api python -m app.workers.run_once
docker compose exec api pytest
docker compose exec api python -m app.seed
```

---

## 5. Live WhatsApp (real messages)

The owner does not type chats. Rules pick consented guests and send **approved templates** from the restaurant number.

### A. Meta (once)

1. [business.facebook.com](https://business.facebook.com) — Meta Business.
2. [developers.facebook.com](https://developers.facebook.com) — app type **Business** → add **WhatsApp**.
3. **WhatsApp → API Setup** — copy:
   - **WhatsApp Business Account ID** → WABA id (digits, not your login email)
   - **Phone number ID** → Phone number id (not `+91…`)
   - **Access token** → Access token  
     Temporary token expires in hours. For lasting use: Business Settings → System user → token with `whatsapp_business_messaging` and `whatsapp_business_management`.
4. Phone: Meta test number, or a number that can sit on WhatsApp Cloud API (a number already on consumer WhatsApp usually must be migrated).
5. **Message templates** (must be **approved**). This app sends **4 body variables**, in order: guest name, restaurant name, offer, coupon code. Language `en`. Suggested names: `lapsed_30`, `birthday`, `high_spender`, `frequent`, `weekend`.
6. Sandbox: you can only message numbers added as testers. Real customers need a production / verified WhatsApp Business setup.

### B. Connect in this app

1. More → WhatsApp — http://localhost/more/whatsapp  
2. Paste WABA id, Phone number id, Access token.  
3. **Save connection** — wait for “Live…”.  
4. **Send test** — should hit the **restaurant** number. If this fails, do not send to guests.

Disconnect anytime to go back to mock.

### C. Send to guests

1. Guests must have **consent**.
2. Offers → rules On → **Send now**.
3. Guest shows the code → Redeem.

Optional delivery/read receipts: Meta webhook  
`{PUBLIC_URL}/api/webhooks/whatsapp`  
Locally tunnel port 80 (ngrok / Cloudflare) and set `PUBLIC_URL` plus `WHATSAPP_WEBHOOK_VERIFY_TOKEN` in `.env`.

---

## 6. Stack (all in Compose)

Caddy `:80` → Next.js PWA + FastAPI. Postgres, Redis, Celery worker + beat, MinIO.

If http://localhost fails: start Docker Desktop, free port 80, then `docker compose up`.


use this as readme file and go accordingly
