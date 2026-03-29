web: python manage.py migrate && python manage.py seed_positions && python manage.py collectstatic --noinput && gunicorn cs2argentina.wsgi --bind 0.0.0.0:$PORT --workers 2
