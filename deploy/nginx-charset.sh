#!/usr/bin/env bash
# Один раз: nginx на VPS отдаёт .txt/.xml с charset=utf-8 (иначе llms.txt и robots.txt
# с кириллицей браузер может показать кракозябрами). Идемпотентно, с бэкапом и nginx -t.
set -euo pipefail

VPS="81.177.32.224"
CONF="/etc/nginx/sites-available/victoriapsu.ru"

ssh "root@$VPS" bash -s -- "$CONF" <<'REMOTE'
set -euo pipefail
CONF="$1"
if grep -q 'charset utf-8;' "$CONF"; then
  echo "charset уже настроен — ничего не меняю"
  exit 0
fi
BAK="$CONF.bak-$(date +%Y%m%d-%H%M%S)"
cp -p "$CONF" "$BAK"
sed -i 's/^\(\s*\)index index.html;/&\n\1charset utf-8;\n\1charset_types text\/plain text\/xml application\/xml;/' "$CONF"
if nginx -t; then
  systemctl reload nginx
  echo "OK: charset utf-8 включён, бэкап $BAK"
else
  cp -p "$BAK" "$CONF"
  echo "ERROR: nginx -t не прошёл — конфиг возвращён из $BAK" >&2
  exit 1
fi
REMOTE
