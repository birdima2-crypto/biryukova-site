#!/usr/bin/env bash
set -euo pipefail

DOMAIN="victoriapsu.ru"
WWW_DOMAIN="www.victoriapsu.ru"
EMAIL="birdima2@gmail.com"
WEBROOT="/var/www/$DOMAIN"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NGINX_CONF="/etc/nginx/sites-available/$DOMAIN"

echo "=== Step 1: Install Nginx ==="
apt-get update -q
apt-get install -y nginx

echo "=== Step 2: Create webroot and deploy HTML ==="
mkdir -p "$WEBROOT"
cp "$SCRIPT_DIR/../index.html" "$WEBROOT/index.html"
chown -R www-data:www-data "$WEBROOT"
chmod 755 "$WEBROOT"

echo "=== Step 3: Configure Nginx virtual host ==="
cp "$SCRIPT_DIR/nginx-victoriapsu.conf" "$NGINX_CONF"
ln -sf "$NGINX_CONF" "/etc/nginx/sites-enabled/$DOMAIN"

# Disable default site if it's still enabled
rm -f /etc/nginx/sites-enabled/default

nginx -t
systemctl enable nginx
systemctl reload nginx

echo "=== Step 4: Install certbot ==="
apt-get install -y certbot python3-certbot-nginx

echo "=== Step 5: Obtain SSL certificate ==="
certbot --nginx \
  -d "$DOMAIN" \
  -d "$WWW_DOMAIN" \
  --non-interactive \
  --agree-tos \
  -m "$EMAIL"

echo ""
echo "=== Done ==="
echo "Site live at: https://$DOMAIN"
echo "Certbot auto-renewal: systemctl status certbot.timer"
