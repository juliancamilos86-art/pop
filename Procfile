release: python manage.py migrate --noinput
web: gunicorn bioma_project.wsgi:application --log-file -
