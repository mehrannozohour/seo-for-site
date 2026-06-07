# Deploy SEO Agent to VPS

## Quick deploy (from your PC)

```powershell
cd f:\_____programing\py\seo-for-site

# 1. Upload project (after SSH works)
scp -r src config main.py requirements.txt pyproject.toml scripts/server-setup.sh .env root@185.84.158.127:/opt/seo-for-site/

# 2. SSH and run setup
ssh root@185.84.158.127
mkdir -p /opt/seo-for-site
cd /opt/seo-for-site
bash scripts/server-setup.sh
```

## Or use deploy script

```powershell
$env:DEPLOY_SSH_PASSWORD="your-password"
python scripts/deploy.py
```

## Service commands (on server)

```bash
systemctl status seo-agent-bot
systemctl restart seo-agent-bot
systemctl stop seo-agent-bot
tail -f /opt/seo-for-site/data/bot_err.log
```

## SSH troubleshooting

If connection fails with "Connection closed" or empty banner:
- Check if sshd is running: `systemctl status sshd`
- Check firewall: `ufw status` / `iptables -L`
- Check fail2ban: `fail2ban-client status sshd`
- Verify SSH port in `/etc/ssh/sshd_config`
