# ⛔ DEPRECATED — DO NOT USE ⛔
# 此文件已废弃。其中的服务器 IP (47.110.93.137) 是旧服务器。
# 正确服务器: root@47.110.93.137 (yorkteam.cn)
# 请使用: bash deploy.sh
# 验证: bash verify.sh
#!/usr/bin/env python3
"""Deploy v6 code to server via SSH.
Usage: python3 deploy_v6.py [server_ip]
Default server: 47.110.93.137

Requires: paramiko (pip install paramiko)
SSH key must be configured for the server.
"""

import os
import sys
import paramiko
import time

SERVER = sys.argv[1] if len(sys.argv) > 1 else "47.110.93.137"
USER = "root"
LOCAL_BASE = os.path.dirname(os.path.abspath(__file__))
REMOTE_DIR = os.environ.get("DEPLOY_PATH", "/opt/talentmatch")

# Files to upload organized by module
MODULES = {
    "agents": [],
    "bot": [],
    "storage": [],
    "pipelines": [],
    "resume_parser": [],
    "job_parser": [],
    "matching": [],
}

ROOT_FILES = ["main.py"]

def collect_files():
    for subdir in MODULES:
        d = os.path.join(LOCAL_BASE, subdir)
        if os.path.isdir(d):
            MODULES[subdir] = [f for f in os.listdir(d) if f.endswith(".py")]

def run_remote(client, cmd, timeout=60):
    stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout)
    status = stdout.channel.recv_exit_status()
    return status, stdout.read().decode(), stderr.read().decode()

def main():
    collect_files()
    
    print("=" * 60)
    print(f"猎头简历智能解析系统 v6 Deployment")
    print(f"Target: {USER}@{SERVER}:{REMOTE_DIR}")
    print(f"Local:  {LOCAL_BASE}")
    print("=" * 60)
    
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    
    try:
        # Connect
        print("\n[1/9] Connecting...")
        client.connect(SERVER, username=USER, timeout=10)
        print("  ✅ Connected")
        
        # Check service
        print("\n[2/9] Current service state...")
        st, out, err = run_remote(client, "systemctl status recruit-bot 2>/dev/null | head -5")
        print(f"  {out[:300]}")
        
        # Backup
        print("\n[3/9] Backing up v5 DB...")
        st, out, err = run_remote(client, f"""
            mkdir -p {REMOTE_DIR}/backups
            TS=$(date +%Y%m%d_%H%M%S)
            cp {REMOTE_DIR}/data/sqlite/recruit.db {REMOTE_DIR}/backups/recruit_v5_${{TS}}.db 2>/dev/null && echo "BACKUP_OK: recruit_v5_${{TS}}.db" || echo "NO_DB_TO_BACKUP"
        """)
        print(f"  {out.strip()}")
        
        # Stop service
        print("\n  Stopping service...")
        run_remote(client, "systemctl stop recruit-bot 2>/dev/null")
        print("  ✅ Service stopped")
        
        # Create dirs
        print("\n[4/9] Creating directories...")
        dirs = [
            f"{REMOTE_DIR}/data/sqlite",
            f"{REMOTE_DIR}/data/uploads",
            f"{REMOTE_DIR}/data/chroma",
        ]
        for subdir in MODULES:
            dirs.append(f"{REMOTE_DIR}/{subdir}")
        dirs.append(f"{REMOTE_DIR}/deploy")
        
        for d in dirs:
            run_remote(client, f"mkdir -p {d}")
        print(f"  ✅ {len(dirs)} directories created")
        
        # Upload files
        print("\n[5/9] Uploading files...")
        sftp = client.open_sftp()
        total = 0
        errors = []
        
        for subdir, files in MODULES.items():
            for fname in files:
                local = os.path.join(LOCAL_BASE, subdir, fname)
                remote = os.path.join(REMOTE_DIR, subdir, fname)
                try:
                    sftp.put(local, remote)
                    total += 1
                except Exception as e:
                    errors.append(f"{subdir}/{fname}: {e}")
        
        for fname in ROOT_FILES:
            local = os.path.join(LOCAL_BASE, fname)
            remote = os.path.join(REMOTE_DIR, fname)
            try:
                sftp.put(local, remote)
                total += 1
            except Exception as e:
                errors.append(f"{fname}: {e}")
        
        # Also upload .env if it exists locally
        local_env = os.path.join(LOCAL_BASE, ".env")
        if os.path.isfile(local_env):
            sftp.put(local_env, os.path.join(REMOTE_DIR, ".env"))
            total += 1
        
        sftp.close()
        
        if errors:
            for e in errors:
                print(f"  ⚠️  {e}")
        print(f"  ✅ {total} files uploaded")
        
        # Install deps
        print("\n[6/9] Installing Python dependencies...")
        st, out, err = run_remote(client, """
            pip3 install fastapi uvicorn chromadb pydantic loguru lark-oapi python-multipart \
                       pdfplumber pypdf python-docx Pillow openai dashscope httpx \
                       2>&1 | grep -E "^(Successfully|ERROR|WARNING)" | head -5
        """, timeout=180)
        print(f"  {out[:300] if out else '  Dependencies installed'}")
        if err:
            print(f"  ⚠️  {err[:200]}")
        
        # Check .env
        print("\n[7/9] Checking configuration...")
        st, out, err = run_remote(client, f"cat {REMOTE_DIR}/.env 2>/dev/null || echo 'NO_ENV_FILE'")
        if "NO_ENV_FILE" in out:
            print("  ⚠️  .env not found - create one:")
            print("      DASHSCOPE_API_KEY=sk-xxx")
            print("      FEISHU_APP_ID=cli_xxx")
            print("      FEISHU_APP_SECRET=xxx")
        else:
            # Show .env but mask secrets
            for line in out.split("\n"):
                if "=" in line:
                    key = line.split("=")[0]
                    val = line.split("=", 1)[1]
                    if len(val) > 8:
                        val = val[:4] + "..." + val[-4:]
                    print(f"    {key}={val}")
                else:
                    print(f"    {line}")
        
        # Restart service
        print("\n[8/9] Restarting service...")
        cmds = [
            "systemctl daemon-reload",
            "systemctl restart recruit-bot 2>/dev/null",
            "sleep 2",
            "systemctl is-active recruit-bot 2>/dev/null || echo 'NOT_RUNNING'",
        ]
        st, out, err = run_remote(client, "; ".join(cmds))
        status = out.strip()
        if "active" in status.lower():
            print(f"  ✅ Service is {status}")
        else:
            print(f"  ⚠️  Service status: {status}")
            st, out, err = run_remote(client, "systemctl status recruit-bot 2>/dev/null | tail -15")
            print(f"  Logs: {out[:500]}")
        
        # Health check
        print("\n[9/9] Health check...")
        time.sleep(2)
        st, out, err = run_remote(client, "curl -s https://yorkteam.cn/health 2>/dev/null || echo 'NO_HEALTH'")
        print(f"  Health: {out[:200]}")
        
        # Stats
        st, out, err = run_remote(client, "curl -s https://yorkteam.cn/api/agents/status 2>/dev/null | python3 -m json.tool 2>/dev/null | head -15 || echo 'Agent status unavailable'")
        print(f"  Agent status: {out[:300]}")
        
        print("\n" + "=" * 60)
        print("Deployment complete!")
        print("=" * 60)
        print("\nNext steps:")
        print("  1. Configure .env with API keys if missing")
        print("  2. Configure Feishu event subscription: https://yorkteam.cn/webhook/event")
        print("  3. Test with: curl https://yorkteam.cn/health")
        print("  4. Verify: curl https://yorkteam.cn/api/agents/status")
        
    except paramiko.AuthenticationException:
        print("\n❌ SSH Authentication failed!")
        print("   Make sure your SSH key is added to the server:")
        print(f"   ssh-copy-id {USER}@{SERVER}")
        print("   Or add this key to ~/.ssh/authorized_keys on the server:")
        os.system("cat ~/.ssh/id_*.pub 2>/dev/null")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        client.close()

if __name__ == "__main__":
    main()
