import os

from dotenv import load_dotenv

load_dotenv()

#
### Variable functions tests
#

def require_setting(name):
    """
    Read a required value from the environment, or stop with a message that
    names the missing setting.
    """
    value = os.environ.get(name, "").strip()
    if not value:
        raise SystemExit(f"Missing {name}. Set it in .env. See .env.example.")
    return value

def require_port(name):
    """
    Read a required TCP or UDP port from the environment.
    """
    raw = require_setting(name)
    try:
        port = int(raw)
    except ValueError:
        port = 0
    if not 1 <= port <= 65535:
        raise SystemExit(f"{name} must be a whole number from 1 to 65535. It is {raw!r}.")
    return port
