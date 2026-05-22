# Django Admin Product Dashboard

This project builds a product inventory dashboard entirely inside the Django admin.

## Features

- Custom Product admin list with computed stock status badge
- Bulk admin action to mark products for clearance
- Custom admin dashboard at `/admin/inventory/dashboard/`
- Row-level staff permissions by product category
- Read-only StockAudit inline history
- Database seeding on startup
- Docker Compose support with PostgreSQL

## Local Development

1. Create and activate a virtual environment.
2. Install dependencies: `pip install -r requirements.txt`
3. Run migrations: `python manage.py migrate`
4. Seed data: `python manage.py seed_inventory`
5. Start the server: `python manage.py runserver`

## Docker

1. Copy `.env.example` to `.env`.
2. Run `docker-compose up --build -d`.
3. Open `http://localhost:8000/admin/`.

## Test Credentials

Credentials are also stored in `submission.json`.

- Superuser: `superuser` / `superuser123`
- Electronics staff: `electronics_staff` / `electronics123`
- Books staff: `books_staff` / `books123`
