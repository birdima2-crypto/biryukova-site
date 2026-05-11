#!/usr/bin/env bash
set -euo pipefail

VPS="85.198.69.162"
DOMAIN="victoriapsu.ru"
WEBROOT="/var/www/$DOMAIN"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Deploying index.html to $VPS..."
scp "$SCRIPT_DIR/../index.html" "root@$VPS:$WEBROOT/index.html"
echo "Done. https://$DOMAIN"
