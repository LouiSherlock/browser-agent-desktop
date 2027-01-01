"""Application configuration persisted in the project-root ``.env`` file."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def _app_root() -> Path:
    """Project root in development; the folder containing the exe when frozen."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


ROOT_DIR = _app_root()
ENV_PATH = ROOT_DIR / ".env"

DEFAULT_MODEL = "deepseek-v4.1-flash"
MODEL_CHOICES = ("deepseek-v4.1-flash", "gpt-6-luna")
DEFAULT_BASE_URL = "https://opencode.ai/inference/go/openai/v1"
DEFAULT_MAX_STEPS = 100

load_dotenv(ENV_PATH)


@dataclass
class AppConfig:
    model: str = DEFAULT_MODEL
    api_key: str = ""
    base_url: str = DEFAULT_BASE_URL
    headless: bool = False
    max_steps: int = DEFAULT_MAX_STEPS
    theme: str = "dark"

    @property
    def is_go_endpoint(self) -> bool:
        """OpenCode Go endpoints require the ``x-opencode-session`` header."""
        return "/inference/go" in self.base_url

    @property
    def is_dark(self) -> bool:
        return self.theme != "light"


def _env_int(name: str, default: int) -> int:
    try:
        return max(1, int(os.getenv(name, str(default))))
    except ValueError:
        return default


def get_config() -> AppConfig:
    return AppConfig(
        model=os.getenv("OPENCODE_MODEL") or DEFAULT_MODEL,
        api_key=os.getenv("OPENCODE_API_KEY", ""),
        base_url=os.getenv("OPENCODE_BASE_URL") or DEFAULT_BASE_URL,
        headless=os.getenv("BROWSER_HEADLESS", "0").strip().lower() in {"1", "true", "yes", "on"},
        max_steps=_env_int("AGENT_MAX_STEPS", DEFAULT_MAX_STEPS),
        theme=_env_theme(),
    )


def _env_theme() -> str:
    value = os.getenv("APP_THEME", "dark").strip().lower()
    return value if value in {"light", "dark", "auto"} else "dark"


def save_config(config: AppConfig) -> None:
    """Update the managed keys in ``.env`` while preserving unrelated entries."""
    values = {
        "OPENCODE_MODEL": config.model.strip(),
        "OPENCODE_API_KEY": config.api_key.strip(),
        "OPENCODE_BASE_URL": config.base_url.strip().rstrip("/"),
        "BROWSER_HEADLESS": "1" if config.headless else "0",
        "AGENT_MAX_STEPS": str(config.max_steps),
        "APP_THEME": config.theme if config.theme in {"light", "dark", "auto"} else "dark",
    }

    lines: list[str] = []
    if ENV_PATH.exists():
        lines = ENV_PATH.read_text(encoding="utf-8").splitlines()

    pending = dict(values)
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key = stripped.split("=", 1)[0].strip()
        if key in pending:
            lines[index] = f"{key}={_format_value(pending.pop(key))}"

    if pending:
        if lines and lines[-1].strip():
            lines.append("")
        lines.extend(f"{key}={_format_value(value)}" for key, value in pending.items())

    ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")

    for key, value in values.items():
        os.environ[key] = value


def _format_value(value: str) -> str:
    if value and not any(ch.isspace() or ch in "#\"'" for ch in value):
        return value
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'
