#!/usr/bin/env bash
set -euo pipefail

VPS="85.198.69.162"
DOMAIN="victoriapsu.ru"
WEBROOT="/var/www/$DOMAIN"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ ! -f "$SCRIPT_DIR/../index.html" ]]; then
  echo "ERROR: index.html not found at $SCRIPT_DIR/../index.html" >&2
  exit 1
fi

echo "Deploying index.html to $VPS..."
scp "$SCRIPT_DIR/../index.html" "root@$VPS:$WEBROOT/index.html"
ssh "root@$VPS" "chown www-data:www-data $WEBROOT/index.html"
echo "Done. https://$DOMAIN"
