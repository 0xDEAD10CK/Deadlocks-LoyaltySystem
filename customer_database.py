"""
Customer Database Module
Handles customer data storage and retrieval
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Any
import sqlite3
import threading


class CustomerDatabase:
    def __init__(self, db_path: str = "loyalty_customers.db"):
        self.db_path = db_path
        self.lock = threading.Lock()
        self.initialize_database()
        
    def initialize_database(self):
        """Initialize SQLite database with required tables"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Create customers table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS customers (
                    card_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    email TEXT,
                    phone TEXT,
                    points INTEGER DEFAULT 0,
                    member_since TEXT NOT NULL,
                    last_visit TEXT,
                    total_spent REAL DEFAULT 0.0,
                    visit_count INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'active'
                )
            ''')
            
            # Create transactions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    card_id TEXT NOT NULL,
                    date TEXT NOT NULL,
                    type TEXT NOT NULL,
                    amount REAL,
                    points INTEGER NOT NULL,
                    balance INTEGER NOT NULL,
                    description TEXT,
                    FOREIGN KEY (card_id) REFERENCES customers (card_id)
                )
            ''')
            
            # Create rewards table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS rewards (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT,
                    points_required INTEGER NOT NULL,
                    value REAL,
                    active INTEGER DEFAULT 1
                )
            ''')
            
            # Create table_spots table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS table_spots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    card_id TEXT NOT NULL,
                    date TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    cost REAL NOT NULL,
                    free_spots_used INTEGER DEFAULT 0,
                    paid_spots INTEGER DEFAULT 0,
                    store_year INTEGER NOT NULL,
                    FOREIGN KEY (card_id) REFERENCES customers (card_id)
                )
            ''')
            
            # Insert default rewards if table is empty
            cursor.execute('SELECT COUNT(*) FROM rewards')
            if cursor.fetchone()[0] == 0:
                default_rewards = [
                    ("$5 Off", "Get $5 off your next purchase", 100, 5.00),
                    ("$10 Off", "Get $10 off your next purchase", 200, 10.00),
                    ("Free Coffee", "Get a free coffee or tea", 50, 3.50),
                    ("Free Dessert", "Get a free dessert item", 75, 4.00),
                    ("$25 Off", "Get $25 off your next purchase", 500, 25.00)
                ]
                
                cursor.executemany('''
                    INSERT INTO rewards (name, description, points_required, value)
                    VALUES (?, ?, ?, ?)
                ''', default_rewards)
            
            conn.commit()
            conn.close()
            
    def get_customer(self, card_id: str) -> Optional[Dict[str, Any]]:
        """Get customer by card ID"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT card_id, name, email, phone, points, member_since, 
                       last_visit, total_spent, visit_count, status
                FROM customers WHERE card_id = ?
            ''', (card_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'card_id': row[0],
                    'name': row[1],
                    'email': row[2],
                    'phone': row[3],
                    'points': row[4],
                    'member_since': row[5],
                    'last_visit': row[6],
                    'total_spent': row[7],
                    'visit_count': row[8],
                    'status': row[9]
                }
            return None
            
    def create_customer(self, card_id: str, name: str, email: str = "", phone: str = "") -> bool:
        """Create a new customer"""
        with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                member_since = datetime.now().strftime("%Y-%m-%d")
                
                cursor.execute('''
                    INSERT INTO customers (card_id, name, email, phone, member_since)
                    VALUES (?, ?, ?, ?, ?)
                ''', (card_id, name, email, phone, member_since))
                
                # Add welcome bonus transaction
                cursor.execute('''
                    INSERT INTO transactions (card_id, date, type, amount, points, balance, description)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (card_id, datetime.now().isoformat(), "bonus", None, 50, 50, "Welcome bonus"))
                
                # Update customer points
                cursor.execute('''
                    UPDATE customers SET points = 50 WHERE card_id = ?
                ''', (card_id,))
                
                conn.commit()
                conn.close()
                return True
                
            except Exception as e:
                print(f"Error creating customer: {e}")
                return False
                
    def update_customer_points(self, card_id: str, points_change: int, 
                             transaction_type: str, amount: float = None, 
                             description: str = "") -> bool:
        """Update customer points and add transaction record"""
        with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                # Get current customer data
                cursor.execute('SELECT points, total_spent, visit_count FROM customers WHERE card_id = ?', 
                             (card_id,))
                row = cursor.fetchone()
                if not row:
                    return False
                    
                current_points, total_spent, visit_count = row
                new_points = max(0, current_points + points_change)
                
                # Update customer record
                update_data = {
                    'points': new_points,
                    'last_visit': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
                
                if amount and amount > 0:
                    update_data['total_spent'] = total_spent + amount
                    update_data['visit_count'] = visit_count + 1
                
                # Build update query
                set_clause = ', '.join([f"{k} = ?" for k in update_data.keys()])
                values = list(update_data.values()) + [card_id]
                
                cursor.execute(f'UPDATE customers SET {set_clause} WHERE card_id = ?', values)
                
                # Add transaction record
                cursor.execute('''
                    INSERT INTO transactions (card_id, date, type, amount, points, balance, description)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (card_id, datetime.now().isoformat(), transaction_type, amount, 
                      points_change, new_points, description))
                
                conn.commit()
                conn.close()
                return True
                
            except Exception as e:
                print(f"Error updating customer points: {e}")
                return False
                
    def get_transaction_history(self, card_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get transaction history for a customer"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT date, type, amount, points, balance, description
                FROM transactions 
                WHERE card_id = ?
                ORDER BY date DESC
                LIMIT ?
            ''', (card_id, limit))
            
            rows = cursor.fetchall()
            conn.close()
            
            transactions = []
            for row in rows:
                # Parse date and format it nicely
                try:
                    date_obj = datetime.fromisoformat(row[0])
                    formatted_date = date_obj.strftime("%m/%d %H:%M")
                except:
                    formatted_date = row[0]
                
                transactions.append({
                    'date': formatted_date,
                    'type': row[1].title(),
                    'amount': row[2],
                    'points': f"+{row[3]}" if row[3] > 0 else str(row[3]),
                    'balance': row[4],
                    'description': row[5] or ""
                })
                
            return transactions
            
    def get_all_customers(self) -> List[Dict[str, Any]]:
        """Get all customers"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT card_id, name, email, phone, points, member_since, 
                       last_visit, total_spent, visit_count, status
                FROM customers
                ORDER BY name
            ''')
            
            rows = cursor.fetchall()
            conn.close()
            
            customers = []
            for row in rows:
                customers.append({
                    'card_id': row[0],
                    'name': row[1],
                    'email': row[2],
                    'phone': row[3],
                    'points': row[4],
                    'member_since': row[5],
                    'last_visit': row[6],
                    'total_spent': row[7],
                    'visit_count': row[8],
                    'status': row[9]
                })
                
            return customers
            
    def get_rewards(self) -> List[Dict[str, Any]]:
        """Get all available rewards"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, name, description, points_required, value
                FROM rewards
                WHERE active = 1
                ORDER BY points_required
            ''')
            
            rows = cursor.fetchall()
            conn.close()
            
            rewards = []
            for row in rows:
                rewards.append({
                    'id': row[0],
                    'name': row[1],
                    'description': row[2],
                    'points_required': row[3],
                    'value': row[4]
                })
                
            return rewards
            
    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Total customers
            cursor.execute('SELECT COUNT(*) FROM customers')
            total_customers = cursor.fetchone()[0]
            
            # Total points issued
            cursor.execute('SELECT SUM(points) FROM customers')
            total_points = cursor.fetchone()[0] or 0
            
            # Total revenue
            cursor.execute('SELECT SUM(total_spent) FROM customers')
            total_revenue = cursor.fetchone()[0] or 0.0
            
            # Recent transactions count
            cursor.execute('''
                SELECT COUNT(*) FROM transactions 
                WHERE date >= date('now', '-30 days')
            ''')
            recent_transactions = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                'total_customers': total_customers,
                'total_points': total_points,
                'total_revenue': total_revenue,
                'recent_transactions': recent_transactions
            }
            
    def backup_database(self, backup_path: str) -> bool:
        """Create a backup of the database"""
        try:
            import shutil
            shutil.copy2(self.db_path, backup_path)
            return True
        except Exception as e:
            print(f"Error creating backup: {e}")
            return False
            
    def close(self):
        """Close database connection"""
        # SQLite connections are closed automatically
        pass
        
    def get_table_spots_data(self, card_id: str) -> Dict[str, Any]:
        """Get table spots data for a customer"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get current store year
            current_year = datetime.now().year
            
            # Get total spots purchased this year
            cursor.execute('''
                SELECT SUM(paid_spots) FROM table_spots 
                WHERE card_id = ? AND store_year = ?
            ''', (card_id, current_year))
            
            result = cursor.fetchone()
            current_spots = result[0] if result[0] is not None else 0
            
            # Calculate free spots remaining
            free_spots_threshold = 10  # This could be configurable
            if current_spots >= free_spots_threshold:
                # Customer has earned free spots
                cursor.execute('''
                    SELECT SUM(free_spots_used) FROM table_spots 
                    WHERE card_id = ? AND store_year = ?
                ''', (card_id, current_year))
                
                result = cursor.fetchone()
                free_spots_used = result[0] if result[0] is not None else 0
                
                # Calculate how many free spots they've earned
                earned_free_spots = (current_spots // free_spots_threshold) * free_spots_threshold
                free_spots_remaining = earned_free_spots - free_spots_used
            else:
                free_spots_remaining = 0
            
            conn.close()
            
            return {
                'current_spots': current_spots,
                'free_spots_remaining': max(0, free_spots_remaining)
            }
    
    def purchase_table_spots(self, card_id: str, quantity: int, total_cost: float, 
                           free_spots_used: int, paid_spots: int) -> bool:
        """Record table spots purchase"""
        with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                current_year = datetime.now().year
                current_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                
                # Insert table spots record
                cursor.execute('''
                    INSERT INTO table_spots 
                    (card_id, date, quantity, cost, free_spots_used, paid_spots, store_year)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (card_id, current_date, quantity, total_cost, free_spots_used, paid_spots, current_year))
                
                # Add transaction record if there was a cost
                if total_cost > 0:
                    # Get current customer points for balance
                    cursor.execute('SELECT points FROM customers WHERE card_id = ?', (card_id,))
                    current_points = cursor.fetchone()[0] or 0
                    
                    cursor.execute('''
                        INSERT INTO transactions 
                        (card_id, date, type, amount, points, balance, description)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (card_id, current_date, 'table_spots', total_cost, 0, current_points,
                          f"Table spots purchase: {quantity} spots (${total_cost:.2f})"))
                
                # Update customer's total spent
                cursor.execute('''
                    UPDATE customers 
                    SET total_spent = total_spent + ?, last_visit = ?
                    WHERE card_id = ?
                ''', (total_cost, current_date, card_id))
                
                conn.commit()
                conn.close()
                return True
                
            except Exception as e:
                print(f"Error purchasing table spots: {e}")
                conn.rollback()
                conn.close()
                return False
    
    def use_free_table_spots(self, card_id: str, quantity: int) -> bool:
        """Use free table spots"""
        with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                current_year = datetime.now().year
                current_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                
                # Insert table spots record for free usage
                cursor.execute('''
                    INSERT INTO table_spots 
                    (card_id, date, quantity, cost, free_spots_used, paid_spots, store_year)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (card_id, current_date, quantity, 0.0, quantity, 0, current_year))
                
                # Add transaction record
                cursor.execute('SELECT points FROM customers WHERE card_id = ?', (card_id,))
                current_points = cursor.fetchone()[0] or 0
                
                cursor.execute('''
                    INSERT INTO transactions 
                    (card_id, date, type, amount, points, balance, description)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (card_id, current_date, 'table_spots_free', None, 0, current_points,
                      f"Free table spots used: {quantity} spots"))
                
                # Update last visit
                cursor.execute('''
                    UPDATE customers SET last_visit = ? WHERE card_id = ?
                ''', (current_date, card_id))
                
                conn.commit()
                conn.close()
                return True
                
            except Exception as e:
                print(f"Error using free table spots: {e}")
                conn.rollback()
                conn.close()
                return False
                
    def search_customers(self, search_term: str) -> List[Dict[str, Any]]:
        """Search customers by name, email, or phone"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            search_pattern = f"%{search_term}%"
            cursor.execute('''
                SELECT card_id, name, email, phone, points, member_since, 
                       last_visit, total_spent, visit_count, status
                FROM customers 
                WHERE LOWER(name) LIKE LOWER(?) 
                   OR LOWER(email) LIKE LOWER(?) 
                   OR phone LIKE ?
                ORDER BY name
            ''', (search_pattern, search_pattern, search_pattern))
            
            results = []
            for row in cursor.fetchall():
                results.append({
                    'card_id': row[0],
                    'name': row[1],
                    'email': row[2],
                    'phone': row[3],
                    'points': row[4],
                    'member_since': row[5],
                    'last_visit': row[6],
                    'total_spent': row[7],
                    'visit_count': row[8],
                    'status': row[9]
                })
            
            conn.close()
            return results
    
    def get_customer_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Get customer by email address"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT card_id, name, email, phone, points, member_since, 
                       last_visit, total_spent, visit_count, status
                FROM customers WHERE LOWER(email) = LOWER(?)
            ''', (email,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'card_id': row[0],
                    'name': row[1],
                    'email': row[2],
                    'phone': row[3],
                    'points': row[4],
                    'member_since': row[5],
                    'last_visit': row[6],
                    'total_spent': row[7],
                    'visit_count': row[8],
                    'status': row[9]
                }
            return None
    
    def get_customer_by_phone(self, phone: str) -> Optional[Dict[str, Any]]:
        """Get customer by phone number"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT card_id, name, email, phone, points, member_since, 
                       last_visit, total_spent, visit_count, status
                FROM customers WHERE phone = ?
            ''', (phone,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'card_id': row[0],
                    'name': row[1],
                    'email': row[2],
                    'phone': row[3],
                    'points': row[4],
                    'member_since': row[5],
                    'last_visit': row[6],
                    'total_spent': row[7],
                    'visit_count': row[8],
                    'status': row[9]
                }
            return None
