# ============================================
# SMARTSERVE DATABASE SYSTEM
# ============================================
# Using SQLite for easy setup (can switch to PostgreSQL/MySQL later)

import sqlite3
from datetime import datetime
import json
from contextlib import contextmanager

class SmartServeDatabase:
    """
    Complete database management for SmartServe platform
    """
    
    def __init__(self, db_path='smartserve.db'):
        self.db_path = db_path
        self.init_database()
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Return rows as dictionaries
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def init_database(self):
        """Create all tables"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # 1. DONORS TABLE
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS donors (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    type TEXT,
                    email TEXT,
                    phone TEXT,
                    address TEXT,
                    latitude REAL NOT NULL,
                    longitude REAL NOT NULL,
                    rating REAL DEFAULT 0,
                    total_donations INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 2. RECEIVERS TABLE (NGOs/Individuals)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS receivers (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    type TEXT NOT NULL,
                    email TEXT,
                    phone TEXT,
                    address TEXT,
                    latitude REAL NOT NULL,
                    longitude REAL NOT NULL,
                    preferred_radius INTEGER DEFAULT 5,
                    total_received INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 3. DELIVERY PARTNERS TABLE
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS delivery_partners (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    email TEXT,
                    phone TEXT NOT NULL,
                    vehicle_type TEXT DEFAULT 'bike',
                    latitude REAL,
                    longitude REAL,
                    status TEXT DEFAULT 'available',
                    rating REAL DEFAULT 0,
                    total_deliveries INTEGER DEFAULT 0,
                    earnings REAL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 4. FOOD ITEMS TABLE
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS food_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    donor_id TEXT NOT NULL,
                    food_type TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    unit TEXT DEFAULT 'servings',
                    expiry_time TIMESTAMP,
                    available BOOLEAN DEFAULT 1,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (donor_id) REFERENCES donors(id)
                )
            ''')
            
            # 5. ORDERS/DELIVERIES TABLE
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_number TEXT UNIQUE NOT NULL,
                    donor_id TEXT NOT NULL,
                    receiver_id TEXT NOT NULL,
                    partner_id TEXT,
                    food_item_id INTEGER NOT NULL,
                    pickup_lat REAL NOT NULL,
                    pickup_lon REAL NOT NULL,
                    drop_lat REAL NOT NULL,
                    drop_lon REAL NOT NULL,
                    distance_km REAL NOT NULL,
                    eta_minutes REAL NOT NULL,
                    base_charge REAL NOT NULL,
                    total_charge REAL NOT NULL,
                    status TEXT DEFAULT 'pending',
                    pickup_time TIMESTAMP,
                    delivery_time TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (donor_id) REFERENCES donors(id),
                    FOREIGN KEY (receiver_id) REFERENCES receivers(id),
                    FOREIGN KEY (partner_id) REFERENCES delivery_partners(id),
                    FOREIGN KEY (food_item_id) REFERENCES food_items(id)
                )
            ''')
            
            # 6. CHARGES TABLE
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS charges (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL,
                    base_charge REAL NOT NULL,
                    peak_surcharge REAL DEFAULT 0,
                    food_surcharge REAL DEFAULT 0,
                    vehicle_charge REAL DEFAULT 0,
                    bulk_discount REAL DEFAULT 0,
                    receiver_discount REAL DEFAULT 0,
                    platform_fee REAL DEFAULT 0,
                    tax REAL DEFAULT 0,
                    grand_total REAL NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (order_id) REFERENCES orders(id)
                )
            ''')
            
            # 7. MATCHES TABLE (Tracking matching history)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS matches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    receiver_id TEXT NOT NULL,
                    donor_id TEXT NOT NULL,
                    distance_km REAL NOT NULL,
                    search_radius INTEGER NOT NULL,
                    matched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    order_created BOOLEAN DEFAULT 0,
                    FOREIGN KEY (receiver_id) REFERENCES receivers(id),
                    FOREIGN KEY (donor_id) REFERENCES donors(id)
                )
            ''')
            
            # 8. DELIVERY TRACKING TABLE
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS delivery_tracking (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL,
                    partner_id TEXT NOT NULL,
                    latitude REAL NOT NULL,
                    longitude REAL NOT NULL,
                    status TEXT NOT NULL,
                    notes TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (order_id) REFERENCES orders(id),
                    FOREIGN KEY (partner_id) REFERENCES delivery_partners(id)
                )
            ''')
            
            print("✅ Database initialized successfully!")
    
    # ============================================
    # DONOR OPERATIONS
    # ============================================
    
    def add_donor(self, donor_data):
        """Add a new donor"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO donors (id, name, type, email, phone, address, latitude, longitude)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                donor_data['id'],
                donor_data['name'],
                donor_data.get('type', 'restaurant'),
                donor_data.get('email'),
                donor_data.get('phone'),
                donor_data.get('address'),
                donor_data['latitude'],
                donor_data['longitude']
            ))
            return cursor.lastrowid
    
    def get_donor(self, donor_id):
        """Get donor by ID"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM donors WHERE id = ?', (donor_id,))
            return dict(cursor.fetchone()) if cursor.fetchone() else None
    
    def get_all_donors(self, available_only=True):
        """Get all donors"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if available_only:
                cursor.execute('''
                    SELECT d.*, COUNT(f.id) as available_items
                    FROM donors d
                    LEFT JOIN food_items f ON d.id = f.donor_id AND f.available = 1
                    GROUP BY d.id
                    HAVING available_items > 0
                ''')
            else:
                cursor.execute('SELECT * FROM donors')
            return [dict(row) for row in cursor.fetchall()]
    
    # ============================================
    # RECEIVER OPERATIONS
    # ============================================
    
    def add_receiver(self, receiver_data):
        """Add a new receiver"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO receivers (id, name, type, email, phone, address, latitude, longitude, preferred_radius)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                receiver_data['id'],
                receiver_data['name'],
                receiver_data['type'],
                receiver_data.get('email'),
                receiver_data.get('phone'),
                receiver_data.get('address'),
                receiver_data['latitude'],
                receiver_data['longitude'],
                receiver_data.get('preferred_radius', 5)
            ))
            return cursor.lastrowid
    
    def get_receiver(self, receiver_id):
        """Get receiver by ID"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM receivers WHERE id = ?', (receiver_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def update_receiver_radius(self, receiver_id, new_radius):
        """Update receiver's preferred search radius"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE receivers 
                SET preferred_radius = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (new_radius, receiver_id))
            return cursor.rowcount > 0
    
    # ============================================
    # DELIVERY PARTNER OPERATIONS
    # ============================================
    
    def add_delivery_partner(self, partner_data):
        """Add a new delivery partner"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO delivery_partners (id, name, email, phone, vehicle_type, latitude, longitude, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                partner_data['id'],
                partner_data['name'],
                partner_data.get('email'),
                partner_data['phone'],
                partner_data.get('vehicle_type', 'bike'),
                partner_data.get('latitude'),
                partner_data.get('longitude'),
                partner_data.get('status', 'available')
            ))
            return cursor.lastrowid
    
    def get_available_partners(self):
        """Get all available delivery partners"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM delivery_partners WHERE status = 'available'")
            return [dict(row) for row in cursor.fetchall()]
    
    def update_partner_location(self, partner_id, latitude, longitude):
        """Update partner's current location"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE delivery_partners 
                SET latitude = ?, longitude = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (latitude, longitude, partner_id))
            return cursor.rowcount > 0
    
    def update_partner_status(self, partner_id, status):
        """Update partner's status (available/busy/offline)"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE delivery_partners 
                SET status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (status, partner_id))
            return cursor.rowcount > 0
    
    # ============================================
    # FOOD ITEMS OPERATIONS
    # ============================================
    
    def add_food_item(self, food_data):
        """Add a new food item"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO food_items (donor_id, food_type, quantity, unit, expiry_time, description)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                food_data['donor_id'],
                food_data['food_type'],
                food_data['quantity'],
                food_data.get('unit', 'servings'),
                food_data.get('expiry_time'),
                food_data.get('description')
            ))
            return cursor.lastrowid
    
    def get_available_food_items(self, donor_id=None):
        """Get all available food items"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if donor_id:
                cursor.execute('''
                    SELECT f.*, d.name as donor_name, d.latitude, d.longitude
                    FROM food_items f
                    JOIN donors d ON f.donor_id = d.id
                    WHERE f.available = 1 AND f.donor_id = ?
                ''', (donor_id,))
            else:
                cursor.execute('''
                    SELECT f.*, d.name as donor_name, d.latitude, d.longitude
                    FROM food_items f
                    JOIN donors d ON f.donor_id = d.id
                    WHERE f.available = 1
                ''')
            return [dict(row) for row in cursor.fetchall()]
    
    # ============================================
    # ORDER OPERATIONS
    # ============================================
    
    def create_order(self, order_data, charges_data):
        """Create a new order with charges"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Generate order number
            order_number = f"ORD{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            # Insert order
            cursor.execute('''
                INSERT INTO orders (
                    order_number, donor_id, receiver_id, partner_id, food_item_id,
                    pickup_lat, pickup_lon, drop_lat, drop_lon,
                    distance_km, eta_minutes, base_charge, total_charge, status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                order_number,
                order_data['donor_id'],
                order_data['receiver_id'],
                order_data.get('partner_id'),
                order_data['food_item_id'],
                order_data['pickup_lat'],
                order_data['pickup_lon'],
                order_data['drop_lat'],
                order_data['drop_lon'],
                order_data['distance_km'],
                order_data['eta_minutes'],
                charges_data['base_charge'],
                charges_data['grand_total'],
                'pending'
            ))
            
            order_id = cursor.lastrowid
            
            # Insert charges breakdown
            cursor.execute('''
                INSERT INTO charges (
                    order_id, base_charge, peak_surcharge, food_surcharge,
                    vehicle_charge, bulk_discount, receiver_discount,
                    platform_fee, tax, grand_total
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                order_id,
                charges_data['base_charge'],
                charges_data['surcharges'].get('peak_hours', 0),
                charges_data['surcharges'].get('food_type', 0),
                charges_data['surcharges'].get('vehicle', 0),
                charges_data['discounts'].get('bulk_discount', 0),
                charges_data['discounts'].get('receiver_discount', 0),
                charges_data.get('platform_fee', 0),
                charges_data.get('tax_gst', 0),
                charges_data['grand_total']
            ))
            
            # Mark food item as unavailable
            cursor.execute('''
                UPDATE food_items SET available = 0 WHERE id = ?
            ''', (order_data['food_item_id'],))
            
            return {'order_id': order_id, 'order_number': order_number}
    
    def get_order(self, order_id):
        """Get order details with charges"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT o.*, c.*,
                       d.name as donor_name, r.name as receiver_name,
                       p.name as partner_name, p.phone as partner_phone
                FROM orders o
                LEFT JOIN charges c ON o.id = c.order_id
                LEFT JOIN donors d ON o.donor_id = d.id
                LEFT JOIN receivers r ON o.receiver_id = r.id
                LEFT JOIN delivery_partners p ON o.partner_id = p.id
                WHERE o.id = ?
            ''', (order_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def update_order_status(self, order_id, status, partner_id=None):
        """Update order status"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if partner_id:
                cursor.execute('''
                    UPDATE orders 
                    SET status = ?, partner_id = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                ''', (status, partner_id, order_id))
            else:
                cursor.execute('''
                    UPDATE orders 
                    SET status = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                ''', (status, order_id))
            return cursor.rowcount > 0
    
    # ============================================
    # STATISTICS & ANALYTICS
    # ============================================
    
    def get_dashboard_stats(self):
        """Get overall platform statistics"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            stats = {}
            
            # Total orders
            cursor.execute("SELECT COUNT(*) as total FROM orders")
            stats['total_orders'] = cursor.fetchone()[0]
            
            # Completed deliveries
            cursor.execute("SELECT COUNT(*) as completed FROM orders WHERE status = 'delivered'")
            stats['completed_deliveries'] = cursor.fetchone()[0]
            
            # Active donors
            cursor.execute("SELECT COUNT(*) as active FROM donors")
            stats['total_donors'] = cursor.fetchone()[0]
            
            # Active receivers
            cursor.execute("SELECT COUNT(*) as active FROM receivers")
            stats['total_receivers'] = cursor.fetchone()[0]
            
            # Total servings redistributed
            cursor.execute('''
                SELECT SUM(f.quantity) as total 
                FROM food_items f
                JOIN orders o ON f.id = o.food_item_id
                WHERE o.status = 'delivered'
            ''')
            stats['total_servings'] = cursor.fetchone()[0] or 0
            
            # Total revenue
            cursor.execute("SELECT SUM(total_charge) as revenue FROM orders WHERE status = 'delivered'")
            stats['total_revenue'] = cursor.fetchone()[0] or 0
            
            return stats

# Example usage
if __name__ == "__main__":
    db = SmartServeDatabase()
    print("Database ready!")
    
    # Get stats
    stats = db.get_dashboard_stats()
    print(f"\n📊 Platform Statistics:")
    print(f"   Total Orders: {stats['total_orders']}")
    print(f"   Completed: {stats['completed_deliveries']}")
    print(f"   Total Donors: {stats['total_donors']}")
    print(f"   Total Receivers: {stats['total_receivers']}")
    print(f"   Servings Redistributed: {stats['total_servings']}")
    print(f"   Total Revenue: ₹{stats['total_revenue']}")