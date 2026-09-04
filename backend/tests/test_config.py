from app.core.config import Settings


def test_canonical_symbol_default() -> None:
    settings = Settings(_env_file=None)
    assert settings.symbol == "BTCUSDC"


def test_default_timeframes_are_configurable() -> None:
    settings = Settings(_env_file=None)
    assert settings.configured_timeframes == ("1m", "5m", "15m", "1h", "4h", "1d")

