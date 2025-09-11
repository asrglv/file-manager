#!/bin/bash

echo "Starting collect static files..."
python manage.py collectstatic

echo "Applying migrations..."
python manage.py migrate

echo "Starting server..."
exec "$@"
