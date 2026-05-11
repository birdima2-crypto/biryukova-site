# Site Migration: victoriapsu.ru on VPS Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deploy `index.html` on VPS `85.198.69.162` under `https://victoriapsu.ru` with Nginx and Let's Encrypt SSL.

**Architecture:** Static single-file site served by Nginx. Certbot obtains and auto-renews a Let's Encrypt certificate for `victoriapsu.ru` and `www.victoriapsu.ru`. A one-shot `setup.sh` configures everything on the VPS; `deploy.sh` handles future updates via `scp`.

**Tech Stack:** Bash, Nginx, certbot (python3-certbot-nginx), Let's Encrypt, scp

---

## File Map

| File | Action | Responsibility |
|------|--------|---------------|
| `deploy/nginx-victoriapsu.conf` | Create | Nginx virtual host — HTTP redirect + HTTPS static serving |
| `deploy/setup.sh` | Create | One-time VPS setup: install Nginx, deploy HTML, configure vhost, obtain SSL cert |
| `deploy/deploy.sh` | Create | Re-deploy script: copy updated `index.html` to VPS |

---

## Task 1: Create Nginx virtual host config

**Files:**
- Create: `deploy/nginx-victoriapsu.conf`

- [ ] **Step 1: Create the file**

```nginx
server {
    listen 80;
    server_name victoriapsu.ru www.victoriapsu.ru;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    server_name victoriapsu.ru www.victoriapsu.ru;

    root /var/www/victoriapsu.ru;
    index index.html;

    gzip on;
    gzip_vary on;
    gzip_types text/html text/css application/javascript application/json;

    location / {
        try_files $uri $uri/ =404;
    }

    # SSL certificates managed by certbot — it appends ssl_certificate lines
}
```

Save as `deploy/nginx-victoriapsu.conf`.

- [ ] **Step 2: Syntax-check the file locally**

```bash
bash -c 'command -v nginx && nginx -t -c /dev/null 2>&1 || echo "nginx not installed locally — skip"'
```

If nginx is installed locally, create a minimal wrapper to validate:
```bash
nginx -t 2>&1  # just ensure no obvious parse errors
```

Otherwise skip — the setup script validates on the VPS.

- [ ] **Step 3: Commit**

```bash
cd /Users/dmitrijbirukov/biryukova-site
git add deploy/nginx-victoriapsu.conf
git commit -m "feat(deploy): add nginx vhost config for victoriapsu.ru"
```

---

## Task 2: Create VPS setup script

**Files:**
- Create: `deploy/setup.sh`

- [ ] **Step 1: Create the file**

```bash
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
```

Save as `deploy/setup.sh`.

- [ ] **Step 2: Make executable**

```bash
chmod +x deploy/setup.sh
```

- [ ] **Step 3: Bash syntax check**

```bash
bash -n deploy/setup.sh
```

Expected output: no output (no syntax errors).

- [ ] **Step 4: Commit**

```bash
git add deploy/setup.sh
git commit -m "feat(deploy): add VPS setup script (nginx + certbot)"
```

---

## Task 3: Create redeploy script

**Files:**
- Create: `deploy/deploy.sh`

- [ ] **Step 1: Create the file**

```bash
#!/usr/bin/env bash
set -euo pipefail

VPS="85.198.69.162"
DOMAIN="victoriapsu.ru"
WEBROOT="/var/www/$DOMAIN"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Deploying index.html to $VPS..."
scp "$SCRIPT_DIR/../index.html" "root@$VPS:$WEBROOT/index.html"
echo "Done. https://$DOMAIN"
```

Save as `deploy/deploy.sh`.

- [ ] **Step 2: Make executable**

```bash
chmod +x deploy/deploy.sh
```

- [ ] **Step 3: Bash syntax check**

```bash
bash -n deploy/deploy.sh
```

Expected output: no output.

- [ ] **Step 4: Commit**

```bash
git add deploy/deploy.sh
git commit -m "feat(deploy): add redeploy script for future updates"
```

---

## Task 4: Configure DNS

**This step is manual — done at the domain registrar's control panel.**

- [ ] **Step 1: Log in to your registrar** (where you bought `victoriapsu.ru`)

- [ ] **Step 2: Add two A-records**

| Type | Name | Value | TTL |
|------|------|-------|-----|
| A | `@` (или `victoriapsu.ru`) | `85.198.69.162` | 3600 |
| A | `www` | `85.198.69.162` | 3600 |

- [ ] **Step 3: Wait for DNS propagation**

Check propagation (run locally):
```bash
dig +short victoriapsu.ru A
dig +short www.victoriapsu.ru A
```

Expected: both return `85.198.69.162`.

If not yet propagated, wait 30–60 minutes and retry. Full propagation for .ru can take up to 2 hours.

---

## Task 5: Run setup on VPS

**Prerequisite:** DNS from Task 4 must resolve to `85.198.69.162` before running certbot.

- [ ] **Step 1: Push commits to GitHub**

```bash
cd /Users/dmitrijbirukov/biryukova-site
git push origin main
```

- [ ] **Step 2: SSH into VPS**

```bash
ssh root@85.198.69.162
```

- [ ] **Step 3: Clone the repo on VPS (or pull if already there)**

```bash
# If repo doesn't exist on VPS yet:
git clone https://github.com/birdima2-crypto/biryukova-site.git /opt/biryukova-site

# If repo already exists on VPS:
cd /opt/biryukova-site && git pull origin main
```

- [ ] **Step 4: Run setup script**

```bash
cd /opt/biryukova-site
bash deploy/setup.sh
```

Expected final output:
```
=== Done ===
Site live at: https://victoriapsu.ru
Certbot auto-renewal: systemctl status certbot.timer
```

If certbot fails with "domain not resolving", DNS hasn't propagated yet — wait and retry Task 5 Step 4.

---

## Task 6: Smoke test

- [ ] **Step 1: Check HTTPS from VPS**

```bash
# still inside SSH session on VPS
curl -sSo /dev/null -w "%{http_code} %{url_effective}\n" https://victoriapsu.ru
```

Expected: `200 https://victoriapsu.ru`

- [ ] **Step 2: Check HTTP → HTTPS redirect**

```bash
curl -sSo /dev/null -w "%{http_code} %{redirect_url}\n" http://victoriapsu.ru
```

Expected: `301 https://victoriapsu.ru/`

- [ ] **Step 3: Check www redirect**

```bash
curl -sSo /dev/null -w "%{http_code} %{url_effective}\n" https://www.victoriapsu.ru
```

Expected: `200 https://www.victoriapsu.ru`

- [ ] **Step 4: Open in browser**

Navigate to `https://victoriapsu.ru` in Chrome/Firefox.  
Verify: padlock icon present, page loads correctly, contact form is visible.

- [ ] **Step 5: Verify certbot auto-renewal timer**

```bash
systemctl status certbot.timer
```

Expected: `Active: active (waiting)` — auto-renewal is enabled.

- [ ] **Step 6: Commit verification note**

Exit SSH, then locally:
```bash
cd /Users/dmitrijbirukov/biryukova-site
git tag -a v1.0.0 -m "victoriapsu.ru deployed and verified"
git push origin main --tags
```
