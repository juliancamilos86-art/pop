#!/usr/bin/env bash
set -o errexit
pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput
# Carga la configuración y las páginas informativas de cada tienda. Es idempotente: no pisa lo que editaste en el admin.
python manage.py seed_contenido
