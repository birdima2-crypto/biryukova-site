#!/usr/bin/env bash
# Выкладка сайта victoriapsu.ru: публичные файлы и папки из корня репозитория → webroot на VPS
# одним tar-архивом через ssh, затем уведомление Яндекса и Bing через IndexNow (deploy/indexnow.sh).
# Отдельные страницы перед выкладкой собирает build/build_pages.py (запускается здесь же).
set -euo pipefail

VPS="81.177.32.224"
DOMAIN="victoriapsu.ru"
WEBROOT="/var/www/$DOMAIN"
SITE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
INDEXNOW_KEY="ebf5cd864dc1e93f39b72586b155f7a2"

# Всё, что должно лежать в корне сайта. Новый файл или папку — добавить сюда.
PATHS=(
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
  assets
  voprosy
  konsultaciya-dlya-par
  individualnaya-konsultaciya
  semejnyj-psiholog-onlajn
)

cd "$SITE_DIR"
python3 -I build/build_pages.py >/dev/null

for p in "${PATHS[@]}"; do
  if [[ ! -e "$p" ]]; then
    echo "ERROR: $p not found in $SITE_DIR" >&2
    exit 1
  fi
done

echo "Deploying ${#PATHS[@]} paths to $VPS:$WEBROOT ..."
COPYFILE_DISABLE=1 tar --no-xattrs --no-mac-metadata --exclude='.DS_Store' --exclude='__pycache__' -czf - "${PATHS[@]}" \
  | ssh "root@$VPS" "tar -xzf - -C $WEBROOT --no-same-owner \
      && cd $WEBROOT && chown -R www-data:www-data ${PATHS[*]} \
      && find ${PATHS[*]} -type d -exec chmod 755 {} + \
      && find ${PATHS[*]} -type f -exec chmod 644 {} +"
echo "Done. https://$DOMAIN"

if [[ "${1:-}" != "--no-ping" ]]; then
  "$SITE_DIR/deploy/indexnow.sh"
fi
