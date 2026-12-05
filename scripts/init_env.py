"""Initialize locally-owned environment variables without replacing existing settings."""
import fcntl
import os
from pathlib import Path
import re
import secrets
import stat
import string
import sys


KEYS = (
    "POSTGRES_PASSWORD", "LOCAL_UID", "LOCAL_GID",
    "METABASE_ADMIN_EMAIL", "METABASE_ADMIN_PASSWORD",
)


def initialize_env(path: Path) -> list[str]:
    """Append missing settings only; return their names, never their values."""
    flags = os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW
    fd = os.open(path, flags, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("Environment path must be a regular file")
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "r+b", closefd=False) as env:
            existing = env.read()
            present = set(re.findall(
                rb"(?m)^[ \t]*(?:export[ \t]+)?([A-Za-z_][A-Za-z_0-9]*)[ \t]*=",
                existing,
            ))
            added = [key for key in KEYS if key.encode("ascii") not in present]
            if added:
                alphabet = string.ascii_letters + string.digits + "_-"
                password = [
                    secrets.choice(group) for group in
                    (string.ascii_uppercase, string.ascii_lowercase, string.digits, "_-")
                ]
                password += [secrets.choice(alphabet) for _ in range(20)]
                secrets.SystemRandom().shuffle(password)
                values = {
                    "POSTGRES_PASSWORD": secrets.token_hex(32),
                    "LOCAL_UID": str(os.getuid()),
                    "LOCAL_GID": str(os.getgid()),
                    "METABASE_ADMIN_EMAIL": "admin@churn.local",
                    "METABASE_ADMIN_PASSWORD": "".join(password),
                }
                newline = b"\r\n" if b"\r\n" in existing and b"\n" not in existing.replace(b"\r\n", b"") else b"\n"
                prefix = newline if existing and not existing.endswith(b"\n") else b""
                payload = prefix + b"".join(
                    key.encode("ascii") + b"=" + values[key].encode("ascii") + newline
                    for key in added
                )
                env.seek(0, os.SEEK_END)
                env.write(payload)
            return added
    finally:
        os.close(fd)


if __name__ == "__main__":
    try:
        names = initialize_env(Path(__file__).resolve().parents[1] / ".env")
    except (OSError, ValueError):
        print("Could not initialize environment file.", file=sys.stderr)
        sys.exit(1)
    print(f"Added {len(names)} keys: {', '.join(names) if names else 'none'}")
