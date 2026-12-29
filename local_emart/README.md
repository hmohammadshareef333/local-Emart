# Local E-mart

## Run locally
    python -m venv .venv
    source .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env           # Windows: copy .env.example .env
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

Open http://127.0.0.1:8000, and add categories and products at /admin/.

## Razorpay
Put your Test Mode key ID and secret in .env. For the webhook, use a public HTTPS URL
ending in /payment/webhook/, select payment.captured, and set the same secret in .env.

## Before deploying
Set DEBUG=0, a strong SECRET_KEY, ALLOWED_HOSTS and DATABASE_URL. Add a production
server (gunicorn), static file serving, cloud storage for images and a real email service.
Refunds for "needs_refund" orders are done manually in the Razorpay dashboard.
