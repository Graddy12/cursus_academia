#!/usr/bin/env bash
# Script de build pour Render
set -o errexit

pip install --upgrade pip
pip install -r requirements/production.txt

python manage.py collectstatic --no-input
python manage.py migrate --no-input
