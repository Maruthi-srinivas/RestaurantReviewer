# Table Return

A multi-tenant restaurant retention platform. Guests join through a QR page. Existing customers come in from a POS CSV/Excel export. Campaigns send from **the restaurant's own WhatsApp number**.

Locally, WhatsApp is **mocked until a restaurant saves Meta credentials**. Nothing is sent to real phones until then.

The only local install is **Docker Desktop**. Node, Python, Postgres, Redis, and object storage all run in containers.

## Start

```bash
docker compose up --build
```

Open [http://localhost](http://localhost). On a laptop the UI sits in a phone frame. On a phone it is full-bleed.

Demo login:

- Email: `owner@demo.local`
- Password: `DemoOwner123!`

Guest join page: [http://localhost/r/demo](http://localhost/r/demo)

API docs: [http://localhost/api/docs](http://localhost/api/docs)

## Everyday commands (inside Docker)

```bash
docker compose exec api pytest
docker compose exec api python -m app.seed
docker compose exec api python -m app.workers.run_once
```

`run_once` (and **Offers → Send now**) evaluate the five campaign rules, write coupon codes, and send via mock or Meta depending on restaurant credentials. Redeem a code on the Redeem tab.

Sample import file: `backend/sample_data/customers.csv` (upload from More → Import).

## WhatsApp (Phase 2)

Default path: no Meta app needed. Campaigns log `[mock-whatsapp]` and show on Offers as mock sends.

To send for real from the restaurant number:

1. Create a Meta WhatsApp Cloud API app and an approved **template** whose body has four text variables: guest name, restaurant, offer, coupon code. Template name should match the campaign `template_name` (defaults to the rule id, e.g. `lapsed_30`).
2. In More → WhatsApp, paste **WABA id**, **phone number id**, and **access token**. Tokens are encrypted at rest and never returned by the API.
3. For delivery/read receipts, Meta must reach this webhook:

   `{PUBLIC_URL}/api/webhooks/whatsapp`

   Locally, point `PUBLIC_URL` at an ngrok or Cloudflare tunnel to port 80. Verify token is `WHATSAPP_WEBHOOK_VERIFY_TOKEN` in `.env`.
4. Use **Send test** on the WhatsApp screen, then **Send now** on Offers. Quiet hours (House style) skip the hourly Beat; Send now still runs.

Disconnecting credentials switches that restaurant back to mock.

## Stack

Caddy (port 80) → Next.js PWA + FastAPI. Postgres, Redis, Celery worker/beat, MinIO.

## Staff tabs

Home · Guests · Redeem · Offers · More (import, QR, WhatsApp, redemptions, settings)
