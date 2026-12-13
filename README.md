# AI chat app (React + FastAPI + MongoDB)

## Run locally
1. MongoDB: `docker run -d -p 27017:27017 mongo:7`
2. Backend: `cd backend && python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
   then `cp .env.example .env`, fill in keys, and run `uvicorn app.main:app --reload --port 8000`
3. Frontend: `cd frontend && npm install && npm run dev` (http://localhost:5173)
4. Stripe: create a recurring Price, put its id in `STRIPE_PRICE_ID`, then
   `stripe listen --forward-to localhost:8000/api/billing/webhook` and put the printed `whsec_...` in `.env`.

## Production
Set `ENV=production`, `FRONTEND_ORIGIN=https://app.example.com`, `ALLOWED_HOSTS=["app.example.com"]`,
use live Stripe keys, build the UI with `npm run build`, and use `deploy/nginx.conf`.
Block outbound access to private ranges for the API container (defence in depth for SSRF).
Packaging is done, so I'm sharing the project now.

The full project is in **ai-chat-app.zip**. I only syntax-checked the backend; I haven't run it end to end, and the React frontend hasn't been built or run at all.

**Steps to run it**

1. Start MongoDB: `docker run -d -p 27017:27017 mongo:7`
2. In `backend/`, create a venv, run `pip install -r requirements.txt`, then `cp .env.example .env` and fill in your keys.
3. Start the API with `uvicorn app.main:app --reload --port 8000`.
4. In `frontend/`, run `npm install && npm run dev` (opens on port 5173).
5. In Stripe, create a recurring Price and put its id in `STRIPE_PRICE_ID`. Then run `stripe listen --forward-to localhost:8000/api/billing/webhook` and put the printed `whsec_…` in `.env`.
6. For production, set `ENV=production`, `FRONTEND_ORIGIN` and `ALLOWED_HOSTS`, build with `npm run build`, and use `deploy/nginx.conf`.

**How each requirement is met**

- **80-point daily quota:** `quota.py` spends points with a single `update_one` upsert, guarded by a unique `(user_id, day)` index. Concurrent requests can't overshoot the limit. Points are spent before the model call and refunded if the call fails before any output.
- **Subscriptions:** I used Stripe. The price id comes from server config. The webhook is signature-verified and re-reads the subscription state from Stripe to set the plan. Razorpay would replace `billing.py` with the same shape.
- **Keys hidden:** the Anthropic and Stripe keys exist only in server env, typed as `SecretStr`. The browser holds only an httpOnly session cookie.
- **Sessions:** a hashed token is stored in Mongo with a TTL. Every private route uses `Depends(current_user)`, and conversation queries filter by owner. Login is throttled and the password hash uses argon2.
- **CORS and CSRF:** CORS allows one origin, explicit methods and explicit headers. State-changing calls also need a matching `Origin` and an `X-Requested-With` header.
- **Pydantic:** all request models use `extra="forbid"` with length limits and a 24-hex id pattern. Validation errors never echo your input back.
- **XSS:** model output is rendered by `react-markdown`, which ignores raw HTML and strips `javascript:` links. There is also a strict CSP in nginx and `nosniff` on API responses.
- **SSRF:** the optional "page to read" URL must be https on port 443. All resolved IPs must be public, redirects are not followed, and size and content type are capped. DNS rebinding is a remaining risk, so also block private egress at the network level.
- **Production lockdown:** docs, redoc and openapi are disabled, debug is off, and errors are generic. There are no debug routes, only `/healthz`.

I made the 80-point quota apply to everyone. The free model costs 1 point per message, and the Pro model costs 4 and is gated by subscription. Costs and model names are env settings, so say if you want a different split.