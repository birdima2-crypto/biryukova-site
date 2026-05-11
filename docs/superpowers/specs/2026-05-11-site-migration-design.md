# Migration Design: biryukova-site → victoriapsu.ru on VPS

**Date:** 2026-05-11  
**Author:** Claude Code  
**Status:** Approved

## Overview

Migrate the single-file static landing page for psychologist Viktoria Biryukova from GitHub Pages to a VPS, served under the new domain `victoriapsu.ru` with HTTPS.

## Current State

- **File:** `index.html` (905 lines, all-in-one HTML/CSS/JS)
- **Hosting:** GitHub Pages (`birdima2-crypto.github.io/biryukova-site`)
- **Git remote:** `https://github.com/birdima2-crypto/biryukova-site.git`
- **External deps:**
  - EmailJS — NOT yet configured (placeholder keys `YOUR_PUBLIC_KEY`)
  - Cloudflare Worker `https://tg-proxy.birdima2.workers.dev` — Telegram form notifications, CORS `*` (no domain restriction)

## Target State

- **Domain:** `victoriapsu.ru` (and `www.victoriapsu.ru`)
- **Hosting:** VPS `85.198.69.162` (same server as Telegram bot)
- **Web server:** Nginx serving static files
- **TLS:** Let's Encrypt certificate via certbot, auto-renewal

## Architecture

```
User browser
    │
    ▼ HTTPS (443)
Nginx on 85.198.69.162
    │
    ├── /var/www/victoriapsu.ru/index.html   (static file)
    │
    └── (certbot-managed SSL cert)

Form submission:
    index.html
        ├── EmailJS (not yet configured — no-op at launch)
        └── POST https://tg-proxy.birdima2.workers.dev → Telegram chat
```

## Migration Steps

### 1. DNS (at domain registrar, done by user)

| Type | Name | Value |
|------|------|-------|
| A | `victoriapsu.ru` | `85.198.69.162` |
| A | `www.victoriapsu.ru` | `85.198.69.162` |

DNS propagation for .ru: typically 30 min – 2 hours.

### 2. VPS Setup (automated via `setup.sh`)

Sequence on the VPS (run as root):

1. Install Nginx if not present (`apt-get install -y nginx`)
2. Create `/var/www/victoriapsu.ru/` and copy `index.html`
3. Write Nginx virtual host to `/etc/nginx/sites-available/victoriapsu.ru`:
   - HTTP (80): redirect to HTTPS
   - HTTPS (443): serve from `/var/www/victoriapsu.ru/`, gzip enabled
4. Enable site (`sites-enabled` symlink), test config, reload Nginx
5. Install certbot + python3-certbot-nginx
6. Run `certbot --nginx -d victoriapsu.ru -d www.victoriapsu.ru --non-interactive --agree-tos -m birdima2@gmail.com`
7. Certbot auto-renewal is registered via systemd timer (no manual cron needed)

### 3. Deploy HTML

Upload `index.html` from local `biryukova-site/` to `/var/www/victoriapsu.ru/index.html` via `scp`.

Future updates: push to GitHub, then re-run `scp` or set up a deploy hook.

## No Changes Required to index.html

- No hardcoded domain references
- Cloudflare Worker CORS is `*` — works from any origin
- EmailJS placeholder keys fail gracefully (form falls back to Telegram-only)

## Deliverables

1. `deploy/setup.sh` — run-once VPS setup script (Nginx + certbot)
2. `deploy/deploy.sh` — re-deploy script for future updates (scp only)
3. DNS instructions for the user

## Out of Scope

- EmailJS configuration (separate task)
- CI/CD pipeline
- www → apex redirect (certbot handles both, Nginx serves both identically)
