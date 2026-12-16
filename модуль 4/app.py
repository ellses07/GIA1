import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from tkinter import filedialog
import pyodbc
import os
from datetime import datetime
from PIL import Image
from PIL import ImageTk

BG_COLOR = "#F2F7FA"
ACCENT_COLOR = "#245C78"
TEXT_COLOR = "#000000"
DISCOUNT_BG = "#D9EAD3"
NO_STOCK_BG = "#D9D9D9"
OLD_PRICE_COLOR = "#C00000"
FONT_MAIN = ("Arial", 12)
FONT_BOLD = ("Arial", 12, "bold")
FONT_TITLE = ("Arial", 14, "bold")


def get_db_connection():
    conn_str = (
        r'DRIVER={ODBC Driver 17 for SQL Server};'
        r'SERVER=.\SQLEXPRESS;'
        r'DATABASE=PixelDB;'
        r'Trusted_Connection=yes;'
    )
    return pyodbc.connect(conn_str)


def patch_database(conn):
    cur = conn.cursor()
    cur.execute("IF COL_LENGTH('Products', 'ProductID') IS NULL ALTER TABLE Products ADD ProductID INT NULL")
    cur.execute("SELECT Article FROM Products WHERE ProductID IS NULL ORDER BY Article")
    rows = cur.fetchall()
    if rows:
        cur.execute("SELECT ISNULL(MAX(ProductID), 0) FROM Products")
        current_max = cur.fetchone()[0]
        for row in rows:
            current_max = current_max + 1
            cur.execute("UPDATE Products SET ProductID = ? WHERE Article = ?", (current_max, row[0]))
    conn.commit()


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("ООО Пиксель - Авторизация")
        self.root.geometry("400x380")
        self.root.configure(bg=BG_COLOR)
        if os.path.exists("icon.ico"):
            self.root.iconbitmap("icon.ico")

        try:
            self.conn = get_db_connection()
            patch_database(self.conn)
            self.cursor = self.conn.cursor()
        except Exception as e:
            messagebox.showerror("Ошибка БД", f"Не удалось подключиться к базе:\n{e}")
            self.root.destroy()
            return

        self.create_login_ui()

    def create_login_ui(self):
        if os.path.exists("logo.png"):
            img = Image.open("logo.png")
            img.thumbnail((150, 50))
            self.logo_img = ImageTk.PhotoImage(img)
            tk.Label(self.root, image=self.logo_img, bg=BG_COLOR).pack(pady=10)
        else:
            tk.Label(self.root, text="ЛОГОТИП", font=FONT_TITLE, bg=BG_COLOR).pack(pady=10)

        tk.Label(self.root, text="Логин:", bg=BG_COLOR, font=FONT_MAIN).pack()
        self.entry_login = tk.Entry(self.root, font=FONT_MAIN)
        self.entry_login.pack(pady=5)

        tk.Label(self.root, text="Пароль:", bg=BG_COLOR, font=FONT_MAIN).pack()
        self.entry_password = tk.Entry(self.root, show="*", font=FONT_MAIN)
        self.entry_password.pack(pady=5)

        btn_login = tk.Button(self.root, text="Войти", bg=ACCENT_COLOR, fg="white", font=FONT_BOLD, command=self.login)
        btn_login.pack(pady=10)
        btn_guest = tk.Button(self.root, text="Войти как гость", bg="grey", fg="white", font=FONT_BOLD, command=lambda: self.open_main_window("Гость", 0))
        btn_guest.pack()

    def login(self):
        login = self.entry_login.get().strip()
        pwd = self.entry_password.get().strip()
        try:
            self.cursor.execute("SELECT FullName, RoleID FROM Users WHERE Login=? AND Password=?", (login, pwd))
            user = self.cursor.fetchone()
            if user:
                self.open_main_window(user[0], user[1])
            else:
                messagebox.showerror("Ошибка входа", "Неверный логин или пароль!")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка запроса к БД: {e}")

    def open_main_window(self, fullname, role_id):
        self.root.destroy()
        self.main_win = tk.Tk()
        self.main_win.title("ООО Пиксель - Каталог товаров")
        self.main_win.geometry("1100x750")
        self.main_win.configure(bg=BG_COLOR)
        if os.path.exists("icon.ico"):
            self.main_win.iconbitmap("icon.ico")

        self.fullname = fullname
        self.role_id = role_id
        self.active_product_form = None
        self.active_orders_win = None
        self.images_list = []
        self.all_products = []

        header = tk.Frame(self.main_win, bg=ACCENT_COLOR, height=60)
        header.pack(fill=tk.X)

        if os.path.exists("logo.png"):
            logo_img = Image.open("logo.png")
            logo_img.thumbnail((120, 40))
            self.header_logo = ImageTk.PhotoImage(logo_img)
            tk.Label(header, image=self.header_logo, bg=ACCENT_COLOR).pack(side=tk.LEFT, padx=10)

        tk.Label(header, text="Каталог товаров", bg=ACCENT_COLOR, fg="white", font=FONT_TITLE).pack(side=tk.LEFT, padx=10)
        btn_logout = tk.Button(header, text="Выход", bg="white", fg=ACCENT_COLOR, font=FONT_BOLD, command=lambda: self.logout(self.main_win))
        btn_logout.pack(side=tk.RIGHT, padx=10, pady=10)
        tk.Label(header, text=fullname, bg=ACCENT_COLOR, fg="white", font=FONT_BOLD).pack(side=tk.RIGHT, padx=10)

        if self.role_id in (1, 2):
            btn_orders = tk.Button(header, text="Заказы", bg="white", fg=ACCENT_COLOR, font=FONT_BOLD, command=self.open_orders_window)
            btn_orders.pack(side=tk.LEFT, padx=20)

        if self.role_id == 1:
            btn_add = tk.Button(header, text="Добавить товар", bg="white", fg=ACCENT_COLOR, font=FONT_BOLD, command=lambda: self.open_product_form(None))
            btn_add.pack(side=tk.LEFT, padx=5)

        if self.role_id in (1, 2):
            filter_frame = tk.Frame(self.main_win, bg=BG_COLOR, pady=10, padx=10)
            filter_frame.pack(fill=tk.X)

            tk.Label(filter_frame, text="Поиск:", bg=BG_COLOR, font=FONT_MAIN).pack(side=tk.LEFT)
            self.search_var = tk.StringVar()
            self.search_var.trace_add("write", lambda *args: self.apply_filters())
            entry_search = tk.Entry(filter_frame, textvariable=self.search_var, font=FONT_MAIN, width=25)
            entry_search.pack(side=tk.LEFT, padx=5)

            tk.Label(filter_frame, text="Скидка:", bg=BG_COLOR, font=FONT_MAIN).pack(side=tk.LEFT, padx=(15, 0))
            self.filter_var = tk.StringVar(value="Все диапазоны")
            filter_cb = ttk.Combobox(filter_frame, textvariable=self.filter_var, state="readonly", font=FONT_MAIN, width=18)
            filter_cb['values'] = ("Все диапазоны", "0–9,99%", "10–19,99%", "20% и более")
            filter_cb.pack(side=tk.LEFT, padx=5)
            filter_cb.bind("<<ComboboxSelected>>", lambda e: self.apply_filters())

            tk.Label(filter_frame, text="Сортировка:", bg=BG_COLOR, font=FONT_MAIN).pack(side=tk.LEFT, padx=(15, 0))
            self.sort_var = tk.StringVar(value="Без сортировки")
            sort_cb = ttk.Combobox(filter_frame, textvariable=self.sort_var, state="readonly", font=FONT_MAIN, width=18)
            sort_cb['values'] = ("Без сортировки", "Цена ↑", "Цена ↓", "Остаток ↑", "Остаток ↓")
            sort_cb.pack(side=tk.LEFT, padx=5)
            sort_cb.bind("<<ComboboxSelected>>", lambda e: self.apply_filters())

        self.canvas = tk.Canvas(self.main_win, bg=BG_COLOR)
        scrollbar = tk.Scrollbar(self.main_win, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg=BG_COLOR)
        self.scrollable_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.load_products_from_db()
        self.apply_filters()
        self.main_win.mainloop()

    def logout(self, window):
        window.destroy()
        root = tk.Tk()
        App(root)

    def load_products_from_db(self):
        try:
            self.cursor.execute('''
                SELECT p.ProductID, p.Article, p.Name, c.CategoryName, p.Description,
                       m.ManufacturerName, s.SupplierName, p.Price, p.Unit, p.Stock, p.Discount, p.PhotoPath
                FROM Products p
                JOIN Categories c ON p.CategoryID = c.CategoryID
                JOIN Manufacturers m ON p.ManufacturerID = m.ManufacturerID
                JOIN Suppliers s ON p.SupplierID = s.SupplierID
            ''')
            self.all_products = self.cursor.fetchall()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить товары: {e}")
            self.all_products = []

    def apply_filters(self):
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        self.images_list.clear()
        data = list(self.all_products)

        if self.role_id in (1, 2):
            query = self.search_var.get().strip().lower()
            if query:
                terms = query.split()
                filtered = []
                for row in data:
                    text_pool = " ".join(str(x).lower() for x in [row[1], row[2], row[3], row[4], row[5], row[6], row[8]])
                    if all(term in text_pool for term in terms):
                        filtered.append(row)
                data = filtered

            flt = self.filter_var.get()
            if flt == "0–9,99%":
                data = [r for r in data if 0 <= float(r[10]) <= 9.99]
            elif flt == "10–19,99%":
                data = [r for r in data if 10 <= float(r[10]) <= 19.99]
            elif flt == "20% и более":
                data = [r for r in data if float(r[10]) >= 20]

            srt = self.sort_var.get()
            if srt == "Цена ↑":
                data.sort(key=lambda r: float(r[7]))
            elif srt == "Цена ↓":
                data.sort(key=lambda r: float(r[7]), reverse=True)
            elif srt == "Остаток ↑":
                data.sort(key=lambda r: int(r[9]))
            elif srt == "Остаток ↓":
                data.sort(key=lambda r: int(r[9]), reverse=True)

        for prod in data:
            self.create_product_card(self.scrollable_frame, prod)

    def create_product_card(self, parent, prod):
        prod_id, article, name, cat, desc, man, sup, price, unit, stock, discount, photo = prod

        if stock == 0:
            row_bg = NO_STOCK_BG
        elif discount > 20:
            row_bg = DISCOUNT_BG
        else:
            row_bg = BG_COLOR

        frame = tk.Frame(parent, bg=row_bg, pady=10, padx=10, relief=tk.RIDGE, bd=1)
        frame.pack(fill=tk.X, padx=10, pady=5)

        img_path = "picture.png"
        if photo and os.path.exists(photo):
            img_path = photo
        try:
            img = Image.open(img_path)
            img.thumbnail((300, 200))
            tk_img = ImageTk.PhotoImage(img)
            self.images_list.append(tk_img)
            tk.Label(frame, image=tk_img, bg=row_bg).pack(side=tk.LEFT, padx=10)
        except Exception:
            tk.Label(frame, text="[НЕТ ФОТО]", bg=row_bg, width=15).pack(side=tk.LEFT, padx=10)

        info_frame = tk.Frame(frame, bg=row_bg)
        info_frame.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)

        tk.Label(info_frame, text=f"{cat} | {name}", font=FONT_BOLD, bg=row_bg).pack(anchor="w")
        tk.Label(info_frame, text=f"Артикул: {article}", font=FONT_MAIN, bg=row_bg).pack(anchor="w")
        tk.Label(info_frame, text=f"{desc}", font=FONT_MAIN, bg=row_bg).pack(anchor="w")
        tk.Label(info_frame, text=f"{man}; {sup}", font=FONT_MAIN, bg=row_bg).pack(anchor="w")
        tk.Label(info_frame, text=f"Остаток: {stock} {unit}", font=FONT_MAIN, bg=row_bg).pack(anchor="w")

        price_frame = tk.Frame(frame, bg=row_bg)
        price_frame.pack(side=tk.RIGHT, padx=10)

        if discount > 0:
            lbl_old = tk.Label(price_frame, text=f"{price:.2f} руб.", font=("Arial", 12, "overstrike"), fg=OLD_PRICE_COLOR, bg=row_bg)
            lbl_old.pack(anchor="e")
            new_price = price * (1 - discount / 100)
            lbl_new = tk.Label(price_frame, text=f"{new_price:.2f} руб.", font=FONT_BOLD, fg=TEXT_COLOR, bg=row_bg)
            lbl_new.pack(anchor="e")
            lbl_disc = tk.Label(price_frame, text=f"Скидка: {discount}%", font=FONT_MAIN, fg=TEXT_COLOR, bg=row_bg)
            lbl_disc.pack(anchor="e")
        else:
            lbl_price = tk.Label(price_frame, text=f"{price:.2f} руб.", font=FONT_BOLD, fg=TEXT_COLOR, bg=row_bg)
            lbl_price.pack(anchor="e")

        if self.role_id == 1:
            btn_frame = tk.Frame(frame, bg=row_bg)
            btn_frame.pack(side=tk.RIGHT, padx=10)
            btn_edit = tk.Button(btn_frame, text="Изменить", bg=ACCENT_COLOR, fg="white", font=FONT_MAIN, command=lambda p=prod: self.open_product_form(p))
            btn_edit.pack(pady=2)
            btn_del = tk.Button(btn_frame, text="Удалить", bg=OLD_PRICE_COLOR, fg="white", font=FONT_MAIN, command=lambda p=prod: self.delete_product(p))
            btn_del.pack(pady=2)

    def open_product_form(self, product_data):
        if self.active_product_form is not None and self.active_product_form.winfo_exists():
            messagebox.showwarning("Внимание", "Окно редактирования уже открыто!", parent=self.main_win)
            self.active_product_form.lift()
            return

        form = tk.Toplevel(self.main_win)
        self.active_product_form = form
        is_edit = product_data is not None
        if is_edit:
            form.title("Редактирование товара")
        else:
            form.title("Добавление товара")
        form.geometry("500x680")
        form.configure(bg=BG_COLOR)
        form.protocol("WM_DELETE_WINDOW", lambda: self.close_product_form(form))

        self.cursor.execute("SELECT CategoryID, CategoryName FROM Categories")
        self.cats = self.cursor.fetchall()
        self.cursor.execute("SELECT ManufacturerID, ManufacturerName FROM Manufacturers")
        self.mans = self.cursor.fetchall()
        self.cursor.execute("SELECT SupplierID, SupplierName FROM Suppliers")
        self.sups = self.cursor.fetchall()

        fields = {}

        if is_edit:
            tk.Label(form, text="ID (только чтение):", bg=BG_COLOR, font=FONT_MAIN).pack(anchor="w", padx=20, pady=(10, 0))
            e_id = tk.Entry(form, font=FONT_MAIN)
            e_id.insert(0, str(product_data[0]))
            e_id.config(state="readonly")
            e_id.pack(fill=tk.X, padx=20)

        tk.Label(form, text="Артикул (уникальный):", bg=BG_COLOR, font=FONT_MAIN).pack(anchor="w", padx=20, pady=(10, 0))
        e_art = tk.Entry(form, font=FONT_MAIN)
        if is_edit:
            e_art.insert(0, product_data[1])
            e_art.config(state="readonly")
        e_art.pack(fill=tk.X, padx=20)
        fields['article'] = e_art

        tk.Label(form, text="Наименование:", bg=BG_COLOR, font=FONT_MAIN).pack(anchor="w", padx=20)
        e_name = tk.Entry(form, font=FONT_MAIN)
        if is_edit:
            e_name.insert(0, product_data[2])
        e_name.pack(fill=tk.X, padx=20)
        fields['name'] = e_name

        tk.Label(form, text="Категория:", bg=BG_COLOR, font=FONT_MAIN).pack(anchor="w", padx=20)
        cb_cat = ttk.Combobox(form, values=[c[1] for c in self.cats], state="readonly", font=FONT_MAIN)
        if is_edit:
            cb_cat.set(product_data[3])
        cb_cat.pack(fill=tk.X, padx=20)
        fields['cat'] = cb_cat

        tk.Label(form, text="Описание:", bg=BG_COLOR, font=FONT_MAIN).pack(anchor="w", padx=20)
        e_desc = tk.Entry(form, font=FONT_MAIN)
        if is_edit:
            e_desc.insert(0, product_data[4])
        e_desc.pack(fill=tk.X, padx=20)
        fields['desc'] = e_desc

        tk.Label(form, text="Производитель:", bg=BG_COLOR, font=FONT_MAIN).pack(anchor="w", padx=20)
        cb_man = ttk.Combobox(form, values=[m[1] for m in self.mans], state="readonly", font=FONT_MAIN)
        if is_edit:
            cb_man.set(product_data[5])
        cb_man.pack(fill=tk.X, padx=20)
        fields['man'] = cb_man

        tk.Label(form, text="Поставщик:", bg=BG_COLOR, font=FONT_MAIN).pack(anchor="w", padx=20)
        cb_sup = ttk.Combobox(form, values=[s[1] for s in self.sups], state="readonly", font=FONT_MAIN)
        if is_edit:
            cb_sup.set(product_data[6])
        cb_sup.pack(fill=tk.X, padx=20)
        fields['sup'] = cb_sup

        tk.Label(form, text="Цена (руб.):", bg=BG_COLOR, font=FONT_MAIN).pack(anchor="w", padx=20)
        e_price = tk.Entry(form, font=FONT_MAIN)
        if is_edit:
            e_price.insert(0, str(product_data[7]))
        e_price.pack(fill=tk.X, padx=20)
        fields['price'] = e_price

        tk.Label(form, text="Единица измерения:", bg=BG_COLOR, font=FONT_MAIN).pack(anchor="w", padx=20)
        e_unit = tk.Entry(form, font=FONT_MAIN)
        if is_edit:
            e_unit.insert(0, product_data[8])
        else:
            e_unit.insert(0, "шт.")
        e_unit.pack(fill=tk.X, padx=20)
        fields['unit'] = e_unit

        tk.Label(form, text="Количество на складе (целое):", bg=BG_COLOR, font=FONT_MAIN).pack(anchor="w", padx=20)
        e_stock = tk.Entry(form, font=FONT_MAIN)
        if is_edit:
            e_stock.insert(0, str(product_data[9]))
        e_stock.pack(fill=tk.X, padx=20)
        fields['stock'] = e_stock

        tk.Label(form, text="Действующая скидка (0-100%):", bg=BG_COLOR, font=FONT_MAIN).pack(anchor="w", padx=20)
        e_disc = tk.Entry(form, font=FONT_MAIN)
        if is_edit:
            e_disc.insert(0, str(product_data[10]))
        e_disc.pack(fill=tk.X, padx=20)
        fields['disc'] = e_disc

        if is_edit:
            current_photo = [product_data[11]]
        else:
            current_photo = [None]

        lbl_photo = tk.Label(form, text=f"Фото: {current_photo[0] or 'нет'}", bg=BG_COLOR, font=FONT_MAIN)
        lbl_photo.pack(anchor="w", padx=20, pady=(5, 0))

        def select_photo():
            path = filedialog.askopenfilename(filetypes=[("Images", "*.png;*.jpg;*.jpeg")])
            if not path:
                return
            try:
                img = Image.open(path)
                img.thumbnail((300, 200))
                os.makedirs("images", exist_ok=True)
                filename = f"images/photo_{datetime.now().strftime('%Y%m%d%H%M%S')}.png"
                img.save(filename)
                current_photo[0] = filename
                lbl_photo.config(text=f"Выбрано: {filename}")
            except Exception as e:
                messagebox.showerror("Ошибка фото", f"Не удалось обработать фото: {e}", parent=form)

        btn_photo = tk.Button(form, text="Выбрать / Заменить фото", bg=ACCENT_COLOR, fg="white", font=FONT_MAIN, command=select_photo)
        btn_photo.pack(pady=5)

        def save_product():
            try:
                art = fields['article'].get().strip()
                name = fields['name'].get().strip()
                desc = fields['desc'].get().strip()
                unit = fields['unit'].get().strip()
                price = float(fields['price'].get().replace(',', '.'))
                stock = int(fields['stock'].get())
                disc = float(fields['disc'].get().replace(',', '.'))

                if not art or not name or not unit:
                    raise ValueError("Заполните артикул, наименование и ед. изм.!")
                if price < 0 or stock < 0 or disc < 0 or disc > 100:
                    raise ValueError("Цена и остаток >= 0; скидка от 0 до 100!")

                cat_id = [c[0] for c in self.cats if c[1] == fields['cat'].get()][0]
                man_id = [m[0] for m in self.mans if m[1] == fields['man'].get()][0]
                sup_id = [s[0] for s in self.sups if s[1] == fields['sup'].get()][0]

                if not is_edit:
                    self.cursor.execute("SELECT 1 FROM Products WHERE Article=?", (art,))
                    if self.cursor.fetchone():
                        raise ValueError("Товар с таким артикулом уже существует!")
                    self.cursor.execute("SELECT ISNULL(MAX(ProductID), 0) FROM Products")
                    new_id = self.cursor.fetchone()[0] + 1
                    self.cursor.execute('''
                        INSERT INTO Products (ProductID, Article, Name, CategoryID, Description, ManufacturerID, SupplierID, Price, Unit, Stock, Discount, PhotoPath)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (new_id, art, name, cat_id, desc, man_id, sup_id, price, unit, stock, disc, current_photo[0]))
                else:
                    old_photo = product_data[11]
                    self.cursor.execute('''
                        UPDATE Products SET Name=?, CategoryID=?, Description=?, ManufacturerID=?, SupplierID=?, Price=?, Unit=?, Stock=?, Discount=?, PhotoPath=?
                        WHERE Article=?
                    ''', (name, cat_id, desc, man_id, sup_id, price, unit, stock, disc, current_photo[0], art))

                    if old_photo and old_photo != current_photo[0] and os.path.basename(old_photo) != "picture.png":
                        self.cursor.execute("SELECT COUNT(*) FROM Products WHERE PhotoPath=?", (old_photo,))
                        cnt = self.cursor.fetchone()[0]
                        if cnt == 0 and os.path.exists(old_photo):
                            try:
                                os.remove(old_photo)
                            except Exception:
                                pass

                self.conn.commit()
                self.close_product_form(form)
                self.load_products_from_db()
                self.apply_filters()
                messagebox.showinfo("Успех", "Товар сохранен!", parent=self.main_win)
            except ValueError as ve:
                messagebox.showwarning("Ошибка ввода", str(ve), parent=form)
            except Exception as e:
                messagebox.showerror("Ошибка БД", f"Ошибка сохранения: {e}", parent=form)

        btn_save = tk.Button(form, text="Сохранить", bg=ACCENT_COLOR, fg="white", font=FONT_BOLD, command=save_product)
        btn_save.pack(pady=15)

        if is_edit:
            btn_del = tk.Button(form, text="Удалить товар", bg=OLD_PRICE_COLOR, fg="white", font=FONT_BOLD, command=lambda: self.delete_product(product_data, form))
            btn_del.pack()

    def close_product_form(self, form):
        self.active_product_form = None
        form.destroy()

    def delete_product(self, prod, parent_form=None):
        article = prod[1]
        self.cursor.execute("SELECT COUNT(*) FROM OrderItems WHERE ProductArticle=?", (article,))
        if self.cursor.fetchone()[0] > 0:
            messagebox.showerror("Запрещено", "Товар входит в заказ! Удаление невозможно.", parent=parent_form or self.main_win)
            return

        target_win = parent_form or self.main_win
        if messagebox.askyesno("Подтверждение", f"Удалить товар {prod[2]} ({article})? Действие необратимо.", parent=target_win):
            try:
                self.cursor.execute("DELETE FROM Products WHERE Article=?", (article,))
                self.conn.commit()
                if parent_form:
                    self.close_product_form(parent_form)
                self.load_products_from_db()
                self.apply_filters()
                messagebox.showinfo("Удалено", "Товар удален.", parent=self.main_win)
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось удалить товар: {e}", parent=target_win)

    def open_orders_window(self):
        if self.active_orders_win is not None and self.active_orders_win.winfo_exists():
            self.active_orders_win.lift()
            return

        win = tk.Toplevel(self.main_win)
        self.active_orders_win = win
        win.title("ООО Пиксель - Заказы")
        win.geometry("900x650")
        win.configure(bg=BG_COLOR)
        if os.path.exists("icon.ico"):
            win.iconbitmap("icon.ico")

        header = tk.Frame(win, bg=ACCENT_COLOR, height=50)
        header.pack(fill=tk.X)
        tk.Label(header, text="Список заказов", bg=ACCENT_COLOR, fg="white", font=FONT_TITLE).pack(side=tk.LEFT, padx=10)

        def go_back():
            self.active_orders_win = None
            win.destroy()

        btn_back = tk.Button(header, text="Назад", bg="white", fg=ACCENT_COLOR, font=FONT_BOLD, command=go_back)
        btn_back.pack(side=tk.RIGHT, padx=10, pady=10)

        if self.role_id == 1:
            btn_add_order = tk.Button(header, text="Добавить заказ", bg="white", fg=ACCENT_COLOR, font=FONT_BOLD, command=lambda: self.open_order_form(win, None))
            btn_add_order.pack(side=tk.LEFT, padx=20)

        canvas = tk.Canvas(win, bg=BG_COLOR)
        scrollbar = tk.Scrollbar(win, orient="vertical", command=canvas.yview)
        scrollable = tk.Frame(canvas, bg=BG_COLOR)
        scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.orders_scrollable = scrollable
        self.load_orders(win)
        win.protocol("WM_DELETE_WINDOW", go_back)

    def load_orders(self, win):
        for w in self.orders_scrollable.winfo_children():
            w.destroy()

        self.cursor.execute('''
            SELECT o.OrderArticle, s.StatusName, pp.Address, CONVERT(varchar(10), o.OrderDate, 104), CONVERT(varchar(10), o.IssueDate, 104), o.StatusID, o.PickupPointID, o.OrderDate, o.IssueDate
            FROM Orders o
            JOIN Statuses s ON o.StatusID = s.StatusID
            JOIN PickupPoints pp ON o.PickupPointID = pp.PickupPointID
            ORDER BY o.OrderArticle
        ''')
        orders = self.cursor.fetchall()

        for order in orders:
            art = order[0]
            status = order[1]
            address = order[2]
            order_date = order[3]
            issue_date = order[4]
            status_id = order[5]
            pp_id = order[6]
            raw_order_date = order[7]
            raw_issue_date = order[8]

            frame = tk.Frame(self.orders_scrollable, bg=BG_COLOR, pady=10, padx=10, relief=tk.RIDGE, bd=1)
            frame.pack(fill=tk.X, padx=10, pady=5)

            left = tk.Frame(frame, bg=BG_COLOR)
            left.pack(side=tk.LEFT, fill=tk.X, expand=True)
            tk.Label(left, text=f"Артикул заказа: {art}", font=FONT_BOLD, bg=BG_COLOR).pack(anchor="w")
            tk.Label(left, text=f"Статус заказа: {status}", font=FONT_MAIN, bg=BG_COLOR).pack(anchor="w")
            tk.Label(left, text=f"Адрес пункта выдачи: {address}", font=FONT_MAIN, bg=BG_COLOR).pack(anchor="w")
            tk.Label(left, text=f"Дата заказа: {order_date}", font=FONT_MAIN, bg=BG_COLOR).pack(anchor="w")

            right = tk.Frame(frame, bg=BG_COLOR)
            right.pack(side=tk.RIGHT, padx=15)
            tk.Label(right, text="Дата выдачи", font=FONT_BOLD, bg=BG_COLOR).pack(anchor="e")
            tk.Label(right, text=f"{issue_date}", font=FONT_MAIN, bg=BG_COLOR).pack(anchor="e")

            if self.role_id == 1:
                btn_f = tk.Frame(frame, bg=BG_COLOR)
                btn_f.pack(side=tk.RIGHT, padx=10)
                full_data = (art, status_id, pp_id, str(raw_order_date), str(raw_issue_date))
                btn_edit = tk.Button(btn_f, text="Изменить", bg=ACCENT_COLOR, fg="white", font=FONT_MAIN, command=lambda d=full_data, w=win: self.open_order_form(w, d))
                btn_edit.pack(pady=2)
                btn_del = tk.Button(btn_f, text="Удалить", bg=OLD_PRICE_COLOR, fg="white", font=FONT_MAIN, command=lambda a=art, w=win: self.delete_order(a, w))
                btn_del.pack(pady=2)

    def open_order_form(self, parent_win, order_data):
        form = tk.Toplevel(parent_win)
        is_edit = order_data is not None
        if is_edit:
            form.title("Редактирование заказа")
        else:
            form.title("Добавление заказа")
        form.geometry("450x450")
        form.configure(bg=BG_COLOR)

        self.cursor.execute("SELECT StatusID, StatusName FROM Statuses")
        statuses = self.cursor.fetchall()
        self.cursor.execute("SELECT PickupPointID, Address FROM PickupPoints")
        points = self.cursor.fetchall()

        tk.Label(form, text="Артикул заказа (уникальный):", bg=BG_COLOR, font=FONT_MAIN).pack(anchor="w", padx=20, pady=(10, 0))
        e_art = tk.Entry(form, font=FONT_MAIN)
        if is_edit:
            e_art.insert(0, order_data[0])
            e_art.config(state="readonly")
        e_art.pack(fill=tk.X, padx=20)

        tk.Label(form, text="Статус:", bg=BG_COLOR, font=FONT_MAIN).pack(anchor="w", padx=20)
        cb_status = ttk.Combobox(form, values=[s[1] for s in statuses], state="readonly", font=FONT_MAIN)
        if is_edit:
            st_id = order_data[1]
            st_name = [s[1] for s in statuses if s[0] == st_id][0]
            cb_status.set(st_name)
        cb_status.pack(fill=tk.X, padx=20)

        tk.Label(form, text="Адрес пункта выдачи:", bg=BG_COLOR, font=FONT_MAIN).pack(anchor="w", padx=20)
        cb_pp = ttk.Combobox(form, values=[p[1] for p in points], state="readonly", font=FONT_MAIN)
        if is_edit:
            pp_id = order_data[2]
            pp_addr = [p[1] for p in points if p[0] == pp_id][0]
            cb_pp.set(pp_addr)
        cb_pp.pack(fill=tk.X, padx=20)

        tk.Label(form, text="Дата заказа (ГГГГ-ММ-ДД):", bg=BG_COLOR, font=FONT_MAIN).pack(anchor="w", padx=20)
        e_odate = tk.Entry(form, font=FONT_MAIN)
        if is_edit:
            e_odate.insert(0, order_data[3])
        e_odate.pack(fill=tk.X, padx=20)

        tk.Label(form, text="Дата выдачи (ГГГГ-ММ-ДД):", bg=BG_COLOR, font=FONT_MAIN).pack(anchor="w", padx=20)
        e_idate = tk.Entry(form, font=FONT_MAIN)
        if is_edit:
            e_idate.insert(0, order_data[4])
        e_idate.pack(fill=tk.X, padx=20)

        def save_order():
            try:
                art = e_art.get().strip()
                od_str = e_odate.get().strip()
                id_str = e_idate.get().strip()
                if not art or not od_str or not id_str:
                    raise ValueError("Заполните все поля!")
                od = datetime.strptime(od_str, "%Y-%m-%d").date()
                idate = datetime.strptime(id_str, "%Y-%m-%d").date()
                if idate < od:
                    raise ValueError("Дата выдачи не может быть раньше даты заказа!")

                st_id = [s[0] for s in statuses if s[1] == cb_status.get()][0]
                pp_id = [p[0] for p in points if p[1] == cb_pp.get()][0]

                if not is_edit:
                    self.cursor.execute("SELECT 1 FROM Orders WHERE OrderArticle=?", (art,))
                    if self.cursor.fetchone():
                        raise ValueError("Заказ с таким артикулом уже есть!")
                    self.cursor.execute('''
                        INSERT INTO Orders (OrderArticle, StatusID, PickupPointID, OrderDate, IssueDate)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (art, st_id, pp_id, od, idate))
                else:
                    self.cursor.execute('''
                        UPDATE Orders SET StatusID=?, PickupPointID=?, OrderDate=?, IssueDate=?
                        WHERE OrderArticle=?
                    ''', (st_id, pp_id, od, idate, art))

                self.conn.commit()
                form.destroy()
                self.load_orders(parent_win)
                messagebox.showinfo("Успех", "Заказ сохранен!", parent=parent_win)
            except ValueError as ve:
                messagebox.showwarning("Ошибка ввода", str(ve), parent=form)
            except Exception as e:
                messagebox.showerror("Ошибка БД", f"Ошибка сохранения: {e}", parent=form)

        btn_save = tk.Button(form, text="Сохранить", bg=ACCENT_COLOR, fg="white", font=FONT_BOLD, command=save_order)
        btn_save.pack(pady=20)

    def delete_order(self, order_article, parent_win):
        if messagebox.askyesno("Подтверждение", f"Удалить заказ {order_article}? Связанные позиции будут удалены.", parent=parent_win):
            try:
                self.cursor.execute("DELETE FROM OrderItems WHERE OrderArticle=?", (order_article,))
                self.cursor.execute("DELETE FROM Orders WHERE OrderArticle=?", (order_article,))
                self.conn.commit()
                self.load_orders(parent_win)
                messagebox.showinfo("Удалено", "Заказ удален.", parent=parent_win)
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось удалить заказ: {e}", parent=parent_win)


if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()