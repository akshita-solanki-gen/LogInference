import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel


BASE_DIR = Path(__file__).resolve().parent.parent


def _to_bool(value: str | None, default: bool = True) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Settings(BaseModel):
    """Application configuration loaded from environment variables / .env file."""

    # -- JIRA --
    jira_base_url: str
    jira_api_token: str
    jira_verify_ssl: bool = True

    # -- LLM --
    llm_api_key: str
    llm_model: str
    llm_base_url: str
    llm_temperature: float = 0.3
    llm_max_tokens: int = 4096
    llm_timeout_seconds: int = 120

    # -- Fix Service --
    fix_service_url: str = "http://localhost:8000"

    # -- Log Server --
    log_server_url: str = "http://localhost:8000"

    # -- Paths --
    source_mapping_path: Path = BASE_DIR / "Context" / "source-category.json"
    system_prompt_path: Path = BASE_DIR / "Prompt" / "system_prompt.md"
    output_dir: Path = BASE_DIR / "Output"

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv(BASE_DIR / ".env")
        return cls(
            jira_base_url=os.getenv("JIRA_BASE_URL", ""),
            jira_api_token=os.getenv("JIRA_API_TOKEN", ""),
            jira_verify_ssl=_to_bool(os.getenv("JIRA_VERIFY_SSL"), default=True),
            llm_api_key=os.getenv("LLM_API_KEY", ""),
            llm_model=os.getenv("LLM_MODEL", ""),
            llm_base_url=os.getenv("LLM_BASE_URL", ""),
            llm_temperature=float(os.getenv("LLM_TEMPERATURE", "0.3")),
            llm_max_tokens=int(os.getenv("LLM_MAX_TOKENS", "4096")),
            llm_timeout_seconds=int(os.getenv("LLM_TIMEOUT_SECONDS", "120")),
            fix_service_url=os.getenv("FIX_SERVICE_URL", "http://localhost:8000"),
            log_server_url=os.getenv("LOG_SERVER_URL", "http://localhost:8000"),
        )
