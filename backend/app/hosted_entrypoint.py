"""Load Render's private runtime secret file, then start the existing server."""

import os
from pathlib import Path
import sys

path = Path("/etc/secrets/resolve-runtime.env")
if path.is_file():
    for line in path.read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            key, value = line.split("=", 1)
            os.environ[key] = value

os.execvp(sys.argv[1], sys.argv[1:])
