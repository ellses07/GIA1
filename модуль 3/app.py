import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pyodbc
import os
from datetime import datetime
from PIL import Image, ImageTk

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
            current_max += 1
            cur.execute("UPDATE Products SET ProductID=? WHERE Article=?", (current_max, row[0]))
    conn.commit()


class App:
    def __init__(self, root):
        self.root = root
        self.root.configure(bg=BG_COLOR)
        if os.path.exists("icon.ico"):
            self.root.iconbitmap("icon.ico")

        try:
            self.conn = get_db_connection()
            patch_database(self.conn)
            self.cursor = self.conn.cursor()
        except Exception as e:
            messagebox.showerror("Ошибка БД", f"Не удалось подключиться:\n{e}")
            self.root.destroy()
            return

        self.role_id = 0
        self.active_product_form = None
        self.images_list = []
        self.all_products = []

        self.show_login()

    def clear_root(self):
        for w in self.root.winfo_children():
            w.destroy()
        self.images_list.clear()

    def show_login(self):
        self.clear_root()
        self.root.title("ООО Пиксель - Авторизация")
        self.root.geometry("400x380")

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

        tk.Button(self.root, text="Войти", bg=ACCENT_COLOR, fg="white", font=FONT_BOLD,
                  command=self.login).pack(pady=10)
        tk.Button(self.root, text="Войти как гость", bg="grey", fg="white", font=FONT_BOLD,
                  command=lambda: self.show_main("Гость", 0)).pack()

    def login(self):
        login = self.entry_login.get().strip()
        pwd = self.entry_password.get().strip()
        try:
            self.cursor.execute("SELECT FullName, RoleID FROM Users WHERE Login=? AND Password=?", (login, pwd))
            user = self.cursor.fetchone()
            if user:
                self.show_main(user[0], user[1])
            else:
                messagebox.showerror("Ошибка входа", "Неверный логин или пароль!")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка БД: {e}")

    def show_main(self, fullname, role_id):
        self.clear_root()
        self.role_id = role_id
        self.active_product_form = None
        self.root.title("ООО Пиксель - Каталог товаров")
        self.root.geometry("1100x750")

        header = tk.Frame(self.root, bg=ACCENT_COLOR, height=60)
        header.pack(fill=tk.X)

        if os.path.exists("logo.png"):
            limg = Image.open("logo.png")
            limg.thumbnail((120, 40))
            self.header_logo = ImageTk.PhotoImage(limg)
            tk.Label(header, image=self.header_logo, bg=ACCENT_COLOR).pack(side=tk.LEFT, padx=10)

        tk.Label(header, text="Каталог товаров", bg=ACCENT_COLOR, fg="white", font=FONT_TITLE).pack(side=tk.LEFT, padx=10)
        tk.Button(header, text="Выход", bg="white", fg=ACCENT_COLOR, font=FONT_BOLD,
                  command=self.show_login).pack(side=tk.RIGHT, padx=10, pady=10)
        tk.Label(header, text=fullname, bg=ACCENT_COLOR, fg="white", font=FONT_BOLD).pack(side=tk.RIGHT, padx=10)

        if self.role_id == 1:
            tk.Button(header, text="Добавить товар", bg="white", fg=ACCENT_COLOR, font=FONT_BOLD,
                      command=lambda: self.open_product_form(None)).pack(side=tk.LEFT, padx=5)

        if self.role_id in (1, 2):
            ff = tk.Frame(self.root, bg=BG_COLOR, pady=10, padx=10)
            ff.pack(fill=tk.X)

            tk.Label(ff, text="Поиск:", bg=BG_COLOR, font=FONT_MAIN).pack(side=tk.LEFT)
            self.search_var = tk.StringVar()
            self.search_var.trace_add("write", lambda *args: self.apply_filters())
            tk.Entry(ff, textvariable=self.search_var, font=FONT_MAIN, width=25).pack(side=tk.LEFT, padx=5)

            tk.Label(ff, text="Скидка:", bg=BG_COLOR, font=FONT_MAIN).pack(side=tk.LEFT, padx=(15, 0))
            self.filter_var = tk.StringVar(value="Все диапазоны")
            fcb = ttk.Combobox(ff, textvariable=self.filter_var, state="readonly", font=FONT_MAIN, width=18)
            fcb['values'] = ("Все диапазоны", "0–9,99%", "10–19,99%", "20% и более")
            fcb.pack(side=tk.LEFT, padx=5)
            fcb.bind("<<ComboboxSelected>>", lambda e: self.apply_filters())

            tk.Label(ff, text="Сортировка:", bg=BG_COLOR, font=FONT_MAIN).pack(side=tk.LEFT, padx=(15, 0))
            self.sort_var = tk.StringVar(value="Без сортировки")
            scb = ttk.Combobox(ff, textvariable=self.sort_var, state="readonly", font=FONT_MAIN, width=18)
            scb['values'] = ("Без сортировки", "Цена ↑", "Цена ↓", "Остаток ↑", "Остаток ↓")
            scb.pack(side=tk.LEFT, padx=5)
            scb.bind("<<ComboboxSelected>>", lambda e: self.apply_filters())

        self.canvas = tk.Canvas(self.root, bg=BG_COLOR)
        sb = tk.Scrollbar(self.root, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg=BG_COLOR)
        self.scrollable_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        self.load_products()
        self.apply_filters()

    def load_products(self):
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
            messagebox.showerror("Ошибка", f"Ошибка загрузки: {e}")
            self.all_products = []

    def apply_filters(self):
        for w in self.scrollable_frame.winfo_children():
            w.destroy()
        self.images_list.clear()
        data = list(self.all_products)

        if self.role_id in (1, 2):
            query = self.search_var.get().strip().lower()
            if query:
                terms = query.split()
                data = [r for r in data if all(
                    term in " ".join(str(x).lower() for x in [r[1], r[2], r[3], r[4], r[5], r[6], r[8]])
                    for term in terms)]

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
            self.create_card(prod)

    def create_card(self, prod):
        pid, art, name, cat, desc, man, sup, price, unit, stock, disc, photo = prod
        if stock == 0:
            bg = NO_STOCK_BG
        elif disc > 20:
            bg = DISCOUNT_BG
        else:
            bg = BG_COLOR

        frame = tk.Frame(self.scrollable_frame, bg=bg, pady=10, padx=10, relief=tk.RIDGE, bd=1)
        frame.pack(fill=tk.X, padx=10, pady=5)

        img_path = photo if photo and os.path.exists(photo) else "picture.png"
        try:
            img = Image.open(img_path)
            img.thumbnail((300, 200))
            tk_img = ImageTk.PhotoImage(img)
            self.images_list.append(tk_img)
            tk.Label(frame, image=tk_img, bg=bg).pack(side=tk.LEFT, padx=10)
        except Exception:
            tk.Label(frame, text="[НЕТ ФОТО]", bg=bg, width=15).pack(side=tk.LEFT, padx=10)

        info = tk.Frame(frame, bg=bg)
        info.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        tk.Label(info, text=f"{cat} | {name}", font=FONT_BOLD, bg=bg).pack(anchor="w")
        tk.Label(info, text=f"Артикул: {art}", font=FONT_MAIN, bg=bg).pack(anchor="w")
        tk.Label(info, text=f"{desc}", font=FONT_MAIN, bg=bg).pack(anchor="w")
        tk.Label(info, text=f"{man}; {sup}", font=FONT_MAIN, bg=bg).pack(anchor="w")
        tk.Label(info, text=f"Остаток: {stock} {unit}", font=FONT_MAIN, bg=bg).pack(anchor="w")

        pf = tk.Frame(frame, bg=bg)
        pf.pack(side=tk.RIGHT, padx=10)
        if disc > 0:
            tk.Label(pf, text=f"{price:.2f} руб.", font=("Arial", 12, "overstrike"), fg=OLD_PRICE_COLOR, bg=bg).pack(anchor="e")
            tk.Label(pf, text=f"{price * (1 - disc / 100):.2f} руб.", font=FONT_BOLD, fg=TEXT_COLOR, bg=bg).pack(anchor="e")
            tk.Label(pf, text=f"Скидка: {disc}%", font=FONT_MAIN, fg=TEXT_COLOR, bg=bg).pack(anchor="e")
        else:
            tk.Label(pf, text=f"{price:.2f} руб.", font=FONT_BOLD, fg=TEXT_COLOR, bg=bg).pack(anchor="e")

        if self.role_id == 1:
            bf = tk.Frame(frame, bg=bg)
            bf.pack(side=tk.RIGHT, padx=10)
            tk.Button(bf, text="Изменить", bg=ACCENT_COLOR, fg="white", font=FONT_MAIN,
                      command=lambda p=prod: self.open_product_form(p)).pack(pady=2)
            tk.Button(bf, text="Удалить", bg=OLD_PRICE_COLOR, fg="white", font=FONT_MAIN,
                      command=lambda p=prod: self.delete_product(p)).pack(pady=2)

    def open_product_form(self, prod):
        if self.active_product_form is not None and self.active_product_form.winfo_exists():
            messagebox.showwarning("Внимание", "Окно редактирования уже открыто", parent=self.root)
            self.active_product_form.lift()
            return

        form = tk.Toplevel(self.root)
        self.active_product_form = form
        is_edit = prod is not None
        form.title("Редактирование товара" if is_edit else "Добавление товара")
        form.geometry("500x680")
        form.configure(bg=BG_COLOR)
        form.protocol("WM_DELETE_WINDOW", lambda: self.close_form(form))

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
            e_id.insert(0, str(prod[0]))
            e_id.config(state="readonly")
            e_id.pack(fill=tk.X, padx=20)

        defs = [
            ("article", "Артикул:", prod[1] if is_edit else "", is_edit),
            ("name", "Наименование:", prod[2] if is_edit else "", False),
            ("cat", "Категория:", prod[3] if is_edit else "", "combo_cat"),
            ("desc", "Описание:", prod[4] if is_edit else "", False),
            ("man", "Производитель:", prod[5] if is_edit else "", "combo_man"),
            ("sup", "Поставщик:", prod[6] if is_edit else "", "combo_sup"),
            ("price", "Цена:", str(prod[7]) if is_edit else "", False),
            ("unit", "Ед. изм.:", prod[8] if is_edit else "шт.", False),
            ("stock", "Остаток:", str(prod[9]) if is_edit else "", False),
            ("disc", "Скидка 0-100:", str(prod[10]) if is_edit else "", False),
        ]
        for key, label, val, mode in defs:
            tk.Label(form, text=label, bg=BG_COLOR, font=FONT_MAIN).pack(anchor="w", padx=20)
            if mode == "combo_cat":
                w = ttk.Combobox(form, values=[c[1] for c in self.cats], state="readonly", font=FONT_MAIN)
            elif mode == "combo_man":
                w = ttk.Combobox(form, values=[m[1] for m in self.mans], state="readonly", font=FONT_MAIN)
            elif mode == "combo_sup":
                w = ttk.Combobox(form, values=[s[1] for s in self.sups], state="readonly", font=FONT_MAIN)
            else:
                w = tk.Entry(form, font=FONT_MAIN)
            if val:
                if isinstance(w, ttk.Combobox):
                    w.set(val)
                else:
                    w.insert(0, val)
            if mode is True:
                w.config(state="readonly")
            w.pack(fill=tk.X, padx=20)
            fields[key] = w

        current_photo = [prod[11] if is_edit else None]
        lbl_photo = tk.Label(form, text=f"Фото: {current_photo[0] or 'нет'}", bg=BG_COLOR, font=FONT_MAIN)
        lbl_photo.pack(anchor="w", padx=20, pady=(5, 0))

        def pick_photo():
            path = filedialog.askopenfilename(filetypes=[("Images", "*.png;*.jpg;*.jpeg")])
            if not path:
                return
            try:
                img = Image.open(path)
                img.thumbnail((300, 200))
                os.makedirs("images", exist_ok=True)
                fname = f"images/photo_{datetime.now().strftime('%Y%m%d%H%M%S')}.png"
                img.save(fname)
                current_photo[0] = fname
                lbl_photo.config(text=f"Выбрано: {fname}")
            except Exception as e:
                messagebox.showerror("Ошибка фото", str(e), parent=form)

        tk.Button(form, text="Выбрать / Заменить фото", bg=ACCENT_COLOR, fg="white", font=FONT_MAIN,
                  command=pick_photo).pack(pady=5)

        def save():
            try:
                art = fields["article"].get().strip()
                name = fields["name"].get().strip()
                desc = fields["desc"].get().strip()
                unit = fields["unit"].get().strip()
                price = float(fields["price"].get().replace(",", "."))
                stock = int(fields["stock"].get())
                disc = float(fields["disc"].get().replace(",", "."))
                if not art or not name or not unit:
                    raise ValueError("Заполните артикул, наименование, ед. изм.")
                if price < 0 or stock < 0 or disc < 0 or disc > 100:
                    raise ValueError("Некорректные числовые значения!")

                cat_id = [c[0] for c in self.cats if c[1] == fields["cat"].get()][0]
                man_id = [m[0] for m in self.mans if m[1] == fields["man"].get()][0]
                sup_id = [s[0] for s in self.sups if s[1] == fields["sup"].get()][0]

                if not is_edit:
                    self.cursor.execute("SELECT 1 FROM Products WHERE Article=?", (art,))
                    if self.cursor.fetchone():
                        raise ValueError("Артикул уже существует!")
                    self.cursor.execute("SELECT ISNULL(MAX(ProductID), 0) FROM Products")
                    new_id = self.cursor.fetchone()[0] + 1
                    self.cursor.execute('''
                        INSERT INTO Products (ProductID, Article, Name, CategoryID, Description, ManufacturerID, SupplierID, Price, Unit, Stock, Discount, PhotoPath)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (new_id, art, name, cat_id, desc, man_id, sup_id, price, unit, stock, disc, current_photo[0]))
                else:
                    old_photo = prod[11]
                    self.cursor.execute('''
                        UPDATE Products SET Name=?, CategoryID=?, Description=?, ManufacturerID=?, SupplierID=?, Price=?, Unit=?, Stock=?, Discount=?, PhotoPath=?
                        WHERE Article=?
                    ''', (name, cat_id, desc, man_id, sup_id, price, unit, stock, disc, current_photo[0], art))
                    if old_photo and old_photo != current_photo[0] and os.path.basename(old_photo) != "picture.png":
                        self.cursor.execute("SELECT COUNT(*) FROM Products WHERE PhotoPath=?", (old_photo,))
                        if self.cursor.fetchone()[0] == 0 and os.path.exists(old_photo):
                            os.remove(old_photo)

                self.conn.commit()
                self.close_form(form)
                self.load_products()
                self.apply_filters()
                messagebox.showinfo("Успех", "Товар сохранён!", parent=self.root)
            except ValueError as ve:
                messagebox.showwarning("Ошибка ввода", str(ve), parent=form)
            except Exception as e:
                messagebox.showerror("Ошибка БД", str(e), parent=form)

        tk.Button(form, text="Сохранить", bg=ACCENT_COLOR, fg="white", font=FONT_BOLD, command=save).pack(pady=15)
        if is_edit:
            tk.Button(form, text="Удалить товар", bg=OLD_PRICE_COLOR, fg="white", font=FONT_BOLD,
                      command=lambda: self.delete_product(prod, form)).pack()

    def close_form(self, form):
        self.active_product_form = None
        form.destroy()

    def delete_product(self, prod, parent_form=None):
        self.cursor.execute("SELECT COUNT(*) FROM OrderItems WHERE ProductArticle=?", (prod[1],))
        if self.cursor.fetchone()[0] > 0:
            messagebox.showerror("Запрещено", "Товар входит в заказ", parent=parent_form or self.root)
            return
        target = parent_form or self.root
        if messagebox.askyesno("Подтверждение", f"Удалить {prod[2]} ({prod[1]})?", parent=target):
            try:
                self.cursor.execute("DELETE FROM Products WHERE Article=?", (prod[1],))
                self.conn.commit()
                if parent_form:
                    self.close_form(parent_form)
                self.load_products()
                self.apply_filters()
                messagebox.showinfo("Удалено", "Товар удалён.", parent=self.root)
            except Exception as e:
                messagebox.showerror("Ошибка", str(e), parent=target)


if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()