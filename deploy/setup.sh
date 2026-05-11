#!/usr/bin/env bash
set -euo pipefail

# Usage: Run as root on the VPS after DNS A-records for victoriapsu.ru
#        point to this server. Safe to re-run.

trap 'echo "ERROR: setup failed at line $LINENO" >&2' ERR

DOMAIN="victoriapsu.ru"
WWW_DOMAIN="www.victoriapsu.ru"
EMAIL="birdima2@gmail.com"
WEBROOT="/var/www/$DOMAIN"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NGINX_CONF="/etc/nginx/sites-available/$DOMAIN"

# Validate required files exist
if [[ ! -f "$SCRIPT_DIR/../index.html" ]]; then
  echo "ERROR: index.html not found at $SCRIPT_DIR/../index.html" >&2
  exit 1
fi
if [[ ! -f "$SCRIPT_DIR/nginx-victoriapsu.conf" ]]; then
  echo "ERROR: nginx-victoriapsu.conf not found at $SCRIPT_DIR/nginx-victoriapsu.conf" >&2
  exit 1
fi

echo "=== Step 1: Install Nginx ==="
apt-get update -q
apt-get install -y nginx

echo "=== Step 2: Create webroot and deploy HTML ==="
mkdir -p "$WEBROOT"
cp "$SCRIPT_DIR/../index.html" "$WEBROOT/index.html"
chown -R www-data:www-data "$WEBROOT"
chmod 755 "$WEBROOT"
chmod 644 "$WEBROOT/index.html"

echo "=== Step 3: Configure Nginx virtual host ==="
if [[ ! -f "$NGINX_CONF" ]]; then
  cp "$SCRIPT_DIR/nginx-victoriapsu.conf" "$NGINX_CONF"
  ln -sf "$NGINX_CONF" "/etc/nginx/sites-enabled/$DOMAIN"
else
  echo "Nginx config already exists — skipping to preserve certbot changes."
fi

# Disable default site if it's still enabled
rm -f /etc/nginx/sites-enabled/default

nginx -t
systemctl enable nginx
systemctl reload nginx

echo "=== Step 4: Install certbot ==="
apt-get install -y certbot python3-certbot-nginx

echo "=== Step 5: Obtain SSL certificate ==="
if certbot certificates 2>/dev/null | grep -q "Domains:.*$DOMAIN"; then
  echo "Certificate already exists for $DOMAIN — skipping."
else
  certbot --nginx \
    -d "$DOMAIN" \
    -d "$WWW_DOMAIN" \
    --non-interactive \
    --agree-tos \
    -m "$EMAIL"
fi

echo ""
echo "=== Done ==="
echo "Site live at: https://$DOMAIN"
echo "Certbot auto-renewal: systemctl status certbot.timer"
