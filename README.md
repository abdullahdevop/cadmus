# CADMUS starter website

A beginner-friendly Django starter for the CADMUS store. This first milestone includes a branded homepage, product catalogue, product detail pages, category and product management through Django admin, and database-backed product data.

## Requirements
- Python 3.11 or newer
- A terminal (PowerShell on Windows, Terminal on macOS/Linux)

## Setup

### Windows PowerShell
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py makemigrations store
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

### macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py makemigrations store
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/ for the website and http://127.0.0.1:8000/admin/ for the admin panel.

## Add products
1. Open `/admin/` and sign in with the superuser you created.
2. Add categories first (for example Tote Bags, Bookmarks, Journaling).
3. Add products, choose a category, set price and stock, upload a real product image, and mark products as active/featured.
4. Visit the homepage and shop page.

## Important
This is a development starter, not a production-ready store. Cart, checkout, customer accounts, payment processing, email notifications, custom client dashboard, production secrets, deployment and security hardening are later milestones. Do not deploy with the development SECRET_KEY or DEBUG=True.
