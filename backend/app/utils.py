import argparse
import base64
import logging
import os
import sys
from typing import Any
from ascii_colors import ASCIIColors
from app import __version__ as core_version
from app.api import __api_version__ as api_version

DEFAULT_LOG_MAX_BYTES = 10 * 1024 * 1024  # 10 MB
DEFAULT_LOG_BACKUP_COUNT = 5
DEFAULT_LOG_FILENAME = "smarttr.log"
DEFAULT_TIMEOUT = 300


logger = logging.getLogger("smarttr")

def get_env_value(key: str, default: any, val_type: type=str) -> any:
    value = os.getenv(key)
    if value is None:
        return default
    
    if value.lower == 'None':
        return None
    
    if val_type is bool:
        return value.lower() in ("true", "1", "yes", "t", "on")
    
    try:
        return val_type(value)
    except (ValueError, TypeError):
        return default
    

def check_env_file():
    env_path = ".env"
    if not os.path.exists(env_path):
        warning_msg = f"Warning: {env_path} file not found. Using default environment variables."
        ASCIIColors.yellow(warning_msg)

        if sys.stdin.isatty():
            response = input("Do you want to continue? (yes/no): ")
            if response.lower() != "yes":
                ASCIIColors.red("Server startup cancelled")
                return False
    return True


def build_image_content_blocks(raw: bytes, mime: str, path: str, label: str) -> list[dict[str, Any]]:
    """Build native image blocks plus a short text label."""
    b64 = base64.b64encode(raw).decode()
    return [
        {
            "type": "image_url",
            "image_url": {"url": f"data:{mime};base64,{b64}"},
            "_meta": {"path": path},
        },
        {"type": "text", "text": label},
    ]


def show_startup_message(config):
    top_border = "╔══════════════════════════════════════════════════════════════╗"
    bottom_border = "╚══════════════════════════════════════════════════════════════╝"
    width = len(top_border) - 4  # width inside the borders

    line1_text = f"SmartTR Server v{core_version}/{api_version}"
    line2_text = "Simple style conversion service"

    line1 = f"║ {line1_text.center(width)} ║"
    line2 = f"║ {line2_text.center(width)} ║"

    banner = f"""
    {top_border}
    {line1}
    {line2}
    {bottom_border}
    """
    ASCIIColors.cyan(banner)

    # Server Configuration
    ASCIIColors.magenta("\n📡 Server Configuration:")
    ASCIIColors.white("    ├─ Env: ", end="")
    ASCIIColors.yellow(f"{config.ENVIRONMENT}")
    ASCIIColors.white("    ├─ Host: ", end="")
    ASCIIColors.yellow(f"{config.HOST}")
    ASCIIColors.white("    ├─ Port: ", end="")
    ASCIIColors.yellow(f"{config.PORT}")
    ASCIIColors.white("    ├─ Timeout: ", end="")
    ASCIIColors.yellow(f"{config.LLM_TIMEOUT}")
    ASCIIColors.white("    ├─ CORS Origins: ", end="")
    ASCIIColors.yellow(f"{config.all_cors}")
    ASCIIColors.white("    ├─ Log Level: ", end="")
    ASCIIColors.yellow(f"{config.LOG_LEVEL}")
    ASCIIColors.white("    ├─ Log Enabled: ", end="")
    ASCIIColors.yellow(f"{config.LOG_ENABLED}")

    ASCIIColors.green("\n✨ Server starting up...\n")

