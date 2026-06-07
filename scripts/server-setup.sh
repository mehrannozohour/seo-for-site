#!/bin/bash
set -euo pipefail

APP_DIR="/opt/seo-for-site"
SERVICE_NAME="seo-agent-bot"

echo "==> Setting up SEO Agent in $APP_DIR"

apt-get update -qq
apt-get install -y -qq python3 python3-venv python3-pip curl

mkdir -p "$APP_DIR/data/reports"
cd "$APP_DIR"

python3 -m venv .venv
.venv/bin/pip install --upgrade pip -q
.venv/bin/pip install -r requirements.txt -q

cat > /etc/systemd/system/${SERVICE_NAME}.service << EOF
[Unit]
Description=SEO Agent Telegram Bot
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=${APP_DIR}
Environment=PYTHONPATH=${APP_DIR}/src
ExecStart=${APP_DIR}/.venv/bin/python ${APP_DIR}/main.py bot
Restart=always
RestartSec=10
StandardOutput=append:${APP_DIR}/data/bot.log
StandardError=append:${APP_DIR}/data/bot_err.log

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable ${SERVICE_NAME}
systemctl restart ${SERVICE_NAME}

sleep 3
systemctl status ${SERVICE_NAME} --no-pager -l || true
echo ""
echo "==> Logs:"
tail -n 10 "${APP_DIR}/data/bot_err.log" 2>/dev/null || true
echo ""
echo "==> Done! Bot should be running."
