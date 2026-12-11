import csv
import json
import re
import tkinter as tk
import uuid
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, ttk


BASE_DIR = Path(__file__).resolve().parent
MENU_FILE = BASE_DIR / "menu.csv"
ORDERS_FILE = BASE_DIR / "orders.csv"

ADDONS = {
    "Дополнительный сыр": 500,
    "Соус": 250,
    "Овощи": 350,
    "Мясо": 900,
    "Хлеб": 200,
}

DEFAULT_MENU = [
    {"name": "Плов с бараниной", "category": "Горячие блюда", "price": 3200, "minutes": 35, "available": "Да", "sizes": "Стандарт;Большая"},
    {"name": "Стейк из говядины", "category": "Горячие блюда", "price": 5900, "minutes": 30, "available": "Да", "sizes": "Стандарт;Большая"},
    {"name": "Курица табака", "category": "Горячие блюда", "price": 3800, "minutes": 40, "available": "Да", "sizes": "Стандарт;Большая"},
    {"name": "Манты с говядиной", "category": "Горячие блюда", "price": 2400, "minutes": 25, "available": "Да", "sizes": "Стандарт;Большая"},
    {"name": "Цезарь с курицей", "category": "Салаты", "price": 2600, "minutes": 15, "available": "Да", "sizes": "Стандарт;Большая"},
    {"name": "Греческий салат", "category": "Салаты", "price": 2100, "minutes": 10, "available": "Да", "sizes": "Стандарт"},
    {"name": "Салат с авокадо", "category": "Салаты", "price": 2800, "minutes": 12, "available": "Нет", "sizes": "Стандарт"},
    {"name": "Борщ", "category": "Супы", "price": 1800, "minutes": 20, "available": "Да", "sizes": "Стандарт;Большая"},
    {"name": "Лагман", "category": "Супы", "price": 2300, "minutes": 25, "available": "Да", "sizes": "Стандарт;Большая"},
    {"name": "Том Ям", "category": "Супы", "price": 3200, "minutes": 30, "available": "Да", "sizes": "Стандарт"},
    {"name": "Чай зелёный", "category": "Напитки", "price": 700, "minutes": 5, "available": "Да", "sizes": "Стандарт;Большая"},
    {"name": "Айран", "category": "Напитки", "price": 900, "minutes": 5, "available": "Да", "sizes": "Стандарт;Большая"},
    {"name": "Лимонад домашний", "category": "Напитки", "price": 1100, "minutes": 8, "available": "Да", "sizes": "Стандарт"},
    {"name": "Чизкейк", "category": "Десерты", "price": 1900, "minutes": 10, "available": "Да", "sizes": "Стандарт"},
    {"name": "Пахлава", "category": "Десерты", "price": 1500, "minutes": 8, "available": "Да", "sizes": "Стандарт"},
    {"name": "Мороженое с ягодами", "category": "Десерты", "price": 1700, "minutes": 7, "available": "Нет", "sizes": "Стандарт"},
]

STATUS_OPTIONS = ["Новый", "Готовится", "Готов", "Передан курьеру", "Доставлен", "Отменён"]


def money(value):
    return f"{value:,.0f} ₸".replace(",", " ")


def validate_phone(phone):
    digits = re.sub(r"\D", "", phone)
    return 10 <= len(digits) <= 15


def validate_email(email):
    return bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email))


def calculate_totals(cart, delivery_method, promo_code):
    dishes = sum(item["base_price"] * item["quantity"] for item in cart)
    addons = sum(item["addons_price"] * item["quantity"] for item in cart)
    subtotal = dishes + addons
    if subtotal >= 20000:
        discount_percent = 10
    elif subtotal >= 10000:
        discount_percent = 5
    else:
        discount_percent = 0

    discount = subtotal * discount_percent / 100
    promo_discount = 0
    promo_valid = promo_code.strip().upper() == "STUDENT"
    if promo_valid:
        promo_discount = subtotal * 5 / 100

    delivery = 1000 if delivery_method == "Доставка курьером" and cart else 0
    total = subtotal - discount - promo_discount + delivery
    return {
        "dishes": dishes,
        "addons": addons,
        "delivery": delivery,
        "discount": discount,
        "promo_discount": promo_discount,
        "promo_valid": promo_valid,
        "total": max(total, 0),
    }


class FoodOrderApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Система заказа еды")
        self.geometry("1100x780")
        self.minsize(900, 650)

        self.menu_items = self.load_menu()
        self.orders = self.load_orders()
        self.cart = []
        self.promo_applied = False

        self._configure_styles()
        self._build_ui()
        self.refresh_menu()
        self.refresh_cart()
        self.refresh_orders()

        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def _configure_styles(self):
        style = ttk.Style(self)
        style.configure("Section.TLabelframe", padding=8)
        style.configure("Section.TLabelframe.Label", font=("Segoe UI", 10, "bold"))
        style.configure("Primary.TButton", font=("Segoe UI", 9, "bold"))

    def _build_ui(self):
        container = ttk.Frame(self, padding=8)
        container.pack(fill=tk.BOTH, expand=True)
        container.columnconfigure(0, weight=3)
        container.columnconfigure(1, weight=2)
        container.rowconfigure(0, weight=3)
        container.rowconfigure(1, weight=2)
        container.rowconfigure(2, weight=2)

        menu_frame = ttk.LabelFrame(container, text="Меню", style="Section.TLabelframe")
        menu_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 4), pady=(0, 4))
        self._build_menu(menu_frame)

        cart_frame = ttk.LabelFrame(container, text="Корзина", style="Section.TLabelframe")
        cart_frame.grid(row=0, column=1, sticky="nsew", padx=(4, 0), pady=(0, 4))
        self._build_cart(cart_frame)

        checkout_frame = ttk.LabelFrame(container, text="Оформление заказа", style="Section.TLabelframe")
        checkout_frame.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=4)
        self._build_checkout(checkout_frame)

        orders_frame = ttk.LabelFrame(container, text="Оформленные заказы", style="Section.TLabelframe")
        orders_frame.grid(row=2, column=0, columnspan=2, sticky="nsew", pady=(4, 0))
        self._build_orders(orders_frame)

    def _build_menu(self, parent):
        filters = ttk.Frame(parent)
        filters.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(filters, text="Поиск:").pack(side=tk.LEFT)
        self.search_var = tk.StringVar()
        ttk.Entry(filters, textvariable=self.search_var, width=22).pack(side=tk.LEFT, padx=(4, 10))
        ttk.Label(filters, text="Категория:").pack(side=tk.LEFT)
        self.category_var = tk.StringVar(value="Все")
        category_values = ["Все"] + sorted({item["category"] for item in self.menu_items})
        ttk.Combobox(filters, textvariable=self.category_var, values=category_values, width=16, state="readonly").pack(side=tk.LEFT, padx=(4, 10))
        ttk.Label(filters, text="Цена до:").pack(side=tk.LEFT)
        self.max_price_var = tk.StringVar()
        ttk.Entry(filters, textvariable=self.max_price_var, width=9).pack(side=tk.LEFT, padx=(4, 10))
        self.available_only_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(filters, text="Только доступные", variable=self.available_only_var).pack(side=tk.LEFT)
        ttk.Button(filters, text="Найти", command=self.refresh_menu).pack(side=tk.RIGHT, padx=(4, 0))
        ttk.Button(filters, text="Показать всё", command=self.reset_filters).pack(side=tk.RIGHT)

        table_frame = ttk.Frame(parent)
        table_frame.pack(fill=tk.BOTH, expand=True)
        columns = ("name", "category", "price", "minutes", "available")
        self.menu_tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=8)
        headings = {
            "name": "Название",
            "category": "Категория",
            "price": "Цена",
            "minutes": "Время приготовления",
            "available": "Наличие",
        }
        widths = {"name": 220, "category": 130, "price": 90, "minutes": 145, "available": 90}
        for column in columns:
            self.menu_tree.heading(column, text=headings[column])
            self.menu_tree.column(column, width=widths[column], anchor=tk.W)
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.menu_tree.yview)
        self.menu_tree.configure(yscrollcommand=scrollbar.set)
        self.menu_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.menu_tree.bind("<Double-1>", lambda _event: self.open_item_dialog())

        actions = ttk.Frame(parent)
        actions.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(actions, text="Выбрать блюдо", command=self.open_item_dialog, style="Primary.TButton").pack(side=tk.RIGHT)

    def _build_cart(self, parent):
        table_frame = ttk.Frame(parent)
        table_frame.pack(fill=tk.BOTH, expand=True)
        columns = ("name", "quantity", "addons", "unit", "cost")
        self.cart_tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=8)
        headings = {
            "name": "Блюдо",
            "quantity": "Количество",
            "addons": "Добавки",
            "unit": "Цена за единицу",
            "cost": "Стоимость",
        }
        widths = {"name": 170, "quantity": 78, "addons": 120, "unit": 105, "cost": 95}
        for column in columns:
            self.cart_tree.heading(column, text=headings[column])
            self.cart_tree.column(column, width=widths[column], anchor=tk.W)
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.cart_tree.yview)
        self.cart_tree.configure(yscrollcommand=scrollbar.set)
        self.cart_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        actions = ttk.Frame(parent)
        actions.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(actions, text="Изменить количество", command=self.edit_cart_item).pack(side=tk.LEFT)
        ttk.Button(actions, text="Удалить", command=self.delete_cart_item).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions, text="Очистить корзину", command=self.clear_cart).pack(side=tk.RIGHT)

    def _build_checkout(self, parent):
        parent.columnconfigure(0, weight=1)
        parent.columnconfigure(1, weight=1)
        parent.columnconfigure(2, weight=1)

        client = ttk.LabelFrame(parent, text="Данные клиента")
        client.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        fields = [
            ("Ф. И. О.", "full_name"),
            ("Телефон", "phone"),
            ("E-mail", "email"),
            ("Адрес доставки", "address"),
        ]
        self.client_vars = {}
        for row, (label, key) in enumerate(fields):
            ttk.Label(client, text=label).grid(row=row, column=0, sticky="w", padx=4, pady=2)
            self.client_vars[key] = tk.StringVar()
            ttk.Entry(client, textvariable=self.client_vars[key]).grid(row=row, column=1, sticky="ew", padx=4, pady=2)
        client.columnconfigure(1, weight=1)
        ttk.Label(client, text="Комментарий").grid(row=4, column=0, sticky="nw", padx=4, pady=2)
        self.comment_text = tk.Text(client, height=3, width=30)
        self.comment_text.grid(row=4, column=1, sticky="ew", padx=4, pady=2)

        options = ttk.LabelFrame(parent, text="Получение и оплата")
        options.grid(row=0, column=1, sticky="nsew", padx=5)
        ttk.Label(options, text="Способ получения").pack(anchor="w")
        self.delivery_var = tk.StringVar(value="")
        for label in ("Доставка курьером", "Самовывоз", "Заказ в заведении"):
            ttk.Radiobutton(options, text=label, variable=self.delivery_var, value=label, command=self.refresh_totals).pack(anchor="w")
        ttk.Label(options, text="Способ оплаты").pack(anchor="w", pady=(5, 0))
        self.payment_var = tk.StringVar(value="")
        ttk.Combobox(options, textvariable=self.payment_var, values=["Наличные", "Банковская карта", "Перевод", "Оплата при получении"], state="readonly").pack(fill=tk.X)

        totals = ttk.LabelFrame(parent, text="Стоимость")
        totals.grid(row=0, column=2, sticky="nsew", padx=(5, 0))
        promo = ttk.Frame(totals)
        promo.pack(fill=tk.X)
        ttk.Label(promo, text="Промокод").pack(side=tk.LEFT)
        self.promo_var = tk.StringVar()
        ttk.Entry(promo, textvariable=self.promo_var, width=12).pack(side=tk.LEFT, padx=4)
        ttk.Button(promo, text="Применить", command=self.apply_promo).pack(side=tk.LEFT)

        self.total_labels = {}
        for key, label in (
            ("dishes", "Блюда"),
            ("addons", "Добавки"),
            ("delivery", "Доставка"),
            ("discount", "Скидка"),
            ("promo_discount", "Промокод"),
            ("total", "ИТОГО"),
        ):
            row = ttk.Frame(totals)
            row.pack(fill=tk.X, pady=1)
            ttk.Label(row, text=label).pack(side=tk.LEFT)
            value = ttk.Label(row, text=money(0))
            value.pack(side=tk.RIGHT)
            self.total_labels[key] = value

        actions = ttk.Frame(parent)
        actions.grid(row=1, column=0, columnspan=3, sticky="e", pady=(6, 0))
        ttk.Button(actions, text="Очистить форму", command=self.clear_form).pack(side=tk.LEFT)
        ttk.Button(actions, text="Оформить заказ", command=self.place_order, style="Primary.TButton").pack(side=tk.LEFT, padx=6)

    def _build_orders(self, parent):
        table_frame = ttk.Frame(parent)
        table_frame.pack(fill=tk.BOTH, expand=True)
        columns = ("number", "client", "composition", "delivery", "payment", "total", "status")
        self.orders_tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=5)
        headings = {
            "number": "Номер",
            "client": "Клиент",
            "composition": "Состав заказа",
            "delivery": "Получение",
            "payment": "Оплата",
            "total": "Сумма",
            "status": "Статус",
        }
        widths = {"number": 145, "client": 160, "composition": 300, "delivery": 150, "payment": 150, "total": 100, "status": 130}
        for column in columns:
            self.orders_tree.heading(column, text=headings[column])
            self.orders_tree.column(column, width=widths[column], anchor=tk.W)
        y_scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.orders_tree.yview)
        x_scroll = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self.orders_tree.xview)
        self.orders_tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        self.orders_tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        actions = ttk.Frame(parent)
        actions.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(actions, text="Просмотр подробностей", command=self.view_order).pack(side=tk.LEFT)
        ttk.Button(actions, text="Изменить заказ", command=self.edit_order).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions, text="Отменить заказ", command=self.cancel_order).pack(side=tk.LEFT)
        ttk.Button(actions, text="Удалить запись", command=self.delete_order).pack(side=tk.RIGHT)

    def load_menu(self):
        if not MENU_FILE.exists():
            self.save_menu(DEFAULT_MENU)
            return [dict(item) for item in DEFAULT_MENU]
        try:
            with MENU_FILE.open("r", encoding="utf-8-sig", newline="") as file:
                rows = list(csv.DictReader(file))
            menu = []
            for row in rows:
                menu.append({
                    "name": row["name"],
                    "category": row["category"],
                    "price": int(row["price"]),
                    "minutes": int(row["minutes"]),
                    "available": row["available"],
                    "sizes": row.get("sizes", "Стандарт"),
                })
            return menu
        except (OSError, csv.Error, KeyError, ValueError) as error:
            messagebox.showerror("Ошибка чтения меню", f"Не удалось загрузить menu.csv:\n{error}")
            return [dict(item) for item in DEFAULT_MENU]

    def save_menu(self, menu=None):
        try:
            with MENU_FILE.open("w", encoding="utf-8-sig", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=["name", "category", "price", "minutes", "available", "sizes"])
                writer.writeheader()
                writer.writerows(menu if menu is not None else self.menu_items)
        except OSError as error:
            messagebox.showerror("Ошибка записи меню", f"Не удалось сохранить menu.csv:\n{error}")

    def load_orders(self):
        if not ORDERS_FILE.exists():
            return []
        try:
            with ORDERS_FILE.open("r", encoding="utf-8-sig", newline="") as file:
                rows = list(csv.DictReader(file))
            orders = []
            for row in rows:
                order = dict(row)
                order["cart"] = json.loads(row["cart"])
                order["totals"] = json.loads(row["totals"])
                order["status"] = row["status"] if row["status"] in STATUS_OPTIONS else "Новый"
                orders.append(order)
            return orders
        except (OSError, csv.Error, KeyError, json.JSONDecodeError) as error:
            messagebox.showerror("Ошибка чтения заказов", f"Не удалось загрузить orders.csv:\n{error}")
            return []

    def save_orders(self):
        try:
            with ORDERS_FILE.open("w", encoding="utf-8-sig", newline="") as file:
                fieldnames = [
                    "number", "created_at", "full_name", "phone", "email", "address",
                    "comment", "delivery", "payment", "promo", "status", "cart", "totals",
                ]
                writer = csv.DictWriter(file, fieldnames=fieldnames)
                writer.writeheader()
                for order in self.orders:
                    row = dict(order)
                    row["cart"] = json.dumps(order["cart"], ensure_ascii=False)
                    row["totals"] = json.dumps(order["totals"], ensure_ascii=False)
                    writer.writerow({key: row.get(key, "") for key in fieldnames})
        except OSError as error:
            messagebox.showerror("Ошибка записи заказов", f"Не удалось сохранить orders.csv:\n{error}")

    def reset_filters(self):
        self.search_var.set("")
        self.category_var.set("Все")
        self.max_price_var.set("")
        self.available_only_var.set(False)
        self.refresh_menu()

    def refresh_menu(self):
        for item in self.menu_tree.get_children():
            self.menu_tree.delete(item)

        search = self.search_var.get().strip().lower()
        category = self.category_var.get()
        try:
            max_price = int(self.max_price_var.get()) if self.max_price_var.get().strip() else None
        except ValueError:
            messagebox.showerror("Ошибка фильтра", "Цена должна быть целым числом.")
            return

        for item in self.menu_items:
            if search and search not in item["name"].lower():
                continue
            if category != "Все" and item["category"] != category:
                continue
            if max_price is not None and item["price"] > max_price:
                continue
            if self.available_only_var.get() and item["available"] != "Да":
                continue
            self.menu_tree.insert(
                "",
                tk.END,
                iid=item["name"],
                values=(item["name"], item["category"], money(item["price"]), item["minutes"], item["available"]),
            )

    def open_item_dialog(self):
        selection = self.menu_tree.selection()
        if not selection:
            messagebox.showwarning("Выбор блюда", "Выберите блюдо из меню.")
            return
        item = next((dish for dish in self.menu_items if dish["name"] == selection[0]), None)
        if not item or item["available"] != "Да":
            messagebox.showerror("Недоступно", "Это блюдо сейчас недоступно.")
            return

        dialog = tk.Toplevel(self)
        dialog.title("Параметры позиции")
        dialog.transient(self)
        dialog.grab_set()
        dialog.resizable(False, False)
        dialog.columnconfigure(1, weight=1)

        ttk.Label(dialog, text=item["name"], font=("Segoe UI", 11, "bold")).grid(row=0, column=0, columnspan=2, pady=(8, 12), padx=12)
        ttk.Label(dialog, text="Количество порций").grid(row=1, column=0, sticky="w", padx=12, pady=4)
        quantity_var = tk.StringVar(value="1")
        ttk.Entry(dialog, textvariable=quantity_var, width=10).grid(row=1, column=1, sticky="w", padx=12, pady=4)

        ttk.Label(dialog, text="Размер порции").grid(row=2, column=0, sticky="w", padx=12, pady=4)
        size_var = tk.StringVar(value=item["sizes"].split(";")[0])
        ttk.Combobox(dialog, textvariable=size_var, values=item["sizes"].split(";"), state="readonly").grid(row=2, column=1, sticky="ew", padx=12, pady=4)

        ttk.Label(dialog, text="Дополнительные ингредиенты").grid(row=3, column=0, columnspan=2, sticky="w", padx=12, pady=(8, 2))
        addon_vars = {}
        for index, (name, price) in enumerate(ADDONS.items(), start=4):
            variable = tk.BooleanVar(value=False)
            addon_vars[name] = variable
            ttk.Checkbutton(dialog, text=f"{name} ({money(price)})", variable=variable).grid(row=index, column=0, columnspan=2, sticky="w", padx=20)

        ttk.Label(dialog, text="Пожелания по приготовлению").grid(row=9, column=0, columnspan=2, sticky="w", padx=12, pady=(8, 2))
        note_text = tk.Text(dialog, height=3, width=36)
        note_text.grid(row=10, column=0, columnspan=2, sticky="ew", padx=12)

        def add():
            try:
                quantity = int(quantity_var.get())
            except ValueError:
                messagebox.showerror("Ошибка количества", "Количество должно быть целым положительным числом.")
                return
            if quantity <= 0:
                messagebox.showerror("Ошибка количества", "Количество должно быть целым положительным числом.")
                return
            selected_addons = [name for name, variable in addon_vars.items() if variable.get()]
            self.add_to_cart(item, quantity, size_var.get(), selected_addons, note_text.get("1.0", tk.END).strip())
            dialog.destroy()

        buttons = ttk.Frame(dialog)
        buttons.grid(row=11, column=0, columnspan=2, sticky="e", padx=12, pady=12)
        ttk.Button(buttons, text="Отмена", command=dialog.destroy).pack(side=tk.LEFT)
        ttk.Button(buttons, text="Добавить в корзину", command=add, style="Primary.TButton").pack(side=tk.LEFT, padx=6)

    def add_to_cart(self, item, quantity, size, addons, note):
        addons_price = sum(ADDONS[name] for name in addons)
        signature = (item["name"], size, tuple(sorted(addons)), note)
        for cart_item in self.cart:
            if cart_item["signature"] == signature:
                cart_item["quantity"] += quantity
                self.refresh_cart()
                return
        self.cart.append({
            "signature": signature,
            "name": item["name"],
            "size": size,
            "base_price": item["price"],
            "addons_price": addons_price,
            "addons": addons,
            "quantity": quantity,
            "note": note,
        })
        self.refresh_cart()

    def refresh_cart(self):
        for item in self.cart_tree.get_children():
            self.cart_tree.delete(item)
        for index, item in enumerate(self.cart):
            addons = ", ".join(item["addons"]) if item["addons"] else "Нет"
            unit = item["base_price"] + item["addons_price"]
            display_name = item["name"] if item["size"] == "Стандарт" else f"{item['name']} ({item['size']})"
            self.cart_tree.insert(
                "",
                tk.END,
                iid=str(index),
                values=(display_name, item["quantity"], addons, money(unit), money(unit * item["quantity"])),
            )
        self.refresh_totals()

    def selected_cart_index(self):
        selection = self.cart_tree.selection()
        if not selection:
            messagebox.showwarning("Корзина", "Выберите позицию в корзине.")
            return None
        return int(selection[0])

    def edit_cart_item(self):
        index = self.selected_cart_index()
        if index is None:
            return
        item = self.cart[index]
        dialog = tk.Toplevel(self)
        dialog.title("Изменение количества")
        dialog.transient(self)
        dialog.grab_set()
        ttk.Label(dialog, text=item["name"]).grid(row=0, column=0, columnspan=2, padx=12, pady=(12, 6))
        ttk.Label(dialog, text="Количество").grid(row=1, column=0, padx=12, pady=6)
        quantity_var = tk.StringVar(value=str(item["quantity"]))
        ttk.Entry(dialog, textvariable=quantity_var, width=10).grid(row=1, column=1, padx=12, pady=6)

        def save():
            try:
                quantity = int(quantity_var.get())
            except ValueError:
                messagebox.showerror("Ошибка количества", "Количество должно быть целым положительным числом.")
                return
            if quantity <= 0:
                messagebox.showerror("Ошибка количества", "Количество должно быть целым положительным числом.")
                return
            item["quantity"] = quantity
            dialog.destroy()
            self.refresh_cart()

        ttk.Button(dialog, text="Сохранить", command=save).grid(row=2, column=0, columnspan=2, pady=12)

    def delete_cart_item(self):
        index = self.selected_cart_index()
        if index is None:
            return
        if messagebox.askyesno("Удаление позиции", "Удалить выбранную позицию из корзины?"):
            del self.cart[index]
            self.refresh_cart()

    def clear_cart(self):
        if not self.cart:
            return
        if messagebox.askyesno("Очистка корзины", "Очистить всю корзину?"):
            self.cart.clear()
            self.refresh_cart()

    def apply_promo(self):
        code = self.promo_var.get().strip()
        if code.upper() != "STUDENT":
            messagebox.showerror("Промокод", "Промокод недействителен.")
            self.promo_applied = False
        else:
            self.promo_applied = True
            messagebox.showinfo("Промокод", "Промокод STUDENT применён: дополнительная скидка 5%.")
        self.refresh_totals()

    def refresh_totals(self):
        totals = calculate_totals(self.cart, self.delivery_var.get(), self.promo_var.get() if self.promo_applied else "")
        for key, label in self.total_labels.items():
            label.configure(text=money(totals[key]))

    def validate_customer(self):
        full_name = self.client_vars["full_name"].get().strip()
        phone = self.client_vars["phone"].get().strip()
        email = self.client_vars["email"].get().strip()
        address = self.client_vars["address"].get().strip()
        if len(full_name.split()) < 2:
            raise ValueError("Укажите корректные Ф. И. О. клиента.")
        if not validate_phone(phone):
            raise ValueError("Укажите корректный номер телефона.")
        if email and not validate_email(email):
            raise ValueError("Укажите корректный адрес электронной почты.")
        if not self.cart:
            raise ValueError("Корзина не должна быть пустой.")
        if not self.delivery_var.get():
            raise ValueError("Выберите способ получения.")
        if not self.payment_var.get():
            raise ValueError("Выберите способ оплаты.")
        if self.delivery_var.get() == "Доставка курьером" and not address:
            raise ValueError("Для доставки необходимо указать адрес.")

    def place_order(self):
        try:
            self.validate_customer()
        except ValueError as error:
            messagebox.showerror("Ошибка оформления", str(error))
            return

        totals = calculate_totals(self.cart, self.delivery_var.get(), self.promo_var.get() if self.promo_applied else "")
        number = f"ORD-{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:6].upper()}"
        order = {
            "number": number,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "full_name": self.client_vars["full_name"].get().strip(),
            "phone": self.client_vars["phone"].get().strip(),
            "email": self.client_vars["email"].get().strip(),
            "address": self.client_vars["address"].get().strip(),
            "comment": self.comment_text.get("1.0", tk.END).strip(),
            "delivery": self.delivery_var.get(),
            "payment": self.payment_var.get(),
            "promo": self.promo_var.get().strip().upper() if self.promo_applied else "",
            "status": "Новый",
            "cart": [dict(item) for item in self.cart],
            "totals": totals,
        }
        self.orders.append(order)
        self.save_orders()
        self.refresh_orders()
        self.show_receipt(order)
        self.clear_form()

    def show_receipt(self, order):
        dialog = tk.Toplevel(self)
        dialog.title("Электронный чек")
        dialog.transient(self)
        dialog.geometry("460x520")
        dialog.minsize(400, 450)
        text = tk.Text(dialog, wrap=tk.WORD, padx=14, pady=14)
        scrollbar = ttk.Scrollbar(dialog, orient=tk.VERTICAL, command=text.yview)
        text.configure(yscrollcommand=scrollbar.set)
        text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        lines = [
            "ЭЛЕКТРОННЫЙ ЧЕК",
            f"Заказ: {order['number']}",
            f"Дата: {order['created_at']}",
            f"Клиент: {order['full_name']}",
            f"Телефон: {order['phone']}",
            "",
            "Состав заказа:",
        ]
        for item in order["cart"]:
            addons = f" ({', '.join(item['addons'])})" if item["addons"] else ""
            lines.append(f"- {item['name']} × {item['quantity']}{addons}: {money((item['base_price'] + item['addons_price']) * item['quantity'])}")
        lines.extend([
            "",
            f"Блюда: {money(order['totals']['dishes'])}",
            f"Добавки: {money(order['totals']['addons'])}",
            f"Доставка: {money(order['totals']['delivery'])}",
            f"Скидка: -{money(order['totals']['discount'])}",
            f"Промокод: -{money(order['totals']['promo_discount'])}",
            f"ИТОГО: {money(order['totals']['total'])}",
            f"Получение: {order['delivery']}",
            f"Оплата: {order['payment']}",
        ])
        text.insert("1.0", "\n".join(lines))
        text.configure(state=tk.DISABLED)

    def refresh_orders(self):
        for item in self.orders_tree.get_children():
            self.orders_tree.delete(item)
        for index, order in enumerate(self.orders):
            composition = ", ".join(f"{item['name']} × {item['quantity']}" for item in order["cart"])
            self.orders_tree.insert(
                "",
                tk.END,
                iid=str(index),
                values=(
                    order["number"],
                    order["full_name"],
                    composition,
                    order["delivery"],
                    order["payment"],
                    money(float(order["totals"]["total"])),
                    order["status"],
                ),
            )

    def selected_order_index(self):
        selection = self.orders_tree.selection()
        if not selection:
            messagebox.showwarning("Заказы", "Выберите заказ.")
            return None
        return int(selection[0])

    def view_order(self):
        index = self.selected_order_index()
        if index is None:
            return
        order = self.orders[index]
        dialog = tk.Toplevel(self)
        dialog.title(f"Заказ {order['number']}")
        dialog.transient(self)
        dialog.geometry("560x520")
        text = tk.Text(dialog, wrap=tk.WORD, padx=14, pady=14)
        text.pack(fill=tk.BOTH, expand=True)
        lines = [
            f"Номер: {order['number']}",
            f"Дата: {order['created_at']}",
            f"Клиент: {order['full_name']}",
            f"Телефон: {order['phone']}",
            f"E-mail: {order['email'] or 'не указан'}",
            f"Адрес: {order['address'] or 'не указан'}",
            f"Комментарий: {order['comment'] or 'нет'}",
            f"Получение: {order['delivery']}",
            f"Оплата: {order['payment']}",
            f"Статус: {order['status']}",
            "",
            "Состав:",
        ]
        for item in order["cart"]:
            addons = f", добавки: {', '.join(item['addons'])}" if item["addons"] else ""
            note = f", пожелание: {item['note']}" if item["note"] else ""
            lines.append(f"- {item['name']} ({item['size']}), {item['quantity']} шт.{addons}{note}")
        lines.extend([
            "",
            f"Блюда: {money(order['totals']['dishes'])}",
            f"Добавки: {money(order['totals']['addons'])}",
            f"Доставка: {money(order['totals']['delivery'])}",
            f"Скидка: {money(order['totals']['discount'])}",
            f"Промокод: {money(order['totals']['promo_discount'])}",
            f"ИТОГО: {money(order['totals']['total'])}",
        ])
        text.insert("1.0", "\n".join(lines))
        text.configure(state=tk.DISABLED)

    def edit_order(self):
        index = self.selected_order_index()
        if index is None:
            return
        order = self.orders[index]
        dialog = tk.Toplevel(self)
        dialog.title("Изменение заказа")
        dialog.transient(self)
        dialog.grab_set()
        dialog.columnconfigure(1, weight=1)

        fields = {}
        for row, (label, key) in enumerate([
            ("Клиент", "full_name"),
            ("Телефон", "phone"),
            ("Адрес", "address"),
        ]):
            ttk.Label(dialog, text=label).grid(row=row, column=0, sticky="w", padx=12, pady=4)
            fields[key] = tk.StringVar(value=order[key])
            ttk.Entry(dialog, textvariable=fields[key]).grid(row=row, column=1, sticky="ew", padx=12, pady=4)

        ttk.Label(dialog, text="Получение").grid(row=3, column=0, sticky="w", padx=12, pady=4)
        delivery_var = tk.StringVar(value=order["delivery"])
        ttk.Combobox(dialog, textvariable=delivery_var, values=["Доставка курьером", "Самовывоз", "Заказ в заведении"], state="readonly").grid(row=3, column=1, sticky="ew", padx=12, pady=4)
        ttk.Label(dialog, text="Оплата").grid(row=4, column=0, sticky="w", padx=12, pady=4)
        payment_var = tk.StringVar(value=order["payment"])
        ttk.Combobox(dialog, textvariable=payment_var, values=["Наличные", "Банковская карта", "Перевод", "Оплата при получении"], state="readonly").grid(row=4, column=1, sticky="ew", padx=12, pady=4)
        ttk.Label(dialog, text="Статус").grid(row=5, column=0, sticky="w", padx=12, pady=4)
        status_var = tk.StringVar(value=order["status"])
        ttk.Combobox(dialog, textvariable=status_var, values=STATUS_OPTIONS, state="readonly").grid(row=5, column=1, sticky="ew", padx=12, pady=4)

        def save():
            if len(fields["full_name"].get().strip().split()) < 2 or not validate_phone(fields["phone"].get().strip()):
                messagebox.showerror("Ошибка заказа", "Проверьте Ф. И. О. и телефон.")
                return
            if delivery_var.get() == "Доставка курьером" and not fields["address"].get().strip():
                messagebox.showerror("Ошибка заказа", "Для доставки необходимо указать адрес.")
                return
            order.update({
                "full_name": fields["full_name"].get().strip(),
                "phone": fields["phone"].get().strip(),
                "address": fields["address"].get().strip(),
                "delivery": delivery_var.get(),
                "payment": payment_var.get(),
                "status": status_var.get(),
            })
            order["totals"] = calculate_totals(order["cart"], order["delivery"], order["promo"])
            self.save_orders()
            self.refresh_orders()
            dialog.destroy()

        ttk.Button(dialog, text="Сохранить", command=save, style="Primary.TButton").grid(row=6, column=0, columnspan=2, pady=12)

    def cancel_order(self):
        index = self.selected_order_index()
        if index is None:
            return
        order = self.orders[index]
        if messagebox.askyesno("Отмена заказа", f"Отменить заказ {order['number']}?"):
            order["status"] = "Отменён"
            self.save_orders()
            self.refresh_orders()

    def delete_order(self):
        index = self.selected_order_index()
        if index is None:
            return
        order = self.orders[index]
        if messagebox.askyesno("Удаление заказа", f"Удалить запись заказа {order['number']}?"):
            del self.orders[index]
            self.save_orders()
            self.refresh_orders()

    def clear_form(self):
        for variable in self.client_vars.values():
            variable.set("")
        self.comment_text.delete("1.0", tk.END)
        self.delivery_var.set("")
        self.payment_var.set("")
        self.promo_var.set("")
        self.promo_applied = False
        self.cart.clear()
        self.refresh_cart()

    def on_close(self):
        self.save_menu()
        self.save_orders()
        self.destroy()


if __name__ == "__main__":
    app = FoodOrderApp()
    app.mainloop()
