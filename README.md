# KG_HOSTING

Telegram Python hosting manager starter. It uses Docker containers to run uploaded Python scripts with basic resource limits.

## Important security note
This is a starter project, not a fully audited public hosting platform. Uploaded code is untrusted and can still consume network, disk and other resources. Run it only on a dedicated VPS, keep Docker and the OS updated, restrict bot access, set firewall rules, and never run the bot as root. Docker access is highly privileged. Do not expose this bot publicly until you add stronger isolation, quotas, abuse controls and admin review.

## 1) Create bot token
1. Open Telegram and message `@BotFather`.
2. Use `/newbot`, choose a display name and username.
3. Copy the token. Never share it publicly.

## 2) VPS requirements
Recommended: Ubuntu 22.04/24.04 VPS, 2 CPU / 2 GB RAM minimum for the manager plus small workloads. For 24/7 use a paid VPS; free tiers have capacity/eligibility limits and no uptime guarantee.

Install Docker:
```bash
sudo apt update
sudo apt install -y docker.io python3 python3-venv
sudo systemctl enable --now docker
sudo usermod -aG docker $USER
```
Log out and SSH in again. Check `docker version`.

## 3) Upload project to VPS
Extract ZIP, enter folder:
```bash
unzip KG_HOSTING.zip
cd KG_HOSTING
```
Create virtual environment and install dependencies:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
Configure:
```bash
cp .env.example .env
nano .env
```
Set BOT_TOKEN and ADMIN_ID. Get your Telegram numeric ID from a trusted ID bot. Keep `.env` private:
```bash
chmod 600 .env
```

## 4) Start manually
```bash
source .venv/bin/activate
python main.py
```
Open your bot and send `/start`.

## 5) Keep manager online with systemd
Replace `/opt/KG_HOSTING` with the actual absolute project path and `ubuntu` with your Linux username.
Create:
```bash
sudo nano /etc/systemd/system/kg-hosting.service
```
Paste:
```ini
[Unit]
Description=KG_HOSTING Telegram Manager
After=network-online.target docker.service
Wants=network-online.target
Requires=docker.service

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/opt/KG_HOSTING
EnvironmentFile=/opt/KG_HOSTING/.env
ExecStart=/opt/KG_HOSTING/.venv/bin/python /opt/KG_HOSTING/main.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```
Then:
```bash
sudo systemctl daemon-reload
sudo systemctl enable --now kg-hosting
sudo systemctl status kg-hosting
journalctl -u kg-hosting -f
```

## Uploading user projects
Tap Upload File and send a `.py` document. Optionally send `requirements.txt`, then `/done`. The current template expects the entry file to be named `main.py` inside the container; uploaded Python file is saved as `main.py`.

## Current scope
Working: user registration, upload `.py`, optional requirements.txt, per-user project listing, Docker start/stop/restart, status, logs, CPU/RAM stats.
UI placeholders: subscriptions, backups UI, referrals, alerts, animation preview. Payments and referral rewards are not connected.
