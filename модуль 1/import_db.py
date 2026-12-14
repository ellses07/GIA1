import openpyxl
import pyodbc

conn = pyodbc.connect(
    'DRIVER={ODBC Driver 17 for SQL Server};'
    'SERVER=localhost;'
    'DATABASE=PixelDB;'
    'Trusted_Connection=yes;'
)
cursor = conn.cursor()

cursor.execute("CREATE TABLE Roles (RoleID INT PRIMARY KEY, RoleName NVARCHAR(50) NOT NULL UNIQUE)")
cursor.execute("""
    CREATE TABLE Users (
        UserID INT IDENTITY(1,1) PRIMARY KEY,
        FullName NVARCHAR(100) NOT NULL,
        RoleID INT NOT NULL FOREIGN KEY REFERENCES Roles(RoleID),
        Login NVARCHAR(50) NOT NULL UNIQUE,
        Password NVARCHAR(50) NOT NULL
    )
""")
cursor.execute("CREATE TABLE Categories (CategoryID INT PRIMARY KEY, CategoryName NVARCHAR(50) NOT NULL UNIQUE)")
cursor.execute("CREATE TABLE Manufacturers (ManufacturerID INT PRIMARY KEY, ManufacturerName NVARCHAR(50) NOT NULL UNIQUE)")
cursor.execute("CREATE TABLE Suppliers (SupplierID INT PRIMARY KEY, SupplierName NVARCHAR(100) NOT NULL UNIQUE)")
cursor.execute("""
    CREATE TABLE Products (
        Article NVARCHAR(20) PRIMARY KEY,
        Name NVARCHAR(100) NOT NULL,
        CategoryID INT NOT NULL FOREIGN KEY REFERENCES Categories(CategoryID),
        Description NVARCHAR(MAX),
        ManufacturerID INT NOT NULL FOREIGN KEY REFERENCES Manufacturers(ManufacturerID),
        SupplierID INT NOT NULL FOREIGN KEY REFERENCES Suppliers(SupplierID),
        Price DECIMAL(10,2) NOT NULL CHECK (Price >= 0),
        Unit NVARCHAR(10) NOT NULL,
        Stock INT NOT NULL CHECK (Stock >= 0),
        Discount DECIMAL(5,2) NOT NULL CHECK (Discount >= 0 AND Discount <= 100),
        PhotoPath NVARCHAR(255)
    )
""")
cursor.execute("CREATE TABLE Statuses (StatusID INT PRIMARY KEY, StatusName NVARCHAR(50) NOT NULL UNIQUE)")
cursor.execute("CREATE TABLE PickupPoints (PickupPointID INT PRIMARY KEY, Address NVARCHAR(255) NOT NULL UNIQUE)")
cursor.execute("""
    CREATE TABLE Orders (
        OrderArticle NVARCHAR(20) PRIMARY KEY,
        StatusID INT NOT NULL FOREIGN KEY REFERENCES Statuses(StatusID),
        PickupPointID INT NOT NULL FOREIGN KEY REFERENCES PickupPoints(PickupPointID),
        OrderDate DATE NOT NULL,
        IssueDate DATE NOT NULL
    )
""")
cursor.execute("""
    CREATE TABLE OrderItems (
        OrderArticle NVARCHAR(20) NOT NULL FOREIGN KEY REFERENCES Orders(OrderArticle) ON DELETE CASCADE,
        ProductArticle NVARCHAR(20) NOT NULL FOREIGN KEY REFERENCES Products(Article),
        Quantity INT NOT NULL CHECK (Quantity > 0),
        PRIMARY KEY (OrderArticle, ProductArticle)
    )
""")
conn.commit()
print("Таблицы успешно созданы")

roles = {1: 'Администратор', 2: 'Менеджер', 3: 'Клиент'}
for r_id, r_name in roles.items():
    cursor.execute("INSERT INTO Roles (RoleID, RoleName) VALUES (?, ?)", (r_id, r_name))

categories = {1: 'Клавиатуры', 2: 'Мыши', 3: 'Гарнитуры', 4: 'Веб-камеры', 5: 'Коврики', 6: 'USB-концентраторы'}
for c_id, c_name in categories.items():
    cursor.execute("INSERT INTO Categories (CategoryID, CategoryName) VALUES (?, ?)", (c_id, c_name))

manufacturers = {1: 'KeyForge', 2: 'Orbit Devices', 3: 'Nova Gear', 4: 'Pulse Tech', 5: 'Vector Lab'}
for m_id, m_name in manufacturers.items():
    cursor.execute("INSERT INTO Manufacturers (ManufacturerID, ManufacturerName) VALUES (?, ?)", (m_id, m_name))

suppliers = {1: 'ООО «ТехноСклад»', 2: 'ООО «Вектор Поставка»', 3: 'АО «Цифровой опт»', 4: 'ООО «Периферия Плюс»'}
for s_id, s_name in suppliers.items():
    cursor.execute("INSERT INTO Suppliers (SupplierID, SupplierName) VALUES (?, ?)", (s_id, s_name))

statuses = {1: 'Новый', 2: 'В обработке', 3: 'Готов к выдаче', 4: 'Выдан', 5: 'Отменен'}
for st_id, st_name in statuses.items():
    cursor.execute("INSERT INTO Statuses (StatusID, StatusName) VALUES (?, ?)", (st_id, st_name))

points = {1: 'г. Учебный, ул. Центральная, 12', 2: 'г. Учебный, ул. Лесная, 8', 3: 'г. Учебный, пр. Мира, 31', 4: 'г. Учебный, ул. Садовая, 5'}
for p_id, p_addr in points.items():
    cursor.execute("INSERT INTO PickupPoints (PickupPointID, Address) VALUES (?, ?)", (p_id, p_addr))

conn.commit()

# 1. Пользователи
wb = openpyxl.load_workbook('Users_import.xlsx')
for row in wb.active.iter_rows(min_row=2, values_only=True):
    full_name, role_name, login, password = row
    role_id = [k for k, v in roles.items() if v == role_name][0]
    cursor.execute("INSERT INTO Users (FullName, RoleID, Login, Password) VALUES (?, ?, ?, ?)", (full_name, role_id, login, password))

# 2. Товары
wb = openpyxl.load_workbook('Products_import.xlsx')
for row in wb.active.iter_rows(min_row=2, values_only=True):
    article, name, cat_name, desc, man_name, sup_name, price, unit, stock, discount, photo = row
    cat_id = [k for k, v in categories.items() if v == cat_name][0]
    man_id = [k for k, v in manufacturers.items() if v == man_name][0]
    sup_id = [k for k, v in suppliers.items() if v == sup_name][0]
    if photo is None or str(photo).strip() == "": photo = None
    cursor.execute("INSERT INTO Products (Article, Name, CategoryID, Description, ManufacturerID, SupplierID, Price, Unit, Stock, Discount, PhotoPath) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", 
                   (article, name, cat_id, desc, man_id, sup_id, price, unit, stock, discount, photo))

# 3. Заказы
wb = openpyxl.load_workbook('Orders_import.xlsx')
for row in wb.active.iter_rows(min_row=2, values_only=True):
    order_art, status_name, address, order_date, issue_date = row
    status_id = [k for k, v in statuses.items() if v == status_name][0]
    point_id = [k for k, v in points.items() if v == address][0]
    if not isinstance(order_date, str): order_date = order_date.strftime('%Y-%m-%d')
    if not isinstance(issue_date, str): issue_date = issue_date.strftime('%Y-%m-%d')
    cursor.execute("INSERT INTO Orders (OrderArticle, StatusID, PickupPointID, OrderDate, IssueDate) VALUES (?, ?, ?, ?, ?)", (order_art, status_id, point_id, order_date, issue_date))

# 4. Позиции заказов
wb = openpyxl.load_workbook('Order_items_import.xlsx')
for row in wb.active.iter_rows(min_row=2, values_only=True):
    order_art, product_art, quantity = row
    cursor.execute("INSERT INTO OrderItems (OrderArticle, ProductArticle, Quantity) VALUES (?, ?, ?)", (order_art, product_art, quantity))

conn.commit()
cursor.close()
conn.close()
