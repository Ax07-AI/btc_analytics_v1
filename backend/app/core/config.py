from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the local analytical application."""

    app_env: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"
    symbol: Literal["BTCUSDC"] = Field(default="BTCUSDC", validation_alias="BTC_SYMBOL")
    binance_base_url: str = "https://data-api.binance.vision"
    binance_vision_base_url: str = "https://data.binance.vision"
    binance_timeout_seconds: float = 20.0
    binance_max_retries: int = 5
    btc_timeframes: str = "1m,5m,15m,1h,4h,1d"
    database_url: str = (
        "postgresql+psycopg://btc_analytics:btc_analytics_local@localhost:5432/btc_analytics"
    )
    backend_cors_origins: str = "http://localhost:3000"

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @property
    def cors_origins(self) -> list[str]:
        return [item.strip() for item in self.backend_cors_origins.split(",") if item.strip()]

    @property
    def configured_timeframes(self) -> tuple[str, ...]:
        values = tuple(item.strip() for item in self.btc_timeframes.split(",") if item.strip())
        if not values:
            raise ValueError("BTC_TIMEFRAMES must contain at least one timeframe")
        return values


@lru_cache
def get_settings() -> Settings:
    return Settings()
