"""One-time Compose volume provisioning. Never print credentials."""
import os
from pathlib import Path
import secrets

production = os.getenv("MODE") == "production"
inputs = Path("/input")
keys = Path("/run/keys")
mode = keys / "mode"
expected = "production" if production else "local"
if mode.exists() and mode.read_text() != expected:
    raise SystemExit("Different project mode. Use separate Compose projects.")
mode.write_text(expected)
paths = [Path("/run/pg-key/root"), Path("/run/db-key/app"), keys / "signing", keys / "admin"]
secrets_in = {}
for path in paths:
    source = inputs / path.name
    if production and path.name != "root":
        value = source.read_text().strip()
        if not (32 <= len(value) <= 96 and value.isascii() and value.isalnum()
                and len(set(value)) >= 12):
            raise SystemExit("Production requires independent random alphanumeric secrets.")
        if path.exists() and path.read_text() != value:
            raise SystemExit("Volume differs from provisioned secret. Check project and restore keys.")
    else:
        value = path.read_text() if path.exists() else secrets.token_hex(32)
    if len(value) < 32 or value in secrets_in.values():
        raise SystemExit("Incomplete or repeated key.")
    secrets_in[path] = value

for path, value in secrets_in.items():
    if not path.exists():
        temp = path.with_suffix(".tmp")
        temp.write_text(value)
        temp.replace(path)
    os.chown(path, 10001, 10001)
    os.chmod(path, 0o400 if path.parent == keys else 0o444)
