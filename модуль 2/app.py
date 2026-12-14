import tkinter as tk
from tkinter import messagebox
import pyodbc
import os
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

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("ООО Пиксель - Авторизация")
        self.root.geometry("400x350")
        self.root.configure(bg=BG_COLOR)
        
        if os.path.exists("icon.ico"):
            self.root.iconbitmap("icon.ico")

        try:
            self.conn = get_db_connection()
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

        tk.Button(self.root, text="Войти", bg=ACCENT_COLOR, fg="white", font=FONT_BOLD, command=self.login).pack(pady=10)
        tk.Button(self.root, text="Войти как гость", bg="grey", fg="white", font=FONT_BOLD, 
                  command=lambda: self.open_main_window("Гость", 0)).pack()

    def login(self):
        login = self.entry_login.get()
        pwd = self.entry_password.get()
        
        try:
            self.cursor.execute("SELECT FullName, RoleID FROM Users WHERE Login=? AND Password=?", (login, pwd))
            user = self.cursor.fetchone()
            
            if user:
                self.open_main_window(user[0], user[1])
            else:
                messagebox.showerror("Ошибка", "Неверный логин или пароль")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка запроса к БД: {e}")

    def open_main_window(self, fullname, role_id):
        self.root.destroy()
        main_win = tk.Tk()
        main_win.title("ООО Пиксель - Список товаров")
        main_win.geometry("1000x700")
        main_win.configure(bg=BG_COLOR)
        
        if os.path.exists("icon.ico"):
            main_win.iconbitmap("icon.ico")
        
        header = tk.Frame(main_win, bg=ACCENT_COLOR, height=60)
        header.pack(fill=tk.X)
        
        tk.Label(header, text="Каталог товаров", bg=ACCENT_COLOR, fg="white", font=FONT_TITLE).pack(side=tk.LEFT, padx=10, pady=10)
        
        btn_logout = tk.Button(header, text="Выход", bg="white", fg=ACCENT_COLOR, font=FONT_BOLD, 
                               command=lambda: self.logout(main_win))
        btn_logout.pack(side=tk.RIGHT, padx=10, pady=10)
        
        tk.Label(header, text=fullname, bg=ACCENT_COLOR, fg="white", font=FONT_BOLD).pack(side=tk.RIGHT, padx=10)

        canvas = tk.Canvas(main_win, bg=BG_COLOR)
        scrollbar = tk.Scrollbar(main_win, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=BG_COLOR)
        
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        try:
            self.cursor.execute('''
                SELECT p.Article, p.Name, c.CategoryName, p.Description, m.ManufacturerName, s.SupplierName, p.Price, p.Unit, p.Stock, p.Discount, p.PhotoPath
                FROM Products p
                JOIN Categories c ON p.CategoryID = c.CategoryID
                JOIN Manufacturers m ON p.ManufacturerID = m.ManufacturerID
                JOIN Suppliers s ON p.SupplierID = s.SupplierID
            ''')
            products = self.cursor.fetchall()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить товары: {e}")
            products = []

        self.images_list = [] 

        for prod in products:
            self.create_product_card(scrollable_frame, prod)

        main_win.mainloop()

    def logout(self, current_window):
        current_window.destroy()
        self.__init__(tk.Tk()) 

    def create_product_card(self, parent, prod):
        article, name, cat, desc, man, sup, price, unit, stock, discount, photo = prod
        
        row_bg = BG_COLOR
        if stock == 0:
            row_bg = NO_STOCK_BG 
        elif discount > 20:
            row_bg = DISCOUNT_BG
            
        frame = tk.Frame(parent, bg=row_bg, pady=10, padx=10, relief=tk.RIDGE, bd=1)
        frame.pack(fill=tk.X, padx=10, pady=5)

        img_path = photo if photo and os.path.exists(photo) else "picture.png"
        try:
            img = Image.open(img_path)
            img.thumbnail((300, 200)) 
            tk_img = ImageTk.PhotoImage(img)
            self.images_list.append(tk_img)
            tk.Label(frame, image=tk_img, bg=row_bg).pack(side=tk.LEFT, padx=10)
        except Exception:
            tk.Label(frame, text="[НЕТ ФОТО]", bg=row_bg).pack(side=tk.LEFT, padx=10)

        info_frame = tk.Frame(frame, bg=row_bg)
        info_frame.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        
        tk.Label(info_frame, text=f"{cat} | {name}", font=FONT_BOLD, bg=row_bg).pack(anchor="w")
        tk.Label(info_frame, text=f"{desc}", font=FONT_MAIN, bg=row_bg).pack(anchor="w")
        tk.Label(info_frame, text=f"{man}; {sup}", font=FONT_MAIN, bg=row_bg).pack(anchor="w")
        tk.Label(info_frame, text=f"Остаток: {stock} {unit}", font=FONT_MAIN, bg=row_bg).pack(anchor="w")

        price_frame = tk.Frame(frame, bg=row_bg)
        price_frame.pack(side=tk.RIGHT, padx=10)
        
        if discount > 0:
            tk.Label(price_frame, text=f"{price:.2f} руб.", font=("Arial", 12, "overstrike"), fg=OLD_PRICE_COLOR, bg=row_bg).pack(anchor="e")
            new_price = price * (1 - discount / 100)
            tk.Label(price_frame, text=f"{new_price:.2f} руб.", font=FONT_BOLD, fg=TEXT_COLOR, bg=row_bg).pack(anchor="e")
        else:
            tk.Label(price_frame, text=f"{price:.2f} руб.", font=FONT_BOLD, fg=TEXT_COLOR, bg=row_bg).pack(anchor="e")
            
        if discount > 0:
            tk.Label(price_frame, text=f"Скидка: {discount}%", font=FONT_MAIN, fg=TEXT_COLOR, bg=row_bg).pack(anchor="e")

if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()