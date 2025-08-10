"""
Dialog Windows Module
Contains all dialog windows for the loyalty program application
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from typing import Dict, List, Optional, Any
from datetime import datetime
import re


class CustomerRegistrationDialog:
    def __init__(self, parent, customer_db, card_id=None):
        self.parent = parent
        self.customer_db = customer_db
        self.card_id = card_id
        self.result = None
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Register New Customer")
        self.dialog.geometry("400x300")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        self.setup_dialog()
        self.center_dialog()
        
    def setup_dialog(self):
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title with auto-detection notice
        if self.card_id:
            title_text = "New Customer Registration - Card Auto-Detected"
        else:
            title_text = "New Customer Registration"
        title_label = ttk.Label(main_frame, text=title_text, 
                               font=("Arial", 12, "bold"))
        title_label.pack(pady=(0, 10))
        
        # Auto-detection notice
        if self.card_id:
            notice_label = ttk.Label(main_frame, 
                                   text=f"NFC Card {self.card_id} was automatically detected",
                                   font=("Arial", 9), foreground="blue")
            notice_label.pack(pady=(0, 15))
        
        # Card ID
        card_frame = ttk.Frame(main_frame)
        card_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(card_frame, text="Card ID:").pack(side=tk.LEFT)
        self.card_id_var = tk.StringVar(value=self.card_id or "")
        card_entry = ttk.Entry(card_frame, textvariable=self.card_id_var, width=20)
        card_entry.pack(side=tk.RIGHT)
        
        if not self.card_id:  # Enable editing if no card detected
            card_entry.config(state="normal")
        else:
            card_entry.config(state="readonly")
        
        # Customer Name
        name_frame = ttk.Frame(main_frame)
        name_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(name_frame, text="Full Name:*").pack(side=tk.LEFT)
        self.name_var = tk.StringVar()
        name_entry = ttk.Entry(name_frame, textvariable=self.name_var, width=25)
        name_entry.pack(side=tk.RIGHT)
        name_entry.focus()
        
        # Email
        email_frame = ttk.Frame(main_frame)
        email_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(email_frame, text="Email:").pack(side=tk.LEFT)
        self.email_var = tk.StringVar()
        email_entry = ttk.Entry(email_frame, textvariable=self.email_var, width=25)
        email_entry.pack(side=tk.RIGHT)
        
        # Phone
        phone_frame = ttk.Frame(main_frame)
        phone_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(phone_frame, text="Phone:").pack(side=tk.LEFT)
        self.phone_var = tk.StringVar()
        phone_entry = ttk.Entry(phone_frame, textvariable=self.phone_var, width=25)
        phone_entry.pack(side=tk.RIGHT)
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        ttk.Button(button_frame, text="Cancel", command=self.cancel).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="Register", command=self.register).pack(side=tk.RIGHT)
        
        # Bind Enter key
        self.dialog.bind('<Return>', lambda e: self.register())
        self.dialog.bind('<Escape>', lambda e: self.cancel())
        
    def center_dialog(self):
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")
        
    def validate_email(self, email):
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
        
    def register(self):
        card_id = self.card_id_var.get().strip()
        name = self.name_var.get().strip()
        email = self.email_var.get().strip()
        phone = self.phone_var.get().strip()
        
        # Validation
        if not card_id:
            messagebox.showerror("Error", "Card ID is required")
            return
            
        if not name:
            messagebox.showerror("Error", "Customer name is required")
            return
            
        if email and not self.validate_email(email):
            messagebox.showerror("Error", "Please enter a valid email address")
            return
            
        # Check if customer already exists
        existing = self.customer_db.get_customer(card_id)
        if existing:
            messagebox.showerror("Error", f"Card {card_id} is already registered to {existing['name']}")
            return
            
        # Create customer
        success = self.customer_db.create_customer(card_id, name, email, phone)
        if success:
            messagebox.showinfo("Success", f"Customer {name} registered successfully!\nWelcome bonus: 50 points")
            self.result = card_id
            self.dialog.destroy()
        else:
            messagebox.showerror("Error", "Failed to register customer")
            
    def cancel(self):
        self.dialog.destroy()


class RedemptionDialog:
    def __init__(self, parent, customer, loyalty_manager, callback):
        self.parent = parent
        self.customer = customer
        self.loyalty_manager = loyalty_manager
        self.callback = callback
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Redeem Points")
        self.dialog.geometry("500x400")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        self.setup_dialog()
        self.center_dialog()
        
    def setup_dialog(self):
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title and customer info
        title_label = ttk.Label(main_frame, text="Redeem Points", font=("Arial", 12, "bold"))
        title_label.pack(pady=(0, 10))
        
        info_label = ttk.Label(main_frame, 
                              text=f"Customer: {self.customer['name']}\nAvailable Points: {self.customer['points']}")
        info_label.pack(pady=(0, 20))
        
        # Available rewards
        rewards_label = ttk.Label(main_frame, text="Available Rewards:", font=("Arial", 10, "bold"))
        rewards_label.pack(anchor=tk.W, pady=(0, 10))
        
        # Rewards listbox with scrollbar
        listbox_frame = ttk.Frame(main_frame)
        listbox_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
        
        self.rewards_listbox = tk.Listbox(listbox_frame, height=8)
        scrollbar = ttk.Scrollbar(listbox_frame, orient="vertical", command=self.rewards_listbox.yview)
        self.rewards_listbox.configure(yscrollcommand=scrollbar.set)
        
        self.rewards_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Load rewards
        self.load_rewards()
        
        # Custom points entry
        custom_frame = ttk.Frame(main_frame)
        custom_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(custom_frame, text="Or redeem custom amount:").pack(side=tk.LEFT)
        self.custom_points_var = tk.StringVar()
        custom_entry = ttk.Entry(custom_frame, textvariable=self.custom_points_var, width=10)
        custom_entry.pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Label(custom_frame, text="points").pack(side=tk.RIGHT)
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        ttk.Button(button_frame, text="Cancel", command=self.cancel).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="Redeem Selected", command=self.redeem_selected).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="Redeem Custom", command=self.redeem_custom).pack(side=tk.RIGHT)
        
    def center_dialog(self):
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")
        
    def load_rewards(self):
        available_rewards = self.loyalty_manager.get_available_rewards(self.customer['points'])
        
        self.rewards_data = []
        for reward in available_rewards:
            display_text = f"{reward['name']} - {reward['points_required']} points (${reward['value']:.2f} value)"
            self.rewards_listbox.insert(tk.END, display_text)
            self.rewards_data.append(reward)
            
        if not available_rewards:
            self.rewards_listbox.insert(tk.END, "No rewards available with current points")
            
    def redeem_selected(self):
        selection = self.rewards_listbox.curselection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a reward to redeem")
            return
            
        reward = self.rewards_data[selection[0]]
        
        if messagebox.askyesno("Confirm Redemption", 
                              f"Redeem {reward['points_required']} points for {reward['name']}?"):
            success = self.loyalty_manager.redeem_points(
                self.customer['card_id'], 
                reward['points_required'], 
                reward['name']
            )
            
            if success:
                messagebox.showinfo("Success", f"Successfully redeemed {reward['name']}!")
                self.callback()
                self.dialog.destroy()
            else:
                messagebox.showerror("Error", "Failed to redeem reward")
                
    def redeem_custom(self):
        try:
            points = int(self.custom_points_var.get())
            if points <= 0:
                raise ValueError("Points must be positive")
            if points > self.customer['points']:
                raise ValueError("Insufficient points")
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid points amount: {e}")
            return
            
        if messagebox.askyesno("Confirm Redemption", f"Redeem {points} points?"):
            success = self.loyalty_manager.redeem_points(self.customer['card_id'], points)
            
            if success:
                messagebox.showinfo("Success", f"Successfully redeemed {points} points!")
                self.callback()
                self.dialog.destroy()
            else:
                messagebox.showerror("Error", "Failed to redeem points")
                
    def cancel(self):
        self.dialog.destroy()


class ManualCardDialog:
    def __init__(self, parent):
        self.parent = parent
        self.result = None
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Manual Card Entry")
        self.dialog.geometry("300x150")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        self.setup_dialog()
        self.center_dialog()
        
    def setup_dialog(self):
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(main_frame, text="Enter Card ID:").pack(pady=(0, 10))
        
        self.card_id_var = tk.StringVar()
        entry = ttk.Entry(main_frame, textvariable=self.card_id_var, width=25)
        entry.pack(pady=(0, 20))
        entry.focus()
        
        button_frame = ttk.Frame(main_frame)
        button_frame.pack()
        
        ttk.Button(button_frame, text="Cancel", command=self.cancel).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="OK", command=self.ok).pack(side=tk.RIGHT)
        
        self.dialog.bind('<Return>', lambda e: self.ok())
        self.dialog.bind('<Escape>', lambda e: self.cancel())
        
    def center_dialog(self):
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")
        
    def ok(self):
        card_id = self.card_id_var.get().strip().upper()
        if card_id:
            self.result = card_id
            self.dialog.destroy()
        else:
            messagebox.showerror("Error", "Please enter a card ID")
            
    def cancel(self):
        self.dialog.destroy()


class ReportsWindow:
    def __init__(self, parent, customer_db):
        self.parent = parent
        self.customer_db = customer_db
        
        self.window = tk.Toplevel(parent)
        self.window.title("Reports")
        self.window.geometry("800x600")
        self.window.transient(parent)
        
        self.setup_window()
        
    def setup_window(self):
        # Create notebook for tabs
        notebook = ttk.Notebook(self.window)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Customer summary tab
        self.setup_customer_summary_tab(notebook)
        
        # Statistics tab
        self.setup_statistics_tab(notebook)
        
    def setup_customer_summary_tab(self, notebook):
        frame = ttk.Frame(notebook)
        notebook.add(frame, text="Customer Summary")
        
        # Create treeview
        columns = ("Name", "Card ID", "Points", "Total Spent", "Visits", "Member Since")
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=15)
        
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=120)
            
        # Add scrollbar
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Load data
        customers = self.customer_db.get_all_customers()
        for customer in customers:
            tree.insert("", "end", values=(
                customer['name'],
                customer['card_id'],
                customer['points'],
                f"${customer['total_spent']:.2f}",
                customer['visit_count'],
                customer['member_since']
            ))
            
    def setup_statistics_tab(self, notebook):
        frame = ttk.Frame(notebook, padding="20")
        notebook.add(frame, text="Statistics")
        
        stats = self.customer_db.get_statistics()
        
        # Display statistics
        stats_text = f"""
        Total Customers: {stats['total_customers']}
        Total Points Issued: {stats['total_points']:,}
        Total Revenue: ${stats['total_revenue']:,.2f}
        Recent Transactions (30 days): {stats['recent_transactions']}
        
        Average Points per Customer: {stats['total_points'] / max(1, stats['total_customers']):.1f}
        Average Revenue per Customer: ${stats['total_revenue'] / max(1, stats['total_customers']):.2f}
        """
        
        ttk.Label(frame, text=stats_text, font=("Courier", 11)).pack(anchor=tk.W)


class SettingsWindow:
    def __init__(self, parent, loyalty_manager):
        self.parent = parent
        self.loyalty_manager = loyalty_manager
        
        self.window = tk.Toplevel(parent)
        self.window.title("Settings")
        self.window.geometry("400x300")
        self.window.resizable(False, False)
        self.window.transient(parent)
        
        self.setup_window()
        
    def setup_window(self):
        main_frame = ttk.Frame(self.window, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Points rate setting
        rate_frame = ttk.LabelFrame(main_frame, text="Points Rate", padding="10")
        rate_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(rate_frame, text="Points per dollar spent:").pack(side=tk.LEFT)
        
        self.rate_var = tk.DoubleVar(value=self.loyalty_manager.points_per_dollar)
        rate_spinbox = ttk.Spinbox(rate_frame, from_=0.1, to=10.0, increment=0.1, 
                                  textvariable=self.rate_var, width=10)
        rate_spinbox.pack(side=tk.RIGHT)
        
        # Database actions
        db_frame = ttk.LabelFrame(main_frame, text="Database", padding="10")
        db_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Button(db_frame, text="Backup Database", 
                  command=self.backup_database).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(db_frame, text="Generate Test Data", 
                  command=self.generate_test_data).pack(side=tk.LEFT)
        
        # Save button
        ttk.Button(main_frame, text="Save Settings", 
                  command=self.save_settings).pack(pady=20)
                  
    def save_settings(self):
        self.loyalty_manager.update_points_rate(self.rate_var.get())
        messagebox.showinfo("Settings", "Settings saved successfully!")
        self.window.destroy()
        
    def backup_database(self):
        from tkinter import filedialog
        filename = filedialog.asksaveasfilename(
            defaultextension=".db",
            filetypes=[("Database files", "*.db"), ("All files", "*.*")]
        )
        if filename:
            success = self.loyalty_manager.customer_db.backup_database(filename)
            if success:
                messagebox.showinfo("Backup", "Database backed up successfully!")
            else:
                messagebox.showerror("Backup", "Failed to backup database")
                
    def generate_test_data(self):
        if messagebox.askyesno("Generate Test Data", 
                              "This will create sample transactions.\nContinue?"):
            self.loyalty_manager.simulate_transaction_load(50)
            messagebox.showinfo("Test Data", "Test data generated successfully!")


class CustomerLookupDialog:
    def __init__(self, parent, customer_db):
        self.parent = parent
        self.customer_db = customer_db
        self.result = None
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Customer Lookup")
        self.dialog.geometry("600x400")
        self.dialog.resizable(True, True)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        self.setup_dialog()
        self.center_dialog()
        
        # Wait for dialog to complete
        self.dialog.wait_window()
        
    def setup_dialog(self):
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text="Customer Lookup", 
                               font=("Arial", 14, "bold"))
        title_label.pack(pady=(0, 10))
        
        # Instruction
        instruction_label = ttk.Label(main_frame, 
                                    text="Search for customers by name, email, or phone number:",
                                    font=("Arial", 10))
        instruction_label.pack(pady=(0, 10))
        
        # Search frame
        search_frame = ttk.Frame(main_frame)
        search_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(search_frame, text="Search:").pack(side=tk.LEFT, padx=(0, 5))
        
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side=tk.LEFT, padx=(0, 10))
        self.search_entry.bind('<Return>', self.perform_search)
        self.search_entry.bind('<KeyRelease>', self.on_search_change)
        
        self.search_btn = ttk.Button(search_frame, text="Search", command=self.perform_search)
        self.search_btn.pack(side=tk.LEFT)
        
        # Results frame
        results_frame = ttk.LabelFrame(main_frame, text="Search Results", padding="10")
        results_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
        # Create treeview for results
        columns = ("Name", "Email", "Phone", "Points", "Card ID")
        self.results_tree = ttk.Treeview(results_frame, columns=columns, show="headings", height=8)
        
        # Configure column headings
        self.results_tree.heading("Name", text="Name")
        self.results_tree.heading("Email", text="Email")
        self.results_tree.heading("Phone", text="Phone")
        self.results_tree.heading("Points", text="Points")
        self.results_tree.heading("Card ID", text="Card ID")
        
        # Configure column widths
        self.results_tree.column("Name", width=120)
        self.results_tree.column("Email", width=150)
        self.results_tree.column("Phone", width=100)
        self.results_tree.column("Points", width=80)
        self.results_tree.column("Card ID", width=120)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(results_frame, orient="vertical", command=self.results_tree.yview)
        self.results_tree.configure(yscrollcommand=scrollbar.set)
        
        self.results_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Bind double-click event
        self.results_tree.bind('<Double-1>', self.on_select_customer)
        
        # Button frame
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.select_btn = ttk.Button(button_frame, text="Select Customer", 
                                   command=self.on_select_customer, state="disabled")
        self.select_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(button_frame, text="Cancel", command=self.on_cancel).pack(side=tk.RIGHT)
        
        # Status label
        self.status_var = tk.StringVar(value="Enter search terms and click Search")
        self.status_label = ttk.Label(main_frame, textvariable=self.status_var, 
                                    font=("Arial", 9), foreground="gray")
        self.status_label.pack(pady=(5, 0))
        
        # Focus on search entry
        self.search_entry.focus()
        
    def center_dialog(self):
        self.dialog.update_idletasks()
        width = self.dialog.winfo_width()
        height = self.dialog.winfo_height()
        x = (self.dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (height // 2)
        self.dialog.geometry(f"{width}x{height}+{x}+{y}")
        
    def on_search_change(self, event):
        # Enable search as user types (with minimum 2 characters)
        search_term = self.search_var.get().strip()
        if len(search_term) >= 2:
            self.dialog.after(500, self.perform_search)  # Delay search by 500ms
    
    def perform_search(self, event=None):
        search_term = self.search_var.get().strip()
        
        if not search_term:
            self.status_var.set("Please enter a search term")
            return
            
        if len(search_term) < 2:
            self.status_var.set("Please enter at least 2 characters")
            return
            
        try:
            # Clear previous results
            for item in self.results_tree.get_children():
                self.results_tree.delete(item)
                
            # Perform search
            customers = self.customer_db.search_customers(search_term)
            
            if customers:
                for customer in customers:
                    self.results_tree.insert("", "end", values=(
                        customer['name'],
                        customer['email'] or '',
                        customer['phone'] or '',
                        customer['points'],
                        customer['card_id']
                    ))
                self.status_var.set(f"Found {len(customers)} customer(s)")
                self.select_btn.config(state="normal")
            else:
                self.status_var.set("No customers found")
                self.select_btn.config(state="disabled")
                
        except Exception as e:
            self.status_var.set(f"Search error: {str(e)}")
            print(f"Search error: {e}")
    
    def on_select_customer(self, event=None):
        selection = self.results_tree.selection()
        if not selection:
            messagebox.showwarning("Selection", "Please select a customer from the list")
            return
            
        # Get selected customer data
        item = self.results_tree.item(selection[0])
        values = item['values']
        
        if values:
            card_id = values[4]  # Card ID is the 5th column
            
            # Get full customer data
            customer = self.customer_db.get_customer(card_id)
            if customer:
                self.result = customer
                self.dialog.destroy()
            else:
                messagebox.showerror("Error", "Failed to load customer data")
        else:
            messagebox.showwarning("Selection", "Invalid selection")
    
    def on_cancel(self):
        """Handle cancel button click"""
        self.result = None
        self.dialog.destroy()
