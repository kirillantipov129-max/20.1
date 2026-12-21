from unittest.mock import MagicMock, patch

import pytest

import db
import main
from main import CurrencyConverterApp


@pytest.fixture
def app_instance():
    """Создаёт экземпляр приложения без реальных запросов к БД и сети."""
    with patch("main.init_db"), patch("main.fetch_rates", return_value={}):
        try:
            app = CurrencyConverterApp()
            yield app
            app.destroy()
        except Exception:
            app = MagicMock(spec=CurrencyConverterApp)
            app.loan_var = MagicMock()
            app.loan_time_var = MagicMock()
            app.annual_interest_var = MagicMock()
            app.target_var = MagicMock()
            app.monthly_payment = 0.0
            app.monthly_label = MagicMock()
            app.loan_sum_label = MagicMock()
            app.interest_label = MagicMock()
            app.result_label = MagicMock()
            app.target_entry = {}
            app.is_loan_invalid = lambda val, msg: CurrencyConverterApp.is_loan_invalid(
                app, val, msg
            )
            yield app


def _set_var(var, value: str) -> None:
    """Универсально устанавливает значение и для tk.StringVar, и для MagicMock."""
    if hasattr(var, "set") and not isinstance(var, MagicMock):
        var.set(value)
    else:
        var.get.return_value = value


def test_calculate_loan_success(app_instance):
    _set_var(app_instance.loan_var, "100000")
    _set_var(app_instance.loan_time_var, "12")
    _set_var(app_instance.annual_interest_var, "12")

    with patch("tkinter.messagebox.showerror"):
        CurrencyConverterApp.calculate_loan(app_instance)

    assert round(app_instance.monthly_payment, 2) == 8884.88


def test_calculate_loan_invalid_loan_amount(app_instance):
    _set_var(app_instance.loan_var, "-5000")
    _set_var(app_instance.loan_time_var, "12")
    _set_var(app_instance.annual_interest_var, "12")
    app_instance.monthly_payment = 0.0

    with patch("tkinter.messagebox.showerror") as mock_err:
        CurrencyConverterApp.calculate_loan(app_instance)
        assert mock_err.called
        assert app_instance.monthly_payment == 0.0


def test_convert_success(app_instance):
    app_instance.monthly_payment = 9000.0
    _set_var(app_instance.target_var, "USD")

    with patch.object(main, "get_saved_rate", return_value=90.0), patch.object(
        app_instance.result_label, "config"
    ) as mock_config:
        CurrencyConverterApp.convert(app_instance)
        mock_config.assert_called_with(text="Ежемесячный платеж: 100.00 USD")


def test_convert_none_rate(app_instance):
    app_instance.monthly_payment = 9000.0
    _set_var(app_instance.target_var, "USD")

    with patch.object(main, "get_saved_rate", return_value=None), patch(
        "tkinter.messagebox.showwarning"
    ) as mock_warn:
        CurrencyConverterApp.convert(app_instance)
        assert mock_warn.called


def test_convert_exception(app_instance):
    app_instance.monthly_payment = 9000.0
    _set_var(app_instance.target_var, "USD")

    with patch.object(
        main, "get_saved_rate", side_effect=Exception("Unexpected error")
    ):
        with pytest.raises(Exception):
            CurrencyConverterApp.convert(app_instance)


def test_update_db_success(app_instance):
    mock_rates = {
        "USD": {"id": 1, "rate": 90.0},
        "EUR": {"id": 2, "rate": 98.0},
    }
    mock_save = MagicMock()
    with patch.object(main, "fetch_rates", return_value=mock_rates), patch.object(
        main, "save_rate", mock_save
    ), patch.object(db, "save_rate", mock_save):
        CurrencyConverterApp.update_db(app_instance)
        assert mock_save.call_count == 2


def test_update_db_empty_rates(app_instance):
    mock_save = MagicMock()
    with patch.object(main, "fetch_rates", return_value={}), patch.object(
        main, "save_rate", mock_save
    ), patch.object(db, "save_rate", mock_save):
        CurrencyConverterApp.update_db(app_instance)
        mock_save.assert_not_called()
