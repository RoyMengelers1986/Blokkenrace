#!/bin/bash
# Installeert de Blokkenrace als dienst die bij het opstarten van de Pi vanzelf start.
# Gebruik:  ./install.sh 4711      (4711 is de docentcode die u zelf kiest)
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
PIN="${1:-}"
if [ -z "$PIN" ]; then read -r -p "Kies een docentcode (3 tot 12 cijfers of letters): " PIN; fi
if ! [[ "$PIN" =~ ^[A-Za-z0-9]{3,12}$ ]]; then echo "De docentcode mag alleen uit 3 tot 12 cijfers of letters bestaan."; exit 1; fi

sudo apt-get update
sudo apt-get install -y python3-aiohttp

sudo tee /etc/systemd/system/blokkenrace.service >/dev/null <<UNIT
[Unit]
Description=Blokkenrace
After=network-online.target
Wants=network-online.target

[Service]
User=$USER
WorkingDirectory=$DIR
ExecStart=/usr/bin/python3 $DIR/server.py --port 80 --pin $PIN
AmbientCapabilities=CAP_NET_BIND_SERVICE
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT

sudo systemctl daemon-reload
sudo systemctl enable --now blokkenrace
sleep 2
sudo systemctl --no-pager status blokkenrace | head -n 12
echo
echo "Klaar. Open op de Pi of een verbonden apparaat: http://$(hostname -I | awk '{print $1}')/"
