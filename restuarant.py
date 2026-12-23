import sqlite3
from tkinter import Button, Entry, Frame, Label, Listbox, StringVar, messagebox
from db_utils import database_connection, fetch_all, next_prefixed_id


class Window2:
    def __init__(self, tk_window, employee_id=None, customer_id=None, management_id=None):
        self.employee_id = employee_id
        self.customer_id = customer_id
        self.management_id = management_id
        self.tkWindow = tk_window
        self.tkWindow.geometry("360x400")
        self.tkWindow.title("Menu page")

    def runList(self):
        if self.management_id is not None:
            food_items = self.get_management_food_items()
        else:
            food_items = fetch_all(
                "SELECT Food_name, Food_descrip, Item_ID, Price FROM Food_Items"
            )

        if self.management_id is not None:
            self.runManagementList(food_items)
            return

        if self.customer_id is not None:
            account_label = f"Customer ID: {self.customer_id}"
        else:
            account_label = f"Employee ID: {self.employee_id}"
        Label(self.tkWindow, text=account_label).pack()
        Label(self.tkWindow, text="Food Items").pack()
        self.listbox = Listbox(self.tkWindow, height=8, bg="white", font=("Arial", 12))
        self.food_items = food_items
        self.current_order = []
        for food_name, description, item_id, price in food_items:
            self.listbox.insert("end", f"{food_name} - £{price}")
        self.listbox.pack()
        self.listbox.bind("<ButtonRelease-1>", self.add_to_order)

        Label(self.tkWindow, text="Current Order").pack()
        self.order_list = Listbox(self.tkWindow, height=5, bg="white", font=("Arial", 12))
        self.order_list.pack()
        Button(self.tkWindow, text="Checkout", command=self.checkout).pack()

    def runManagementList(self, food_items):
        self.tkWindow.geometry("700x600")
        self.tkWindow.title("Manage Food Items")
        Label(self.tkWindow, text=f"Management ID: {self.management_id}").pack()
        Label(self.tkWindow, text="Food Items (select one to edit)").pack()

        self.management_list = Listbox(
            self.tkWindow, height=9, width=90, bg="white", font=("Arial", 10)
        )
        self.management_list.pack()
        self.management_list.bind("<<ListboxSelect>>", self.load_selected_food)
        self.management_food_items = food_items
        self.selected_item_id = None
        self.management_fields = {}

        form_frame = Frame(self.tkWindow)
        form_frame.pack(fill="x", padx=5, pady=5)
        for row, (field_name, label_text) in enumerate(
            (
                ("name", "Name"),
                ("description", "Description"),
                ("type", "Type"),
                ("quantity", "Quantity"),
                ("price", "Price"),
            ),
        ):
            Label(form_frame, text=label_text).grid(
                row=row, column=0, sticky="e", padx=5, pady=2
            )
            variable = StringVar()
            self.management_fields[field_name] = variable
            Entry(form_frame, textvariable=variable, width=55).grid(
                row=row, column=1, sticky="w", padx=5, pady=2
            )

        Button(form_frame, text="Add Food Item", command=self.add_food_item).grid(
            row=5, column=0, padx=5, pady=8
        )
        Button(
            form_frame,
            text="Update Selected Item",
            command=self.update_food_item,
        ).grid(row=5, column=1, sticky="w", padx=5, pady=8)
        self.refresh_management_list(food_items)

    def refresh_management_list(self, food_items=None):
        if food_items is None:
            food_items = self.get_management_food_items()

        self.management_food_items = food_items
        self.management_list.delete(0, "end")
        for item_id, name, description, item_type, quantity, price in food_items:
            self.management_list.insert(
                "end",
                f"{item_id} | {name} | {item_type} | Qty: {quantity} | £{price} | {description}",
            )
        self.selected_item_id = None

    @staticmethod
    def get_management_food_items():
        return fetch_all(
            """
            SELECT Item_ID, Food_name, Food_descrip, Food_type, Food_quan, Price
            FROM Food_Items
            ORDER BY Food_name
            """
        )

    def load_selected_food(self, event=None):
        selected = self.management_list.curselection()
        if not selected:
            return

        item = self.management_food_items[selected[0]]
        self.selected_item_id = item[0]
        for field_name, value in zip(
            ("name", "description", "type", "quantity", "price"), item[1:]
        ):
            self.management_fields[field_name].set(str(value))

    def get_management_form_values(self):
        values = {
            field_name: variable.get().strip()
            for field_name, variable in self.management_fields.items()
        }
        if any(not value for value in values.values()):
            messagebox.showerror(
                "Food Item",
                "Complete the name, description, type, quantity, and price.",
            )
            return None

        try:
            price = float(values["price"])
            if price < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Food Item", "Enter a valid non-negative price.")
            return None

        values["price"] = price
        return values

    def add_food_item(self):
        values = self.get_management_form_values()
        if values is None:
            return

        try:
            with database_connection() as connection_obj:
                cursor_obj = connection_obj.cursor()
                cursor_obj.execute("SELECT Item_ID FROM Food_Items")
                new_item_id = next_prefixed_id(
                    [row[0] for row in cursor_obj.fetchall()],
                    prefix="ITM",
                    first_number=1,
                    width=3,
                )
                cursor_obj.execute(
                    """
                    INSERT INTO Food_Items
                        (Item_ID, Food_name, Food_descrip, Food_type, Food_quan, Price, Management_ID)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        new_item_id,
                        values["name"],
                        values["description"],
                        values["type"],
                        values["quantity"],
                        values["price"],
                        self.management_id,
                    ),
                )
                connection_obj.commit()
        except sqlite3.Error as error:
            messagebox.showerror(
                "Add Food Item", f"Could not add the food item:\n{error}"
            )
            return

        self.clear_management_fields()
        self.refresh_management_list()
        messagebox.showinfo("Add Food Item", f"Added {new_item_id}.")

    def update_food_item(self):
        if self.selected_item_id is None:
            messagebox.showwarning(
                "Update Food Item", "Select a food item from the list first."
            )
            return

        values = self.get_management_form_values()
        if values is None:
            return

        try:
            with database_connection() as connection_obj:
                cursor_obj = connection_obj.cursor()
                cursor_obj.execute(
                    """
                    UPDATE Food_Items
                    SET Food_name = ?, Food_descrip = ?, Food_type = ?,
                        Food_quan = ?, Price = ?, Management_ID = ?
                    WHERE Item_ID = ?
                    """,
                    (
                        values["name"],
                        values["description"],
                        values["type"],
                        values["quantity"],
                        values["price"],
                        self.management_id,
                        self.selected_item_id,
                    ),
                )
                if cursor_obj.rowcount == 0:
                    messagebox.showerror(
                        "Update Food Item", "The selected food item no longer exists."
                    )
                    return
                connection_obj.commit()
        except sqlite3.Error as error:
            messagebox.showerror(
                "Update Food Item", f"Could not update the food item:\n{error}"
            )
            return

        self.clear_management_fields()
        self.refresh_management_list()
        messagebox.showinfo("Update Food Item", "Food item updated successfully.")

    def clear_management_fields(self):
        self.selected_item_id = None
        for variable in self.management_fields.values():
            variable.set("")

    def add_to_order(self, event=None):
        selected = self.listbox.curselection()
        if selected:
            food_item, description, item_id, price = self.food_items[selected[0]]
            self.current_order.append((food_item, item_id))
            self.order_list.insert("end", f"{food_item} - £{price}")

    def checkout(self):
        if not self.current_order:
            messagebox.showwarning(
                "Empty order", "Add at least one food item before checkout."
            )
            return

        try:
            with database_connection() as connection_obj:
                cursor_obj = connection_obj.cursor()
                cursor_obj.executemany(
                    """
                    INSERT INTO Ordered_food_items
                        (Food_name, Food_status, Item_ID, Customer_ID, Employee_ID)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            food_name,
                            "In progress",
                            item_id,
                            self.customer_id,
                            self.employee_id,
                        )
                        for food_name, item_id in self.current_order
                    ],
                )
                connection_obj.commit()
        except sqlite3.Error as error:
            messagebox.showerror(
                "Checkout failed", f"Could not save the order:\n{error}"
            )
            return

        self.current_order.clear()
        self.order_list.delete(0, "end")
        messagebox.showinfo("Checkout", "Order saved successfully.")
