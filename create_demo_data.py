#!/usr/bin/env python3
"""
Create demo customer data for testing
"""

from customer_database import CustomerDatabase
from datetime import datetime

def create_demo_customers():
    """Create demo customers for testing"""
    db = CustomerDatabase()
    
    demo_customers = [
        {
            "card_id": "04A1B2C3D4E5F6",
            "name": "John Doe",
            "email": "john.doe@email.com",
            "phone": "555-0101",
            "points": 150
        },
        {
            "card_id": "04B2C3D4E5F6A7", 
            "name": "Jane Smith",
            "email": "jane.smith@email.com",
            "phone": "555-0102",
            "points": 300
        },
        {
            "card_id": "04C3D4E5F6A7B8",
            "name": "Bob Johnson", 
            "email": "bob.johnson@email.com",
            "phone": "555-0103",
            "points": 75
        },
        {
            "card_id": "04D4E5F6A7B8C9",
            "name": "Alice Brown",
            "email": "alice.brown@email.com", 
            "phone": "555-0104",
            "points": 500
        }
    ]
    
    print("Creating demo customers...")
    
    for customer in demo_customers:
        # Check if customer already exists
        existing = db.get_customer(customer["card_id"])
        if existing:
            print(f"Customer {customer['name']} ({customer['card_id']}) already exists")
            continue
            
        # Add new customer
        success = db.create_customer(
            card_id=customer["card_id"],
            name=customer["name"],
            email=customer["email"],
            phone=customer["phone"]
        )
        
        if success:
            # Update points with initial bonus
            db.update_customer_points(
                card_id=customer["card_id"], 
                points_change=customer["points"], 
                transaction_type="bonus", 
                description="Initial demo points"
            )
            print(f"Created customer: {customer['name']} ({customer['card_id']}) with {customer['points']} points")
        else:
            print(f"Failed to create customer: {customer['name']}")
    
    print("Demo data creation complete!")
    db.close()

if __name__ == "__main__":
    create_demo_customers()
