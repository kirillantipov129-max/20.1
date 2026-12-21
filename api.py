import json
import urllib.error
import urllib.request

API_URL = "https://cbr-xml-daily.ru"


def fetch_rates() -> dict:
    """Загружает курсы валют ЦБ РФ и возвращает словарь курсов."""
    try:
        with urllib.request.urlopen(API_URL, timeout=10) as response:
            raw_data = response.read().decode("utf-8")
            data = json.loads(raw_data)

        valute_dict = data.get("Valute", {})
        rates = {}

        for idx, (code, info) in enumerate(valute_dict.items(), start=1):
            nominal = info.get("Nominal", 1)
            value = info.get("Value", 0.0)
            rates[code] = {
                "id": idx,
                "rate": value / nominal,
            }
        return rates

    except (urllib.error.URLError, json.JSONDecodeError, KeyError, TimeoutError) as e:
        print(f"Ошибка при получении данных от API: {e}")
        return {}
