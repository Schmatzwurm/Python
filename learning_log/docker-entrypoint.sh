#!/bin/sh
set -eu

mkdir -p "${DJANGO_DATA_DIR:-/app/data}"
python manage.py check
python manage.py migrate --noinput
python manage.py collectstatic --noinput
exec gunicorn ll_project.wsgi:application \
  --bind 0.0.0.0:8000 \
  --workers 2 \
  --threads 2 \
  --timeout 60
