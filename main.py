#!/usr/bin/env python3
"""
NFC Loyalty Program Application
A tkinter-based GUI application for managing customer loyalty using NFC cards
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
from datetime import datetime
import json
import os
import atexit
import signal
import sys
from typing import Optional, Dict, Any

from nfc_manager import NFCManager
from customer_database import CustomerDatabase
from loyalty_manager import LoyaltyManager


class LoyaltyProgramApp:
    def __init__(self, root):
        self.root = root
        self.root.title("NFC Loyalty Program System")
        self.root.geometry("800x750")
        self.root.resizable(True, True)
        
        # Register cleanup functions for emergency situations
        atexit.register(self.emergency_cleanup)
        try:
            signal.signal(signal.SIGINT, self.signal_handler)
            signal.signal(signal.SIGTERM, self.signal_handler)
        except (AttributeError, ValueError):
            # Signal handling not available on some platforms
            pass
        
        # Initialize managers
        self.customer_db = CustomerDatabase()
        self.loyalty_manager = LoyaltyManager(self.customer_db)
        
        # Initialize NFC manager in background to avoid blocking GUI
        self.nfc_manager = None
        self.nfc_initialization_complete = False
        
        # Current session data
        self.current_customer = None
        self.scanning_active = False
        self.last_detected_card = None
        self.last_detection_time = 0
        self.pending_new_card_id = None  # Store new card ID for registration
        
        # Setup GUI
        self.setup_gui()
        
        # Initialize NFC manager in background thread
        self.initialize_nfc_manager()
        
        # Start NFC scanning thread (will wait for NFC manager to be ready)
        self.start_nfc_scanning()
        
    def setup_gui(self):
        """Setup the main GUI interface"""
        # Create main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="NFC Loyalty Program", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        # NFC Status Frame
        self.setup_nfc_status_frame(main_frame)
        
        # Customer Information Frame
        self.setup_customer_info_frame(main_frame)
        
        # Transaction Frame
        self.setup_transaction_frame(main_frame)
        
        # History Frame
        self.setup_history_frame(main_frame)
        
        # Control Buttons
        self.setup_control_buttons(main_frame)
        
    def setup_nfc_status_frame(self, parent):
        """Setup NFC status display"""
        nfc_frame = ttk.LabelFrame(parent, text="NFC Scanner Status", padding="10")
        nfc_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.nfc_status_label = ttk.Label(nfc_frame, text="Initializing NFC scanner...", 
                                         font=("Arial", 10))
        self.nfc_status_label.grid(row=0, column=0, sticky=tk.W)
        
        self.scan_indicator = ttk.Label(nfc_frame, text="●", foreground="red", 
                                       font=("Arial", 12))
        self.scan_indicator.grid(row=0, column=1, sticky=tk.E)
        
    def setup_customer_info_frame(self, parent):
        """Setup customer information display"""
        customer_frame = ttk.LabelFrame(parent, text="Customer Information", padding="10")
        customer_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        customer_frame.columnconfigure(1, weight=1)
        
        # Customer ID
        ttk.Label(customer_frame, text="Customer ID:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        self.customer_id_var = tk.StringVar(value="No card detected")
        self.customer_id_label = ttk.Label(customer_frame, textvariable=self.customer_id_var, 
                                          font=("Arial", 10, "bold"))
        self.customer_id_label.grid(row=0, column=1, sticky=tk.W)
        
        # Customer Name
        ttk.Label(customer_frame, text="Name:").grid(row=1, column=0, sticky=tk.W, padx=(0, 10))
        self.customer_name_var = tk.StringVar(value="")
        self.customer_name_label = ttk.Label(customer_frame, textvariable=self.customer_name_var)
        self.customer_name_label.grid(row=1, column=1, sticky=tk.W)
        
        # Points Balance
        ttk.Label(customer_frame, text="Points Balance:").grid(row=2, column=0, sticky=tk.W, padx=(0, 10))
        self.points_var = tk.StringVar(value="0")
        self.points_label = ttk.Label(customer_frame, textvariable=self.points_var, 
                                     font=("Arial", 10, "bold"), foreground="blue")
        self.points_label.grid(row=2, column=1, sticky=tk.W)
        
        # Member Since
        ttk.Label(customer_frame, text="Member Since:").grid(row=3, column=0, sticky=tk.W, padx=(0, 10))
        self.member_since_var = tk.StringVar(value="")
        self.member_since_label = ttk.Label(customer_frame, textvariable=self.member_since_var)
        self.member_since_label.grid(row=3, column=1, sticky=tk.W)
        
        # Initialize table spots status variable
        self.table_spots_status_var = tk.StringVar(value="")
        
    def setup_transaction_frame(self, parent):
        """Setup transaction processing"""
        transaction_frame = ttk.LabelFrame(parent, text="New Transaction", padding="10")
        transaction_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        transaction_frame.columnconfigure(1, weight=1)
        
        # Purchase Amount
        ttk.Label(transaction_frame, text="Purchase Amount ($):").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        self.amount_var = tk.StringVar()
        self.amount_entry = ttk.Entry(transaction_frame, textvariable=self.amount_var, width=15)
        self.amount_entry.grid(row=0, column=1, sticky=tk.W, padx=(0, 10))
        
        # Transaction buttons
        self.process_btn = ttk.Button(transaction_frame, text="Process Purchase", 
                                     command=self.process_purchase, state="disabled")
        self.process_btn.grid(row=0, column=2, padx=(10, 0))
        
        self.redeem_btn = ttk.Button(transaction_frame, text="Redeem Points", 
                                    command=self.redeem_points, state="disabled")
        self.redeem_btn.grid(row=0, column=3, padx=(10, 0))
        
        # Table Spots Section
        table_frame = ttk.Frame(transaction_frame)
        table_frame.grid(row=1, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(10, 0))
        
        ttk.Label(table_frame, text="Table Spots:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        
        # Table spots quantity
        self.table_spots_var = tk.StringVar(value="1")
        ttk.Label(table_frame, text="Quantity:").grid(row=0, column=1, sticky=tk.W, padx=(10, 5))
        table_spots_entry = ttk.Entry(table_frame, textvariable=self.table_spots_var, width=5)
        table_spots_entry.grid(row=0, column=2, sticky=tk.W, padx=(0, 10))
        
        # Table spots purchase button
        self.table_spots_btn = ttk.Button(table_frame, text="Purchase Table Spots", 
                                         command=self.purchase_table_spots, state="disabled")
        self.table_spots_btn.grid(row=0, column=3, padx=(10, 0))
        
        # Table spots status display
        self.table_spots_status_label = ttk.Label(table_frame, textvariable=self.table_spots_status_var, 
                                                 font=("Arial", 9), foreground="green")
        self.table_spots_status_label.grid(row=1, column=0, columnspan=4, sticky=tk.W, pady=(5, 0))
        
    def setup_history_frame(self, parent):
        """Setup transaction history display"""
        history_frame = ttk.LabelFrame(parent, text="Recent Transactions", padding="10")
        history_frame.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        history_frame.columnconfigure(0, weight=1)
        history_frame.rowconfigure(0, weight=1)
        
        # Create treeview for transaction history
        columns = ("Date", "Type", "Amount", "Points", "Balance")
        self.history_tree = ttk.Treeview(history_frame, columns=columns, show="headings", height=8)
        
        # Configure column headings
        for col in columns:
            self.history_tree.heading(col, text=col)
            self.history_tree.column(col, width=100)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(history_frame, orient="vertical", command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=scrollbar.set)
        
        self.history_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
    def setup_control_buttons(self, parent):
        """Setup control buttons"""
        button_frame = ttk.Frame(parent)
        button_frame.grid(row=5, column=0, columnspan=2, pady=(10, 0))
        
        ttk.Button(button_frame, text="Register New Customer", 
                  command=self.register_new_customer).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(button_frame, text="Manual Card Entry", 
                  command=self.manual_card_entry).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(button_frame, text="Customer Lookup", 
                  command=self.customer_lookup).pack(side=tk.LEFT, padx=(0, 10))
        
        # Add simulate card button placeholder (will be shown if needed after NFC init)
        self.simulate_button = ttk.Button(button_frame, text="Simulate Card", 
                                         command=self.simulate_card_scan)
        # Don't pack it yet - will be packed in on_nfc_initialization_complete if needed
        
        ttk.Button(button_frame, text="Reports", 
                  command=self.show_reports).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(button_frame, text="Settings", 
                  command=self.show_settings).pack(side=tk.LEFT, padx=(0, 10))
        
    def initialize_nfc_manager(self):
        """Initialize NFC manager in background thread"""
        def init_nfc():
            try:
                self.nfc_manager = NFCManager()
                self.nfc_initialization_complete = True
                # Update GUI on main thread
                self.root.after(0, self.on_nfc_initialization_complete)
            except Exception as e:
                print(f"NFC initialization error: {e}")
                # Create a dummy NFC manager that always fails
                self.nfc_manager = type('DummyNFC', (), {
                    'is_connected': lambda: False,
                    'scan_for_card': lambda timeout=1.0: None,
                    'cleanup': lambda: None
                })()
                self.nfc_initialization_complete = True
                self.root.after(0, self.on_nfc_initialization_complete)
        
        # Start initialization in background
        init_thread = threading.Thread(target=init_nfc, daemon=True)
        init_thread.start()
        
    def on_nfc_initialization_complete(self):
        """Called when NFC initialization is complete"""
        # Update the simulate button visibility
        if hasattr(self, 'simulate_button'):
            if not self.nfc_manager.is_connected():
                self.simulate_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # Update initial status
        self.update_nfc_status()
        
    def start_nfc_scanning(self):
        """Start NFC scanning in a separate thread"""
        def scan_loop():
            self.scanning_active = True
            while self.scanning_active:
                try:
                    # Wait for NFC manager to be initialized
                    if not self.nfc_initialization_complete or not self.nfc_manager:
                        time.sleep(0.5)
                        continue
                        
                    card_id = self.nfc_manager.scan_for_card()
                    if card_id:
                        self.root.after(0, self.on_card_detected, card_id)
                    
                    # Adjust sleep time based on connection status
                    if self.nfc_manager.is_connected():
                        time.sleep(0.5)  # Fast scanning when hardware connected
                    else:
                        time.sleep(2.0)  # Slower scanning in simulation mode
                        
                except Exception as e:
                    print(f"NFC scanning error: {e}")
                    time.sleep(2)
        
        self.nfc_thread = threading.Thread(target=scan_loop, daemon=True)
        self.nfc_thread.start()
        
        # Update status indicator
        self.update_nfc_status()
        
    def update_nfc_status(self):
        """Update NFC status indicator"""
        if not self.nfc_initialization_complete:
            self.nfc_status_label.config(text="NFC Scanner: Initializing...")
            self.scan_indicator.config(foreground="yellow")
        elif self.nfc_manager and self.nfc_manager.is_connected():
            self.nfc_status_label.config(text="NFC Scanner: Connected and Ready")
            self.scan_indicator.config(foreground="green")
        else:
            self.nfc_status_label.config(text="NFC Scanner: Simulation Mode (Connect hardware for real scanning)")
            self.scan_indicator.config(foreground="orange")
        
        # Schedule next update
        self.root.after(2000, self.update_nfc_status)
        
    def on_card_detected(self, card_id: str):
        """Handle NFC card detection"""
        import time
        
        # Debounce card detection to avoid duplicate triggers
        current_time = time.time()
        if (self.last_detected_card == card_id and 
            current_time - self.last_detection_time < 3.0):  # 3 second debounce
            return
            
        self.last_detected_card = card_id
        self.last_detection_time = current_time
        
        print(f"Card detected: {card_id}")
        
        # Load customer data
        customer = self.customer_db.get_customer(card_id)
        
        if customer:
            self.current_customer = customer
            self.display_customer_info(customer)
            self.load_transaction_history(card_id)
            self.enable_transaction_buttons()
            
            # Show a brief status message instead of popup
            self.nfc_status_label.config(text=f"Customer loaded: {customer['name']}")
            self.root.after(3000, lambda: self.update_nfc_status())  # Reset status after 3 seconds
            
        else:
            # New card detected - store for registration and show registration option
            self.current_customer = None
            self.clear_customer_info()
            self.customer_id_var.set(f"New Card: {card_id}")
            self.disable_transaction_buttons()
            
            # Store the new card ID for registration
            self.pending_new_card_id = card_id
            
            # Update status to show new card and offer registration
            self.nfc_status_label.config(text=f"New card detected: {card_id} - Click 'Register New Customer' to register")
            self.root.after(8000, lambda: self.update_nfc_status())  # Reset status after 8 seconds
            
            # Auto-offer registration (optional - can be enabled/disabled)
            self.root.after(1000, lambda: self.offer_new_card_registration(card_id))
    
    def display_customer_info(self, customer: Dict[str, Any]):
        """Display customer information in the GUI"""
        self.customer_id_var.set(customer['card_id'])
        self.customer_name_var.set(customer['name'])
        self.points_var.set(str(customer['points']))
        self.member_since_var.set(customer['member_since'])
        self.update_table_spots_status(customer['card_id'])
        
    def clear_customer_info(self):
        """Clear customer information display"""
        self.customer_name_var.set("")
        self.points_var.set("0")
        self.member_since_var.set("")
        self.table_spots_status_var.set("")
        
    def update_table_spots_status(self, card_id: str):
        """Update table spots status display"""
        try:
            spots_info = self.loyalty_manager.get_table_spots_info(card_id)
            current_spots = spots_info.get('current_spots', 0)
            free_spots_remaining = spots_info.get('free_spots_remaining', 0)
            
            if free_spots_remaining > 0:
                self.table_spots_status_var.set(f"FREE SPOTS REMAINING: {free_spots_remaining}")
            else:
                self.table_spots_status_var.set(f"Table spots purchased this year: {current_spots}/10")
        except Exception as e:
            print(f"Error updating table spots status: {e}")
            self.table_spots_status_var.set("")
        
    def load_transaction_history(self, card_id: str):
        """Load and display transaction history"""
        # Clear existing items
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
            
        # Load transactions
        transactions = self.customer_db.get_transaction_history(card_id)
        
        for transaction in transactions[-10:]:  # Show last 10 transactions
            self.history_tree.insert("", "end", values=(
                transaction['date'],
                transaction['type'],
                f"${transaction['amount']:.2f}" if transaction['amount'] else "",
                transaction['points'],
                transaction['balance']
            ))
    
    def enable_transaction_buttons(self):
        """Enable transaction processing buttons"""
        self.process_btn.config(state="normal")
        self.redeem_btn.config(state="normal")
        self.table_spots_btn.config(state="normal")
        
    def disable_transaction_buttons(self):
        """Disable transaction processing buttons"""
        self.process_btn.config(state="disabled")
        self.redeem_btn.config(state="disabled")
        self.table_spots_btn.config(state="disabled")
        
    def purchase_table_spots(self):
        """Purchase table spots for the current customer"""
        if not self.current_customer:
            messagebox.showerror("Error", "No customer card detected")
            return
            
        try:
            quantity = int(self.table_spots_var.get())
            if quantity <= 0:
                raise ValueError("Quantity must be positive")
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid quantity")
            return
            
        # Check if customer has free spots available
        spots_info = self.loyalty_manager.get_table_spots_info(self.current_customer['card_id'])
        free_spots_remaining = spots_info.get('free_spots_remaining', 0)
        
        if free_spots_remaining >= quantity:
            # Use free spots
            success = self.loyalty_manager.use_free_table_spots(
                self.current_customer['card_id'], quantity)
            
            if success:
                self.update_table_spots_status(self.current_customer['card_id'])
                self.load_transaction_history(self.current_customer['card_id'])
                self.table_spots_var.set("1")  # Reset quantity
                
                messagebox.showinfo("Free Table Spots Used", 
                                  f"Used {quantity} free table spots!\n"
                                  f"Remaining free spots: {free_spots_remaining - quantity}")
            else:
                messagebox.showerror("Error", "Failed to use free table spots")
        else:
            # Calculate cost for paid spots
            paid_spots_needed = quantity - free_spots_remaining
            table_spot_price = self.loyalty_manager.get_setting('table_spot_price', 5.0)
            total_cost = paid_spots_needed * table_spot_price
            
            # Confirm purchase
            message = f"Purchase {quantity} table spots"
            if free_spots_remaining > 0:
                message += f"\n\n{free_spots_remaining} free spots will be used"
                message += f"\n{paid_spots_needed} spots will cost ${total_cost:.2f}"
            else:
                message += f" for ${total_cost:.2f}"
            
            if messagebox.askyesno("Confirm Purchase", f"{message}\n\nProceed?"):
                success = self.loyalty_manager.purchase_table_spots(
                    self.current_customer['card_id'], quantity)
                
                if success:
                    self.update_table_spots_status(self.current_customer['card_id'])
                    self.load_transaction_history(self.current_customer['card_id'])
                    self.table_spots_var.set("1")  # Reset quantity
                    
                    result_message = f"Purchased {quantity} table spots"
                    if free_spots_remaining > 0:
                        result_message += f"\n{free_spots_remaining} free spots used"
                        result_message += f"\nPaid ${total_cost:.2f} for {paid_spots_needed} spots"
                    else:
                        result_message += f" for ${total_cost:.2f}"
                    
                    # Check if customer now qualifies for free spots
                    updated_info = self.loyalty_manager.get_table_spots_info(self.current_customer['card_id'])
                    if updated_info.get('free_spots_remaining', 0) > 0:
                        result_message += f"\n\nCongratulations! You now have {updated_info['free_spots_remaining']} free table spots!"
                    
                    messagebox.showinfo("Purchase Complete", result_message)
                else:
                    messagebox.showerror("Error", "Failed to purchase table spots")
        
    def process_purchase(self):
        """Process a purchase transaction"""
        if not self.current_customer:
            messagebox.showerror("Error", "No customer card detected")
            return
            
        try:
            amount = float(self.amount_var.get())
            if amount <= 0:
                raise ValueError("Amount must be positive")
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid purchase amount")
            return
            
        # Process the purchase
        points_earned = self.loyalty_manager.process_purchase(
            self.current_customer['card_id'], amount)
        
        if points_earned is not None:
            # Update display
            self.current_customer = self.customer_db.get_customer(self.current_customer['card_id'])
            self.display_customer_info(self.current_customer)
            self.load_transaction_history(self.current_customer['card_id'])
            
            # Clear amount field
            self.amount_var.set("")
            
            messagebox.showinfo("Purchase Processed", 
                              f"Purchase of ${amount:.2f} processed!\n"
                              f"Points earned: {points_earned}\n"
                              f"New balance: {self.current_customer['points']} points")
        else:
            messagebox.showerror("Error", "Failed to process purchase")
    
    def redeem_points(self):
        """Redeem points for rewards"""
        if not self.current_customer:
            messagebox.showerror("Error", "No customer card detected")
            return
            
        # This would open a redemption dialog
        RedemptionDialog(self.root, self.current_customer, self.loyalty_manager, 
                        self.on_redemption_complete)
    
    def on_redemption_complete(self):
        """Callback when redemption is complete"""
        if self.current_customer:
            self.current_customer = self.customer_db.get_customer(self.current_customer['card_id'])
            self.display_customer_info(self.current_customer)
            self.load_transaction_history(self.current_customer['card_id'])
    
    def register_new_customer(self):
        """Open customer registration dialog"""
        # Use pending card ID if available, otherwise None for manual entry
        card_id_to_use = self.pending_new_card_id
        dialog = CustomerRegistrationDialog(self.root, self.customer_db, card_id_to_use)
        
        # If registration was successful, clear the pending card and load the new customer
        if dialog.result:
            self.pending_new_card_id = None
            # Load the newly registered customer directly
            if card_id_to_use:
                customer = self.customer_db.get_customer(card_id_to_use)
                if customer:
                    self.current_customer = customer
                    self.display_customer_info(customer)
                    self.load_transaction_history(card_id_to_use)
                    self.enable_transaction_buttons()
                    
                    # Show success message
                    self.nfc_status_label.config(text=f"New customer registered and loaded: {customer['name']}")
                    self.root.after(3000, lambda: self.update_nfc_status())  # Reset status after 3 seconds
        
    def register_customer_with_card(self, card_id: str):
        """Register a customer with a specific card ID"""
        self.pending_new_card_id = card_id
        self.register_new_customer()

    def offer_new_card_registration(self, card_id: str):
        """Offer to register a newly detected card"""
        if messagebox.askyesno("New NFC Card", 
                              f"New NFC card detected: {card_id}\n\n"
                              f"Would you like to register this customer now?\n\n"
                              f"Click 'Yes' to register immediately, or\n"
                              f"Click 'No' to register later using 'Register New Customer' button."):
            self.register_customer_with_card(card_id)
        
    def manual_card_entry(self):
        """Allow manual entry of card ID"""
        dialog = ManualCardDialog(self.root)
        if dialog.result:
            self.on_card_detected(dialog.result)
    
    def customer_lookup(self):
        """Open customer lookup dialog for manual customer selection"""
        dialog = CustomerLookupDialog(self.root, self.customer_db)
        if dialog.result:
            customer = dialog.result
            self.current_customer = customer
            self.display_customer_info(customer)
            self.load_transaction_history(customer['card_id'])
            self.enable_transaction_buttons()
            
            # Show success message
            self.nfc_status_label.config(text=f"Customer manually loaded: {customer['name']}")
            self.root.after(3000, lambda: self.update_nfc_status())  # Reset status after 3 seconds
    
    def simulate_card_scan(self):
        """Manually trigger a simulated card scan"""
        import random
        test_cards = [
            "04A1B2C3D4E5F6",  # John Doe (from demo)
            "04B2C3D4E5F6A7",  # Jane Smith (from demo)
            "04C3D4E5F6A7B8",  # Bob Johnson (from demo)
            "04D4E5F6A7B8C9",  # New customer
            "04E5F6A7B8C9DA"   # Another new customer
        ]
        card_id = random.choice(test_cards)
        self.on_card_detected(card_id)
    
    def show_reports(self):
        """Show reports window"""
        ReportsWindow(self.root, self.customer_db)
        
    def show_settings(self):
        """Show settings window"""
        SettingsWindow(self.root, self.loyalty_manager)
        
    def on_closing(self):
        """Handle application closing with proper cleanup"""
        print("Application closing - performing cleanup...")
        
        # Stop scanning first
        self.scanning_active = False
        
        # Give scanning thread time to stop
        if hasattr(self, 'nfc_thread') and self.nfc_thread.is_alive():
            print("Waiting for NFC scanning thread to stop...")
            time.sleep(1)  # Give thread time to exit gracefully
        
        # Cleanup NFC manager
        if self.nfc_manager:
            try:
                self.nfc_manager.cleanup()
            except Exception as e:
                print(f"Error during NFC cleanup: {e}")
        
        # Cleanup database
        if self.customer_db:
            try:
                self.customer_db.close()
            except Exception as e:
                print(f"Error during database cleanup: {e}")
        
        print("Cleanup completed")
        self.root.destroy()
        
    def signal_handler(self, signum, frame):
        """Handle system signals (Ctrl+C, etc.)"""
        print(f"Received signal {signum} - initiating emergency cleanup...")
        self.emergency_cleanup()
        sys.exit(0)
        
    def emergency_cleanup(self):
        """Emergency cleanup function for unexpected exits"""
        try:
            if hasattr(self, 'scanning_active'):
                self.scanning_active = False
                
            if hasattr(self, 'nfc_manager') and self.nfc_manager:
                self.nfc_manager.force_disconnect()
                
            if hasattr(self, 'customer_db') and self.customer_db:
                self.customer_db.close()
                
            print("Emergency cleanup completed")
        except Exception as e:
            print(f"Error during emergency cleanup: {e}")


# Dialog classes will be imported from separate modules
from dialogs import (CustomerRegistrationDialog, RedemptionDialog, 
                    ManualCardDialog, ReportsWindow, SettingsWindow, CustomerLookupDialog)


def main():
    """Main application entry point"""
    root = tk.Tk()
    app = LoyaltyProgramApp(root)
    
    # Handle window closing
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    
    # Start the GUI event loop
    root.mainloop()


if __name__ == "__main__":
    main()
