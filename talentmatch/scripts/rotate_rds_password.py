#!/usr/bin/env python3
"""Rotate Alibaba Cloud RDS password.

This script uses the Alibaba Cloud SDK to update the RDS account password.
Run it after setting the following environment variables:

    ALIBABA_CLOUD_ACCESS_KEY_ID
    ALIBABA_CLOUD_ACCESS_KEY_SECRET

Example:
    python3 scripts/rotate_rds_password.py \
        --instance-id rm-bp12ok9so2ma3i3j7 \
        --account nick0539028287 \
        --new-password "YOUR_NEW_STRONG_PASSWORD"

If you do not have SDK access keys, rotate the password manually in the
Alibaba Cloud RDS console and update the local `.env` file.
"""
from __future__ import annotations

import argparse
import secrets
import sys


def generate_password(length: int = 32) -> str:
    """Generate a URL-safe password."""
    return secrets.token_urlsafe(length)


def rotate_password(instance_id: str, account: str, new_password: str) -> bool:
    """Attempt to rotate RDS password via Alibaba Cloud SDK."""
    try:
        from alibabacloud_rds20140815.client import Client as RdsClient
        from alibabacloud_rds20140815.models import ResetAccountPasswordRequest
        from alibabacloud_tea_openapi.models import Config as OpenApiConfig
    except ImportError:
        print("ERROR: alibabacloud_rds20140815 SDK not installed.")
        print("Install with: pip install alibabacloud_rds20140815")
        return False

    config = OpenApiConfig(
        access_key_id=os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_ID"),
        access_key_secret=os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_SECRET"),
    )
    client = RdsClient(config)
    request = ResetAccountPasswordRequest(
        db_instance_id=instance_id,
        account_name=account,
        account_password=new_password,
    )
    try:
        client.reset_account_password(request)
        print(f"SUCCESS: RDS password rotated for {account}@{instance_id}")
        return True
    except Exception as exc:
        print(f"ERROR: Failed to rotate password: {exc}")
        return False


def update_env_file(path: str, new_password: str) -> None:
    import os as _os
    import re
    if not _os.path.exists(path):
        print(f"WARNING: {path} not found; skipping local .env update")
        return
    content = Path(path).read_text()
    if re.search(r"^RDS_PASSWORD=.*$", content, flags=re.MULTILINE):
        content = re.sub(r"^RDS_PASSWORD=.*$", f"RDS_PASSWORD={new_password}", content, flags=re.MULTILINE)
    else:
        content += f"\nRDS_PASSWORD={new_password}\n"
    Path(path).write_text(content)
    print(f"UPDATED: {path}")


def main():
    import os as _os
    from pathlib import Path

    parser = argparse.ArgumentParser(description="Rotate Alibaba Cloud RDS password")
    parser.add_argument("--instance-id", default="rm-bp12ok9so2ma3i3j7")
    parser.add_argument("--account", default="nick0539028287")
    parser.add_argument("--new-password", default="")
    parser.add_argument("--env-file", default=".env")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    new_password = args.new_password or generate_password()
    print(f"New password generated: {new_password[:4]}{'*' * (len(new_password) - 4)}")

    if args.dry_run:
        print("DRY RUN: would rotate password and update env file")
        return 0

    if not _os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_ID"):
        print("ERROR: ALIBABA_CLOUD_ACCESS_KEY_ID not set")
        return 1

    if not rotate_password(args.instance_id, args.account, new_password):
        return 1

    update_env_file(args.env_file, new_password)
    return 0


if __name__ == "__main__":
    import os
    from pathlib import Path
    sys.exit(main())
