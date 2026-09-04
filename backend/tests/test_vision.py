import hashlib
import io
import zipfile

import httpx

from app.market_data.vision import BinanceVisionArchiveClient


def _archive_bytes() -> bytes:
    row = (
        "1664496000000,19000.00000000,19500.00000000,18500.00000000,19200.00000000,"
        "10.00000000,1664582399999,190000.00000000,100,5.00000000,95000.00000000,0\n"
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("BTCBUSD-1d-2022-09.csv", row)
    return buffer.getvalue()


def test_vision_archive_parses_and_verifies_checksum() -> None:
    payload = _archive_bytes()
    digest = hashlib.sha256(payload).hexdigest()

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(".CHECKSUM"):
            return httpx.Response(200, content=f"{digest}  file.zip\n".encode())
        return httpx.Response(200, content=payload)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with BinanceVisionArchiveClient(client=client) as archive_client:
        rows = archive_client.monthly_klines(
            symbol="BTCBUSD", timeframe="1d", year=2022, month=9
        )

    assert len(rows) == 1
    assert rows[0].symbol == "BTCBUSD"
    assert str(rows[0].close) == "19200.00000000"
