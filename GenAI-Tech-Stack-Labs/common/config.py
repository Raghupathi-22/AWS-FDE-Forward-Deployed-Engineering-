"""Central configuration for every lab.

Values come from environment variables or a `.env` file in the repo root.
Pick the backend with GENAI_BACKEND = auto | bedrock | openai | ollama | mock
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_dotenv() -> None:
    env_file = ROOT / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()

BACKEND = os.getenv("GENAI_BACKEND", "auto").lower()

# ---- AWS Bedrock ----
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
AWS_PROFILE = os.getenv("AWS_PROFILE") or None
# Cross-region inference profile IDs start with "us." / "eu." / "apac.".
# Check the Bedrock console -> Model catalog for IDs enabled in your account.
BEDROCK_CHAT_MODEL = os.getenv("BEDROCK_CHAT_MODEL", "us.amazon.nova-lite-v1:0")
BEDROCK_EMBED_MODEL = os.getenv("BEDROCK_EMBED_MODEL", "amazon.titan-embed-text-v2:0")
BEDROCK_GUARDRAIL_ID = os.getenv("BEDROCK_GUARDRAIL_ID", "")
BEDROCK_GUARDRAIL_VERSION = os.getenv("BEDROCK_GUARDRAIL_VERSION", "DRAFT")

# ---- OpenAI ----
OPENAI_CHAT_MODEL = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
OPENAI_EMBED_MODEL = os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-small")

# ---- Ollama (local, free) ----
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_CHAT_MODEL = os.getenv("OLLAMA_CHAT_MODEL", "llama3.2")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")

# Approximate USD price per 1M tokens (input, output). Used only for cost demos.
# Always confirm current prices on the provider's pricing page.
PRICES_PER_MILLION = {
    "us.amazon.nova-micro-v1:0": (0.035, 0.14),
    "us.amazon.nova-lite-v1:0": (0.06, 0.24),
    "us.amazon.nova-pro-v1:0": (0.80, 3.20),
    "us.anthropic.claude-3-5-haiku-20241022-v1:0": (0.80, 4.00),
    "us.anthropic.claude-3-7-sonnet-20250219-v1:0": (3.00, 15.00),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
    "mock-llm": (0.0, 0.0),
}


# Short names you can use instead of long model IDs: --model claude-haiku
# Confirm the IDs enabled in your account: Bedrock console -> Model catalog.
MODEL_ALIASES = {
    "nova-micro": "us.amazon.nova-micro-v1:0",
    "nova-lite": "us.amazon.nova-lite-v1:0",
    "nova-pro": "us.amazon.nova-pro-v1:0",
    "claude-haiku": "us.anthropic.claude-3-5-haiku-20241022-v1:0",
    "claude-sonnet": "us.anthropic.claude-3-7-sonnet-20250219-v1:0",
}


def _cli_value(flag: str) -> str | None:
    """Read `--flag value` or `--flag=value` from the command line."""
    import sys

    for i, arg in enumerate(sys.argv[1:], start=1):
        if arg == flag and i + 1 < len(sys.argv):
            return sys.argv[i + 1]
        if arg.startswith(flag + "="):
            return arg.split("=", 1)[1]
    return None


def requested_backend() -> str:
    """Priority: --backend flag > GENAI_BACKEND env var > auto."""
    return (_cli_value("--backend") or os.getenv("GENAI_BACKEND", "auto")).lower()


def requested_model(explicit: str | None = None) -> str | None:
    """Priority: function argument > --model flag > GENAI_MODEL env var > backend default (None).

    Accepts an alias ("claude-haiku") or a full model ID. Use "backend:model"
    (for example "ollama:llama3.2") to also pick the backend in one string.
    """
    value = explicit or _cli_value("--model") or os.getenv("GENAI_MODEL") or None
    if value and ":" in value and value.split(":", 1)[0] in ("bedrock", "openai", "ollama", "mock"):
        value = value.split(":", 1)[1]
    return MODEL_ALIASES.get(value, value) if value else None


def backend_from_model(explicit: str | None = None) -> str | None:
    """Return the backend named in a "backend:model" string, if any."""
    value = explicit or _cli_value("--model") or os.getenv("GENAI_MODEL") or ""
    prefix = value.split(":", 1)[0]
    return prefix if ":" in value and prefix in ("bedrock", "openai", "ollama", "mock") else None


def price_for(model: str) -> tuple[float, float]:
    return PRICES_PER_MILLION.get(model, (0.0, 0.0))
