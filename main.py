from datetime import datetime
import tkinter as tk
from tkinter import messagebox, ttk

from api import fetch_rates
from db import get_saved_rate, init_db, save_rate


class CurrencyConverterApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Конвертер валют")
        self.geometry("450x620")
        self.resizable(False, False)

        self.monthly_payment = 0.0

        self.create_widgets()
        init_db()
        self.log("Приложение запущено. База данных инициализирована.")

        self.update_db()

    def create_widgets(self) -> None:
        main_frame = ttk.Frame(self, padding="15")
        main_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main_frame, text="Сумма кредита:").grid(
            row=0, column=0, sticky=tk.W, pady=5
        )
        self.loan_var = tk.StringVar(value="100000.0")
        ttk.Entry(main_frame, textvariable=self.loan_var, width=18).grid(
            row=0, column=1, pady=5, padx=5
        )
        ttk.Label(main_frame, text="RUB").grid(row=0, column=2, sticky=tk.W, pady=5)

        ttk.Label(main_frame, text="Срок кредита:").grid(
            row=1, column=0, sticky=tk.W, pady=5
        )
        self.loan_time_var = tk.StringVar(value="12")
        ttk.Entry(main_frame, textvariable=self.loan_time_var, width=18).grid(
            row=1, column=1, pady=5, padx=5
        )
        ttk.Label(main_frame, text="Мес.").grid(row=1, column=2, sticky=tk.W, pady=5)

        ttk.Label(main_frame, text="Процентная ставка:").grid(
            row=2, column=0, sticky=tk.W, pady=5
        )
        self.annual_interest_var = tk.StringVar(value="17.0")
        ttk.Entry(main_frame, textvariable=self.annual_interest_var, width=18).grid(
            row=2, column=1, pady=5, padx=5
        )
        ttk.Label(main_frame, text="%").grid(row=2, column=2, sticky=tk.W, pady=5)

        ttk.Button(main_frame, text="Рассчитать", command=self.calculate_loan).grid(
            row=3, column=0, columnspan=3, pady=12
        )

        self.monthly_label = ttk.Label(
            main_frame, text="Ежемесячный платеж: 0 RUB", font=("Arial", 10, "bold")
        )
        self.monthly_label.grid(row=4, column=0, columnspan=3, pady=4)

        self.loan_sum_label = ttk.Label(
            main_frame, text="Сумма всех платежей: 0 RUB", font=("Arial", 10, "bold")
        )
        self.loan_sum_label.grid(row=5, column=0, columnspan=3, pady=4)

        self.interest_label = ttk.Label(
            main_frame, text="Начисленные проценты: 0 RUB", font=("Arial", 10, "bold")
        )
        self.interest_label.grid(row=6, column=0, columnspan=3, pady=4)

        ttk.Separator(main_frame, orient="horizontal").grid(
            row=7, column=0, columnspan=3, sticky="ew", pady=12
        )

        ttk.Label(main_frame, text="Базовая валюта:").grid(
            row=8, column=0, sticky=tk.W, pady=5
        )
        self.base_var = tk.StringVar(value="RUB")
        ttk.Label(main_frame, textvariable=self.base_var).grid(
            row=8, column=1, sticky=tk.W, pady=5, padx=5
        )

        ttk.Label(main_frame, text="Целевая валюта:").grid(
            row=9, column=0, sticky=tk.W, pady=5
        )
        self.target_var = tk.StringVar(value="USD")
        self.target_entry = ttk.Combobox(
            main_frame, textvariable=self.target_var, state="readonly", width=15
        )
        self.target_entry["values"] = ("USD", "EUR", "CNY")
        self.target_entry.grid(row=9, column=1, pady=5, padx=5)

        ttk.Button(main_frame, text="Конвертировать", command=self.convert).grid(
            row=10, column=0, columnspan=3, pady=10
        )

        self.result_label = ttk.Label(main_frame, text="", font=("Arial", 10, "bold"))
        self.result_label.grid(row=11, column=0, columnspan=3, pady=5)

        ttk.Button(main_frame, text="Обновить курсы", command=self.update_db).grid(
            row=12, column=0, columnspan=3, pady=8
        )

        self.log_text = tk.Text(
            main_frame, height=8, width=50, state=tk.DISABLED, font=("Consolas", 9)
        )
        self.log_text.grid(row=13, column=0, columnspan=3, pady=10)

    def log(self, message: str) -> None:
        """Выводит сообщение с временной меткой в текстовое поле лога."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def is_loan_invalid(self, value: float, message: str) -> bool:
        """Проверяет, что значение <= 0. Возвращает True, если данные некорректны."""
        if value <= 0:
            self.log(f"Ошибка ввода: {message}")
            messagebox.showerror("Ошибка", message)
            return True
        return False

    def calculate_loan(self) -> None:
        """Рассчитывает аннуитетный ежемесячный платёж, общую сумму и переплату."""
        try:
            loan_amount = float(self.loan_var.get().replace(",", "."))
            months = int(self.loan_time_var.get())
            annual_rate = float(self.annual_interest_var.get().replace(",", "."))
        except ValueError:
            msg = "Введите корректные числовые значения для кредита."
            self.log(f"Ошибка: {msg}")
            messagebox.showerror("Ошибка", msg)
            return

        if (
            self.is_loan_invalid(loan_amount, "Сумма кредита должна быть больше 0")
            or self.is_loan_invalid(months, "Срок кредита должен быть больше 0")
            or self.is_loan_invalid(
                annual_rate, "Процентная ставка должна быть больше 0"
            )
        ):
            return

        monthly_rate = (annual_rate / 100) / 12
        monthly_payment = (
            loan_amount
            * (monthly_rate * (1 + monthly_rate) ** months)
            / ((1 + monthly_rate) ** months - 1)
        )

        total_payment = monthly_payment * months
        overpayment = total_payment - loan_amount

        self.monthly_payment = monthly_payment

        self.monthly_label.config(text=f"Ежемесячный платеж: {monthly_payment:.2f} RUB")
        self.loan_sum_label.config(text=f"Сумма всех платежей: {total_payment:.2f} RUB")
        self.interest_label.config(text=f"Начисленные проценты: {overpayment:.2f} RUB")

        self.log(f"Кредит рассчитан: платёж {monthly_payment:.2f} RUB/мес.")

    def convert(self) -> None:
        """Конвертирует ежемесячный платёж из RUB в выбранную валюту, беря курс из БД."""
        if self.monthly_payment <= 0:
            self.calculate_loan()
            if self.monthly_payment <= 0:
                return

        target_currency = self.target_var.get()
        if not target_currency:
            self.log("Ошибка: целевая валюта не выбрана.")
            return

        rate = get_saved_rate(target_currency)
        if rate is None or rate <= 0:
            msg = f"Курс для валюты {target_currency} не найден в БД. Нажмите 'Обновить курсы'."
            self.log(msg)
            messagebox.showwarning("Внимание", msg)
            return

        converted_amount = self.monthly_payment / rate
        self.result_label.config(
            text=f"Ежемесячный платеж: {converted_amount:.2f} {target_currency}"
        )
        self.log(
            f"Конвертация: {self.monthly_payment:.2f} RUB -> {converted_amount:.2f} {target_currency} (курс: {rate:.4f})"
        )

    def update_db(self) -> None:
        """Запрашивает свежие курсы через API и обновляет записи в SQLite."""
        self.log("Запрос актуальных курсов валют с сервера ЦБ...")
        rates = fetch_rates()

        if not rates:
            self.log(
                "Не удалось получить курсы валют. Проверьте подключение к интернету."
            )
            return

        for currency_code, info in rates.items():
            save_rate(info["id"], currency_code, info["rate"])

        available_currencies = sorted(rates.keys())
        self.target_entry["values"] = available_currencies
        if (
            self.target_var.get() not in available_currencies
            and "USD" in available_currencies
        ):
            self.target_var.set("USD")

        self.log(
            f"База данных обновлена. Загружено валют: {len(available_currencies)}."
        )


if __name__ == "__main__":
    app = CurrencyConverterApp()
    app.mainloop()
