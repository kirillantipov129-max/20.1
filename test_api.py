import json
import ssl
import urllib.error
from unittest.mock import MagicMock, patch

from api import fetch_rates


def _mock_response(payload: dict):
    mock_resp = MagicMock()
    mock_resp.read.return_value = json.dumps(payload).encode("utf-8")
    mock_resp.__enter__.return_value = mock_resp
    return mock_resp


def test_fetch_rates_success():
    sample_json = {
        "success": True,
        "Valute": {
            "USD": {"Nominal": 1, "Value": 90.0},
            "EUR": {"Nominal": 1, "Value": 98.0},
        },
    }
    with patch("urllib.request.urlopen", return_value=_mock_response(sample_json)):
        rates = fetch_rates()
        assert "USD" in rates
        assert rates["USD"]["rate"] == 90.0
        assert rates["EUR"]["rate"] == 98.0


def test_fetch_rates_success_without_success_field():
    sample_json = {
        "Valute": {
            "CNY": {"Nominal": 10, "Value": 125.0},
        }
    }
    with patch("urllib.request.urlopen", return_value=_mock_response(sample_json)):
        rates = fetch_rates()
        assert rates["CNY"]["rate"] == 12.5


def test_fetch_rates_http_error():
    err = urllib.error.HTTPError("https://example.com", 500, "Server Error", {}, None)
    with patch("urllib.request.urlopen", side_effect=err):
        assert fetch_rates() == {}


def test_fetch_rates_connection_error():
    err = urllib.error.URLError("Connection refused")
    with patch("urllib.request.urlopen", side_effect=err):
        assert fetch_rates() == {}


def test_fetch_rates_timeout_error():
    with patch("urllib.request.urlopen", side_effect=TimeoutError("Timed out")):
        assert fetch_rates() == {}


def test_fetch_rates_empty_valute():
    sample_json = {"Valute": {}}
    with patch("urllib.request.urlopen", return_value=_mock_response(sample_json)):
        assert fetch_rates() == {}


def test_fetch_rates_malformed_json():
    mock_resp = MagicMock()
    mock_resp.read.return_value = b"{invalid json"
    mock_resp.__enter__.return_value = mock_resp
    with patch("urllib.request.urlopen", return_value=mock_resp):
        assert fetch_rates() == {}


def test_fetch_rates_ssl_error():
    err = urllib.error.URLError(ssl.SSLError("SSL certificate verify failed"))
    with patch("urllib.request.urlopen", side_effect=err):
        assert fetch_rates() == {}
