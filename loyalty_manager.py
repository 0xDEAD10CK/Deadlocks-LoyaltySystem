"""
Loyalty Manager Module
Handles loyalty program logic, points calculation, and rewards
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
import math


class LoyaltyManager:
    def __init__(self, customer_db):
        self.customer_db = customer_db
        self.points_per_dollar = 1  # Default: 1 point per dollar spent
        self.bonus_multipliers = {
            'new_member': 2.0,  # 2x points for first 30 days
            'high_spender': 1.5,  # 1.5x points for customers who spend >$500
            'frequent_visitor': 1.25  # 1.25x points for customers with >20 visits
        }
        
        # Table spots settings
        self.table_spot_price = 5.0  # Default price per table spot
        self.free_spots_threshold = 10  # Number of spots to buy before getting free ones
        
        # Load settings from config
        self._load_settings()
        
    def calculate_points_earned(self, amount: float, customer: Dict[str, Any] = None) -> int:
        """Calculate points earned for a purchase"""
        base_points = math.floor(amount * self.points_per_dollar)
        
        if not customer:
            return base_points
            
        # Apply multipliers
        multiplier = 1.0
        
        # New member bonus (first 30 days)
        if self._is_new_member(customer):
            multiplier *= self.bonus_multipliers['new_member']
            
        # High spender bonus
        if customer.get('total_spent', 0) > 500:
            multiplier *= self.bonus_multipliers['high_spender']
            
        # Frequent visitor bonus
        if customer.get('visit_count', 0) > 20:
            multiplier *= self.bonus_multipliers['frequent_visitor']
            
        return math.floor(base_points * multiplier)
        
    def _is_new_member(self, customer: Dict[str, Any]) -> bool:
        """Check if customer is a new member (within 30 days)"""
        try:
            member_since = datetime.strptime(customer['member_since'], "%Y-%m-%d")
            days_since_joining = (datetime.now() - member_since).days
            return days_since_joining <= 30
        except:
            return False
            
    def process_purchase(self, card_id: str, amount: float) -> Optional[int]:
        """Process a purchase and award points"""
        customer = self.customer_db.get_customer(card_id)
        if not customer:
            return None
            
        points_earned = self.calculate_points_earned(amount, customer)
        
        # Update customer points
        success = self.customer_db.update_customer_points(
            card_id, 
            points_earned, 
            "purchase", 
            amount, 
            f"Purchase: ${amount:.2f}"
        )
        
        if success:
            return points_earned
        return None
        
    def redeem_points(self, card_id: str, points_to_redeem: int, reward_name: str = "") -> bool:
        """Redeem points for rewards"""
        customer = self.customer_db.get_customer(card_id)
        if not customer:
            return False
            
        if customer['points'] < points_to_redeem:
            return False
            
        # Deduct points
        success = self.customer_db.update_customer_points(
            card_id,
            -points_to_redeem,
            "redemption",
            None,
            f"Redeemed: {reward_name}" if reward_name else f"Points redeemed: {points_to_redeem}"
        )
        
        return success
        
    def get_available_rewards(self, customer_points: int) -> List[Dict[str, Any]]:
        """Get rewards that customer can afford"""
        all_rewards = self.customer_db.get_rewards()
        available_rewards = [
            reward for reward in all_rewards 
            if reward['points_required'] <= customer_points
        ]
        return available_rewards
        
    def get_next_reward_target(self, customer_points: int) -> Optional[Dict[str, Any]]:
        """Get the next reward customer is working towards"""
        all_rewards = self.customer_db.get_rewards()
        next_rewards = [
            reward for reward in all_rewards 
            if reward['points_required'] > customer_points
        ]
        
        if next_rewards:
            return min(next_rewards, key=lambda r: r['points_required'])
        return None
        
    def calculate_tier_status(self, customer: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate customer tier based on spending and activity"""
        total_spent = customer.get('total_spent', 0)
        visit_count = customer.get('visit_count', 0)
        
        # Define tiers
        if total_spent >= 1000 and visit_count >= 50:
            tier = "Platinum"
            benefits = ["2x points", "Exclusive offers", "Priority support"]
        elif total_spent >= 500 and visit_count >= 25:
            tier = "Gold"
            benefits = ["1.5x points", "Special offers"]
        elif total_spent >= 200 and visit_count >= 10:
            tier = "Silver"
            benefits = ["1.25x points", "Member discounts"]
        else:
            tier = "Bronze"
            benefits = ["Standard points", "Member pricing"]
            
        # Calculate progress to next tier
        next_tier_requirements = self._get_next_tier_requirements(tier)
        
        return {
            'current_tier': tier,
            'benefits': benefits,
            'next_tier': next_tier_requirements.get('tier'),
            'spending_needed': max(0, next_tier_requirements.get('spending', 0) - total_spent),
            'visits_needed': max(0, next_tier_requirements.get('visits', 0) - visit_count)
        }
        
    def _get_next_tier_requirements(self, current_tier: str) -> Dict[str, Any]:
        """Get requirements for next tier"""
        tiers = {
            "Bronze": {"tier": "Silver", "spending": 200, "visits": 10},
            "Silver": {"tier": "Gold", "spending": 500, "visits": 25},
            "Gold": {"tier": "Platinum", "spending": 1000, "visits": 50},
            "Platinum": {"tier": None, "spending": 0, "visits": 0}
        }
        return tiers.get(current_tier, {"tier": None, "spending": 0, "visits": 0})
        
    def generate_personalized_offers(self, customer: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate personalized offers based on customer behavior"""
        offers = []
        
        # Check visit frequency
        last_visit = customer.get('last_visit')
        if last_visit:
            try:
                last_visit_date = datetime.strptime(last_visit.split()[0], "%Y-%m-%d")
                days_since_visit = (datetime.now() - last_visit_date).days
                
                if days_since_visit > 30:
                    offers.append({
                        'title': "Welcome Back!",
                        'description': "Get 50 bonus points on your next purchase",
                        'points_bonus': 50,
                        'expires': "30 days"
                    })
            except:
                pass
                
        # High spender offers
        if customer.get('total_spent', 0) > 300:
            offers.append({
                'title': "VIP Discount",
                'description': "15% off your next purchase of $50 or more",
                'discount_percent': 15,
                'minimum_purchase': 50,
                'expires': "14 days"
            })
            
        # Points balance offers
        points = customer.get('points', 0)
        if points > 150:
            offers.append({
                'title': "Points Bonus",
                'description': "Redeem 100 points and get 25 bonus points",
                'points_bonus': 25,
                'points_required': 100,
                'expires': "7 days"
            })
            
        return offers
        
    def get_loyalty_statistics(self) -> Dict[str, Any]:
        """Get overall loyalty program statistics"""
        db_stats = self.customer_db.get_statistics()
        
        # Calculate additional metrics
        avg_points_per_customer = (db_stats['total_points'] / db_stats['total_customers'] 
                                 if db_stats['total_customers'] > 0 else 0)
        
        avg_revenue_per_customer = (db_stats['total_revenue'] / db_stats['total_customers'] 
                                  if db_stats['total_customers'] > 0 else 0)
        
        return {
            **db_stats,
            'avg_points_per_customer': avg_points_per_customer,
            'avg_revenue_per_customer': avg_revenue_per_customer,
            'points_per_dollar': self.points_per_dollar
        }
        
    def update_points_rate(self, new_rate: float):
        """Update the points per dollar rate"""
        self.points_per_dollar = max(0.1, min(10.0, new_rate))  # Limit between 0.1 and 10
        
    def manual_points_adjustment(self, card_id: str, points_change: int, reason: str) -> bool:
        """Manually adjust customer points (for corrections, bonuses, etc.)"""
        return self.customer_db.update_customer_points(
            card_id,
            points_change,
            "adjustment",
            None,
            f"Manual adjustment: {reason}"
        )
        
    def simulate_transaction_load(self, num_transactions: int = 100):
        """Generate sample transactions for testing (development only)"""
        import random
        from datetime import timedelta
        
        customers = self.customer_db.get_all_customers()
        if not customers:
            return
            
        for _ in range(num_transactions):
            customer = random.choice(customers)
            amount = round(random.uniform(5.0, 150.0), 2)
            
            # Simulate transaction from random past date
            days_ago = random.randint(1, 90)
            
            # Process the transaction
            self.process_purchase(customer['card_id'], amount)
            
    def _load_settings(self):
        """Load settings from config file"""
        import configparser
        import os
        
        config = configparser.ConfigParser()
        config_file = 'config.ini'
        
        if os.path.exists(config_file):
            config.read(config_file)
            
            # Load loyalty settings
            if 'LOYALTY' in config:
                self.points_per_dollar = config.getfloat('LOYALTY', 'points_per_dollar', fallback=1.0)
                self.table_spot_price = config.getfloat('LOYALTY', 'table_spot_price', fallback=5.0)
                self.free_spots_threshold = config.getint('LOYALTY', 'free_spots_threshold', fallback=10)
    
    def get_setting(self, setting_name: str, default_value=None):
        """Get a specific setting value"""
        settings_map = {
            'points_per_dollar': self.points_per_dollar,
            'table_spot_price': self.table_spot_price,
            'free_spots_threshold': self.free_spots_threshold
        }
        return settings_map.get(setting_name, default_value)
    
    def update_setting(self, setting_name: str, value):
        """Update a specific setting"""
        if setting_name == 'points_per_dollar':
            self.points_per_dollar = float(value)
        elif setting_name == 'table_spot_price':
            self.table_spot_price = float(value)
        elif setting_name == 'free_spots_threshold':
            self.free_spots_threshold = int(value)
    
    def get_table_spots_info(self, card_id: str) -> Dict[str, Any]:
        """Get table spots information for a customer"""
        try:
            # Get table spots data from database
            spots_data = self.customer_db.get_table_spots_data(card_id)
            current_spots = spots_data.get('current_spots', 0)
            free_spots_remaining = spots_data.get('free_spots_remaining', 0)
            
            return {
                'current_spots': current_spots,
                'free_spots_remaining': free_spots_remaining,
                'spots_until_free': max(0, self.free_spots_threshold - current_spots),
                'table_spot_price': self.table_spot_price
            }
        except Exception as e:
            print(f"Error getting table spots info: {e}")
            return {
                'current_spots': 0,
                'free_spots_remaining': 0,
                'spots_until_free': self.free_spots_threshold,
                'table_spot_price': self.table_spot_price
            }
    
    def purchase_table_spots(self, card_id: str, quantity: int) -> bool:
        """Purchase table spots for a customer"""
        try:
            # Get current spots info
            spots_info = self.get_table_spots_info(card_id)
            free_spots_remaining = spots_info['free_spots_remaining']
            
            # Calculate costs
            free_spots_used = min(quantity, free_spots_remaining)
            paid_spots = quantity - free_spots_used
            total_cost = paid_spots * self.table_spot_price
            
            # Process the purchase
            success = self.customer_db.purchase_table_spots(
                card_id, quantity, total_cost, free_spots_used, paid_spots
            )
            
            return success
        except Exception as e:
            print(f"Error purchasing table spots: {e}")
            return False
    
    def use_free_table_spots(self, card_id: str, quantity: int) -> bool:
        """Use free table spots for a customer"""
        try:
            spots_info = self.get_table_spots_info(card_id)
            if spots_info['free_spots_remaining'] >= quantity:
                return self.customer_db.use_free_table_spots(card_id, quantity)
            return False
        except Exception as e:
            print(f"Error using free table spots: {e}")
            return False
