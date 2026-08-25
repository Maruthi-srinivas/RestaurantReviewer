# use the readme file of Phase-2-dev branch and go accordingly
# don't go according to this readme file for application setup

# Table Return

A multi-tenant restaurant retention platform. Guests join through a QR page. Existing customers come in from a POS CSV/Excel export. Campaigns send from **the restaurant's own WhatsApp number** (mocked in Phase 1).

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

`run_once` evaluates the five campaign rules and writes mock WhatsApp messages plus coupon codes. Redeem a code on the Redeem tab.

Sample import file: `backend/sample_data/customers.csv` (upload from More → Import).

## Stack

Caddy (port 80) → Next.js PWA + FastAPI. Postgres, Redis, Celery worker/beat, MinIO.

## Staff tabs

Home · Guests · Redeem · Offers · More (import, QR, settings)
