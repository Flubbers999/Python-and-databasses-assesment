from tkinter import *
import sqlite3
from tkinter import messagebox
from functools import partial
from db_utils import database_connection, fetch_all, fetch_one, next_prefixed_id
from restuarant import Window2


class Window1():
    def __init__(self):
        super().__init__()
        self.tkWindow = Tk()
        self.tkWindow.geometry('320x160')
        self.tkWindow.title('Login Window')

    def clearWindow(self):
        for widget in self.tkWindow.winfo_children():
            widget.destroy()

    def validateLogin(self, username, password):
        employee = fetch_one(
            "SELECT Employee_ID FROM Employees "
            "WHERE Emp_First_name = ? AND Emp_password = ?",
            (username.get().strip(), password.get()),
        )

        if employee is None:
            messagebox.showerror("Login Info", "Invalid Username or Password")
            return

        employee_id = employee[0]
        self.clearWindow()
        Window2(self.tkWindow, employee_id=employee_id).runList()

    def validateCustomerLogin(self, first_name, password):
        customers = fetch_all(
            "SELECT Customer_ID FROM Customer "
            "WHERE Cus_first_name = ? AND Cus_password = ?",
            (first_name.get().strip(), password.get()),
        )

        if not customers:
            messagebox.showerror("Customer Login", "Invalid name or password")
            return
        if len(customers) > 1:
            messagebox.showerror(
                "Customer Login",
                "More than one customer has that first name. Please contact staff.",
            )
            return

        self.clearWindow()
        Window2(self.tkWindow, customer_id=customers[0][0]).runList()

    def validateManagementLogin(self, first_name, password):
        managers = fetch_all(
            "SELECT Management_ID FROM Management "
            "WHERE Management_First_name = ? AND Management_password = ?",
            (first_name.get().strip(), password.get()),
        )

        if not managers:
            messagebox.showerror("Management Login", "Invalid name or password")
            return
        if len(managers) > 1:
            messagebox.showerror(
                "Management Login",
                "More than one manager has that first name. Please contact an administrator.",
            )
            return

        self.clearWindow()
        Window2(self.tkWindow, management_id=managers[0][0]).runList()

    def registerCustomer(self, fields):
        customer = {name: variable.get().strip() for name, variable in fields.items()}
        customer["password"] = fields["password"].get()
        required_fields = (
            "first_name",
            "last_name",
            "phone",
            "email",
            "password",
            "postcode",
            "address",
        )
        if any(not customer[name] for name in required_fields):
            messagebox.showerror(
                "Customer Registration", "Please complete all required fields."
            )
            return
        if len(customer["password"]) <= 5:
            messagebox.showerror(
                "Customer Registration",
                "Password must be longer than 5 characters.",
            )
            return

        try:
            with database_connection() as connection_obj:
                cursor_obj = connection_obj.cursor()
                cursor_obj.execute(
                    "SELECT 1 FROM Customer "
                    "WHERE Cus_first_name = ? AND Cus_password = ? LIMIT 1",
                    (customer["first_name"], customer["password"]),
                )
                if cursor_obj.fetchone():
                    messagebox.showerror(
                        "Customer Registration",
                        "That first name and password combination is already in use.",
                    )
                    return

                cursor_obj.execute("SELECT Customer_ID FROM Customer")
                new_customer_id = next_prefixed_id(
                    [row[0] for row in cursor_obj.fetchall()],
                    prefix="CUS",
                    first_number=1001,
                )

                cursor_obj.execute(
                    """
                    INSERT INTO Customer (
                        Customer_ID, Cus_first_name, Cus_Last_name, Cus_phone_num,
                        Cus_email, Cus_password, Cus_postcode, Customer_county,
                        Cus_address
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        new_customer_id,
                        customer["first_name"],
                        customer["last_name"],
                        customer["phone"],
                        customer["email"],
                        customer["password"],
                        customer["postcode"],
                        customer["county"],
                        customer["address"],
                    ),
                )
                connection_obj.commit()
        except sqlite3.Error as error:
            messagebox.showerror(
                "Customer Registration", f"Could not create the account:\n{error}"
            )
            return

        messagebox.showinfo(
            "Customer Registration",
            f"Account created. Your customer ID is {new_customer_id}.",
        )
        self.showCustomerLogin()

    def register(self, username, password):
        value_username = username.get()
        value_password = str(password.get())
        if len(value_password) <= 5 or not value_username.strip():
            messagebox.showerror("Register Info", "Invalid Username or Password")
            return

        try:
            with database_connection() as connection_obj:
                cursor_obj = connection_obj.cursor()
                cursor_obj.execute(
                    "INSERT INTO Employees (Emp_First_name, Emp_password) VALUES (?, ?)",
                    (value_username.strip(), value_password),
                )
                connection_obj.commit()
        except sqlite3.Error as error:
            messagebox.showerror(
                "Register Info", f"Could not register employee:\n{error}"
            )

    def create_login_fields(self, name_label):
        Label(self.tkWindow, text=name_label).grid(row=0, column=0)
        name = StringVar()
        Entry(self.tkWindow, textvariable=name).grid(row=0, column=1)

        Label(self.tkWindow, text="Password").grid(row=1, column=0)
        password = StringVar()
        Entry(self.tkWindow, textvariable=password, show="*").grid(
            row=1, column=1
        )
        return name, password

    def showEmployeeLogin(self):
        self.clearWindow()
        self.tkWindow.title("Employee Login")
        username, password = self.create_login_fields("User Name")

        Button(
            self.tkWindow,
            text="Login",
            command=partial(self.validateLogin, username, password),
        ).grid(row=4, column=0)
        Button(
            self.tkWindow,
            text="Register",
            command=partial(self.register, username, password),
        ).grid(row=4, column=1)
        Button(
            self.tkWindow,
            text="Customer Login",
            command=self.showCustomerLogin,
        ).grid(row=5, column=0, columnspan=2)
        Button(
            self.tkWindow,
            text="Management Login",
            command=self.showManagementLogin,
        ).grid(row=6, column=0, columnspan=2)

    def showManagementLogin(self):
        self.clearWindow()
        self.tkWindow.title("Management Login")
        first_name, password = self.create_login_fields("First Name")

        Button(
            self.tkWindow,
            text="Login",
            command=partial(self.validateManagementLogin, first_name, password),
        ).grid(row=4, column=0)
        Button(
            self.tkWindow,
            text="Back to Employee Login",
            command=self.showEmployeeLogin,
        ).grid(row=4, column=1)

    def showCustomerLogin(self):
        self.clearWindow()
        self.tkWindow.title("Customer Login")
        first_name, password = self.create_login_fields("First Name")

        Button(
            self.tkWindow,
            text="Login",
            command=partial(self.validateCustomerLogin, first_name, password),
        ).grid(row=4, column=0)
        Button(
            self.tkWindow,
            text="Back to Employee Login",
            command=self.showEmployeeLogin,
        ).grid(row=4, column=1)
        Button(
            self.tkWindow,
            text="Register",
            command=self.showCustomerRegistration,
        ).grid(row=5, column=0, columnspan=2)

    def showCustomerRegistration(self):
        self.clearWindow()
        self.tkWindow.title("Customer Registration")
        self.tkWindow.geometry("460x320")

        field_labels = (
            ("first_name", "First Name"),
            ("last_name", "Last Name"),
            ("phone", "Phone Number"),
            ("email", "Email"),
            ("password", "Password"),
            ("postcode", "Postcode"),
            ("county", "County (optional)"),
            ("address", "Address"),
        )
        fields = {}
        for row, (name, label_text) in enumerate(field_labels):
            Label(self.tkWindow, text=label_text).grid(
                row=row, column=0, sticky="w", padx=8, pady=3
            )
            fields[name] = StringVar()
            Entry(
                self.tkWindow,
                textvariable=fields[name],
                show="*" if name == "password" else "",
                width=32,
            ).grid(row=row, column=1, padx=8, pady=3)

        Button(
            self.tkWindow,
            text="Create Account",
            command=partial(self.registerCustomer, fields),
        ).grid(row=len(field_labels), column=0, pady=10)
        Button(
            self.tkWindow,
            text="Back to Customer Login",
            command=self.showCustomerLogin,
        ).grid(row=len(field_labels), column=1, pady=10)

    def run(self):
        self.showEmployeeLogin()
        self.tkWindow.mainloop()


if __name__ == "__main__":
    window = Window1()
    window.run()