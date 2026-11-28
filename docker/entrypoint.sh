#!/bin/sh
set -e

# Without an explicit DJANGO_SECRET_KEY, generate one once and keep it in the data
# volume: no key is published in the repo and it survives restarts (JWTs stay valid).
if [ -z "${DJANGO_SECRET_KEY:-}" ] && [ ! -s "$DJANGO_SECRET_KEY_FILE" ]; then
    (umask 077 && python -c "import secrets; print(secrets.token_urlsafe(50))" > "$DJANGO_SECRET_KEY_FILE")
fi

# SQLite lives in a volume, so migrations run on start instead of at build time.
python manage.py migrate --noinput

exec "$@"
