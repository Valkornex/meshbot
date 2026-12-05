#!/bin/sh
# Installs MeshBot as a service on Debian, Ubuntu or Raspberry Pi OS.
# Run from the project folder:   sudo sh scripts/install-linux.sh
set -eu

APP=/opt/meshbot
DATA=/var/lib/meshbot
PORT="${MESHBOT_PORT:-8080}"

if [ "$(id -u)" -ne 0 ]; then
  echo "Rulează cu sudo: sudo sh scripts/install-linux.sh" >&2
  exit 1
fi
SRC="$(cd "$(dirname "$0")/.." && pwd)"

echo "› pachete de sistem"
apt-get update -qq
apt-get install -y -qq python3 python3-venv python3-pip >/dev/null

echo "› utilizatorul meshbot (cu acces la porturile seriale)"
id meshbot >/dev/null 2>&1 || useradd --system --home "$DATA" --shell /usr/sbin/nologin meshbot
usermod -a -G dialout meshbot

echo "› fișierele în $APP"
mkdir -p "$APP" "$DATA"
cp -r "$SRC/meshbot" "$SRC/requirements.txt" "$APP/"
[ -f "$SRC/config.json" ] && cp "$SRC/config.json" "$APP/" || true
chown -R meshbot:meshbot "$DATA"

echo "› mediul Python"
[ -d "$APP/.venv" ] || python3 -m venv "$APP/.venv"
"$APP/.venv/bin/pip" install -q --upgrade pip
"$APP/.venv/bin/pip" install -q -r "$APP/requirements.txt"

echo "› serviciul systemd"
cat > /etc/systemd/system/meshbot.service <<UNIT
[Unit]
Description=MeshBot - private map and bots for MeshCore
After=network-online.target
Wants=network-online.target

[Service]
User=meshbot
Group=meshbot
SupplementaryGroups=dialout
WorkingDirectory=$APP
Environment=MESHBOT_HOST=0.0.0.0
Environment=MESHBOT_PORT=$PORT
Environment=MESHBOT_DATA=$DATA
ExecStart=$APP/.venv/bin/python -m meshbot
Restart=on-failure
RestartSec=5
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=$DATA
PrivateTmp=true

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable meshbot
systemctl restart meshbot          # also picks up the new files when the script runs again, for an update

IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
echo
echo "MeshBot rulează. Deschide în browser:  http://${IP:-localhost}:$PORT"
echo "Jurnal:  journalctl -u meshbot -f"
