"""Deploy SEO Agent to remote server via SSH."""

import os
import stat
import sys
from pathlib import Path

import paramiko

HOST = "185.84.158.127"
USER = "root"
PASSWORD = os.environ.get("DEPLOY_SSH_PASSWORD", "")
REMOTE_DIR = "/opt/seo-for-site"
LOCAL_ROOT = Path(__file__).resolve().parent.parent

SKIP_DIRS = {".venv", "__pycache__", ".git", "data", ".pytest_cache", ".mypy_cache"}
SKIP_FILES = {".env", "deploy.py"}


def run(client: paramiko.SSHClient, cmd: str, timeout: int = 600) -> tuple[int, str, str]:
    print(f"$ {cmd}")
    _, stdout, stderr = client.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode("utf-8", errors="replace")
    err = stderr.read().decode("utf-8", errors="replace")
    code = stdout.channel.recv_exit_status()
    if out.strip():
        print(out.rstrip())
    if err.strip():
        print(err.rstrip(), file=sys.stderr)
    return code, out, err


def upload_project(sftp: paramiko.SFTPClient) -> None:
    for root, dirs, files in os.walk(LOCAL_ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        rel = Path(root).relative_to(LOCAL_ROOT)
        remote_path = f"{REMOTE_DIR}/{rel.as_posix()}".replace("\\", "/")
        if rel != Path("."):
            try:
                sftp.stat(remote_path)
            except FileNotFoundError:
                sftp.mkdir(remote_path)
        for fname in files:
            if fname in SKIP_FILES:
                continue
            if fname.endswith((".pyc", ".log")):
                continue
            local_file = Path(root) / fname
            remote_file = f"{remote_path}/{fname}"
            print(f"  upload: {local_file.relative_to(LOCAL_ROOT)}")
            sftp.put(str(local_file), remote_file)


def main() -> None:
    if not PASSWORD:
        print("Set DEPLOY_SSH_PASSWORD env var", file=sys.stderr)
        sys.exit(1)

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    print(f"Connecting to {USER}@{HOST}...")
    try:
        client.connect(HOST, username=USER, password=PASSWORD, timeout=30)
    except Exception as exc:
        print(f"SSH connection failed: {exc}", file=sys.stderr)
        sys.exit(1)

    run(client, f"mkdir -p {REMOTE_DIR}/data/reports")
    run(client, "uname -a && python3 --version 2>/dev/null || python --version")

    sftp = client.open_sftp()
    upload_project(sftp)

    env_file = LOCAL_ROOT / ".env"
    if not env_file.exists():
        print(f"ERROR: {env_file} not found — create it from .env.example", file=sys.stderr)
        sftp.close()
        client.close()
        sys.exit(1)
    env_content = env_file.read_text(encoding="utf-8")
    with sftp.file(f"{REMOTE_DIR}/.env", "w") as f:
        f.write(env_content)
    sftp.chmod(f"{REMOTE_DIR}/.env", stat.S_IRUSR | stat.S_IWUSR)

    sftp.close()

    setup_cmds = f"""
set -e
cd {REMOTE_DIR}
python3 -m venv .venv
.venv/bin/pip install --upgrade pip -q
.venv/bin/pip install -r requirements.txt -q
"""
    code, _, _ = run(client, setup_cmds, timeout=900)
    if code != 0:
        client.close()
        sys.exit(code)

    service = f"""[Unit]
Description=SEO Agent Telegram Bot
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory={REMOTE_DIR}
Environment=PYTHONPATH={REMOTE_DIR}/src
ExecStart={REMOTE_DIR}/.venv/bin/python {REMOTE_DIR}/main.py bot
Restart=always
RestartSec=10
StandardOutput=append:{REMOTE_DIR}/data/bot.log
StandardError=append:{REMOTE_DIR}/data/bot_err.log

[Install]
WantedBy=multi-user.target
"""
    run(client, f"cat > /etc/systemd/system/seo-agent-bot.service << 'EOFSERVICE'\n{service}\nEOFSERVICE")
    run(client, "systemctl daemon-reload")
    run(client, "systemctl enable seo-agent-bot")
    run(client, "systemctl restart seo-agent-bot")
    run(client, "sleep 3 && systemctl status seo-agent-bot --no-pager -l")
    run(client, f"tail -n 15 {REMOTE_DIR}/data/bot_err.log 2>/dev/null || true")

    client.close()
    print("\nDeploy complete!")


if __name__ == "__main__":
    main()
