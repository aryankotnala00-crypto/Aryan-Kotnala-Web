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
