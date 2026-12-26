# Mini Online Shopping System
Django project: products, search, categories, register/login, cart, checkout, orders, admin.

## Run
    python -m venv venv
    venv\Scripts\python -m pip install django
    venv\Scripts\python manage.py migrate
    venv\Scripts\python manage.py loaddata products
    venv\Scripts\python manage.py runserver
Admin: create one with `venv\Scripts\python manage.py createsuperuser`, then open /admin/.
