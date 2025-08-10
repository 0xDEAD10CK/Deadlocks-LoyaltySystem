#!/usr/bin/env python3
"""
Test the customer lookup dialog functionality
"""

import tkinter as tk
from customer_database import CustomerDatabase
from dialogs import CustomerLookupDialog

def test_customer_lookup():
    """Test the customer lookup dialog"""
    # Create root window
    root = tk.Tk()
    root.title("Customer Lookup Test")
    root.geometry("300x200")
    
    # Initialize database
    db = CustomerDatabase()
    
    def open_lookup():
        """Open the customer lookup dialog"""
        dialog = CustomerLookupDialog(root, db)
        if dialog.result:
            customer = dialog.result
            result_label.config(text=f"Selected: {customer['name']} ({customer['card_id']}) - {customer['points']} points")
        else:
            result_label.config(text="No customer selected")
    
    # Create test UI
    frame = tk.Frame(root, padx=20, pady=20)
    frame.pack(fill=tk.BOTH, expand=True)
    
    tk.Label(frame, text="Customer Lookup Test", font=("Arial", 14, "bold")).pack(pady=10)
    
    tk.Button(frame, text="Open Customer Lookup", command=open_lookup, 
              font=("Arial", 12)).pack(pady=10)
    
    result_label = tk.Label(frame, text="Click button to test lookup", 
                           font=("Arial", 10), wraplength=250)
    result_label.pack(pady=10)
    
    tk.Button(frame, text="Exit", command=root.quit, 
              font=("Arial", 10)).pack(pady=10)
    
    # Start the GUI
    root.mainloop()
    
    # Cleanup
    db.close()

if __name__ == "__main__":
    test_customer_lookup()
