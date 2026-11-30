#!/usr/bin/env bash
# Выкладка сайта victoriapsu.ru: все публичные файлы из корня репозитория → webroot на VPS,
# затем уведомление Яндекса и Bing через IndexNow (deploy/indexnow.sh).
set -euo pipefail

VPS="81.177.32.224"
DOMAIN="victoriapsu.ru"
WEBROOT="/var/www/$DOMAIN"
SITE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
INDEXNOW_KEY="ebf5cd864dc1e93f39b72586b155f7a2"

# Всё, что должно лежать в корне сайта. Новый файл — добавить сюда.
FILES=(
  index.html
  robots.txt
  sitemap.xml
  llms.txt
  favicon.ico
  favicon.svg
  apple-touch-icon.png
  og-image.jpg
  viktoria-biryukova.jpg
  "$INDEXNOW_KEY.txt"
  BingSiteAuth.xml
)

cd "$SITE_DIR"
for f in "${FILES[@]}"; do
  if [[ ! -f "$f" ]]; then
    echo "ERROR: $f not found in $SITE_DIR" >&2
    exit 1
  fi
done

echo "Deploying ${#FILES[@]} files to $VPS:$WEBROOT ..."
scp "${FILES[@]}" "root@$VPS:$WEBROOT/"
ssh "root@$VPS" "cd $WEBROOT && chown www-data:www-data ${FILES[*]} && chmod 644 ${FILES[*]}"
echo "Done. https://$DOMAIN"

if [[ "${1:-}" != "--no-ping" ]]; then
  "$SITE_DIR/deploy/indexnow.sh"
fi
