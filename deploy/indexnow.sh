#!/usr/bin/env bash
# Сообщает Яндексу и Bing через IndexNow, что адреса из sitemap.xml обновились.
# Запускается в конце deploy.sh; можно и вручную.
set -euo pipefail

HOST="victoriapsu.ru"
KEY="ebf5cd864dc1e93f39b72586b155f7a2"
SITE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Ключ должен быть доступен по https://HOST/KEY.txt, иначе поисковики отклонят запрос.
LIVE_KEY="$(curl -s -m 15 "https://$HOST/$KEY.txt" || true)"
if [[ "$LIVE_KEY" != "$KEY" ]]; then
  echo "ERROR: https://$HOST/$KEY.txt не отдаёт ключ — сначала выложите сайт (deploy.sh)" >&2
  exit 1
fi

URLS=""
while read -r url; do
  [[ -n "$url" ]] && URLS="$URLS${URLS:+,}\"$url\""
done < <(grep -o '<loc>[^<]*' "$SITE_DIR/sitemap.xml" | sed 's/<loc>//')

PAYLOAD="{\"host\":\"$HOST\",\"key\":\"$KEY\",\"keyLocation\":\"https://$HOST/$KEY.txt\",\"urlList\":[$URLS]}"

for EP in https://yandex.com/indexnow https://api.indexnow.org/indexnow; do
  CODE="$(curl -s -o /dev/null -w '%{http_code}' -m 20 \
    -H 'Content-Type: application/json; charset=utf-8' --data "$PAYLOAD" "$EP" || echo 000)"
  echo "IndexNow $EP -> $CODE (200/202 = принято)"
done
