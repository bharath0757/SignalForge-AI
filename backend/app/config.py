"""Server-only configuration; offline is the safe, reproducible default."""

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    signalforge_mode: Literal["offline", "live"] = "offline"
    signalforge_market_enabled: bool = False
    gemini_api_key: SecretStr = SecretStr("")
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_max_calls: int = Field(default=8, ge=0, le=12)
    gemini_input_usd_per_million: float = Field(default=0, ge=0)
    gemini_output_usd_per_million: float = Field(default=0, ge=0)
    signalforge_data_dir: Path = Path("runtime")
    signalforge_api_token: SecretStr = SecretStr("")
    signalforge_allowed_origins: str = "http://localhost:3000"
