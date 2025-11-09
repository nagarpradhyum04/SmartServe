# ============================================
# SMARTSERVE - COMPLETE AI PLATFORM
# All Features: AI Model + Database + Charges + Test Page
# ============================================

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from geopy.distance import geodesic
from itertools import permutations
from datetime import datetime
import os

# Import custom modules
try:
    from database import SmartServeDatabase
    from delivery_charges import DeliveryChargesCalculator
    DATABASE_ENABLED = True
except ImportError:
    DATABASE_ENABLED = False
    print("⚠️  Warning: database.py or delivery_charges.py not found. Some features disabled.")

app = Flask(__name__, 
            static_folder='static',
            template_folder='templates')
CORS(app)

# Initialize database and charges calculator
if DATABASE_ENABLED:
    db = SmartServeDatabase()
    charges_calc = DeliveryChargesCalculator()

# Configuration
DEFAULT_SEARCH_RADIUS = 5
RADIUS_STEPS = [5, 10, 20, 50, 100]

# ============================================
# AI MODEL - CORE ALGORITHMS
# ============================================

def calculate_distance(point1, point2):
    """
    AI Component 1: Distance Calculation using Haversine Formula
    Input: Two GPS coordinates (lat, lon)
    Output: Distance in kilometers
    """
    return geodesic(point1, point2).kilometers

def calculate_time(distance_km, speed_kmh=30):
    """
    AI Component 2: Time Estimation
    Input: Distance in km, average speed in km/h
    Output: Estimated time in minutes
    """
    return (distance_km / speed_kmh) * 60

def find_best_partner(partners, first_pickup):
    """
    AI Component 3: Partner Selection Algorithm (Greedy)
    
    Algorithm: Nearest available partner selection
    Time Complexity: O(n) where n = number of partners
    
    Steps:
    1. Iterate through all partners
    2. Filter only available partners
    3. Calculate distance to first pickup
    4. Select partner with minimum distance
    
    Returns: (best_partner, distance, time)
    """
    best = None
    min_time = float('inf')
    min_dist = 0
    
    for partner in partners:
        # Check availability
        status = partner.get('status', '').lower()
        if status != 'available':
            continue
        
        # Calculate distance
        p_loc = (partner.get('lat', partner.get('latitude', 0)), 
                 partner.get('lon', partner.get('longitude', 0)))
        dist = calculate_distance(p_loc, first_pickup)
        time = calculate_time(dist)
        
        # Update best partner
        if time < min_time:
            min_time = time
            min_dist = dist
            best = partner
    
    return best, min_dist, min_time

def optimize_route(pickups, drop):
    """
    AI Component 4: Route Optimization Algorithm (TSP Solver)
    
    Algorithm: Brute-force permutation for Traveling Salesman Problem
    Time Complexity: O(n!) - Efficient for 2-5 pickups
    
    Steps:
    1. Generate all possible pickup orders
    2. Calculate total distance for each permutation
    3. Select permutation with minimum total distance
    
    Returns: (optimal_order, distance, time)
    """
    # Handle single pickup case
    if len(pickups) == 1:
        p_coords = (pickups[0].get('lat', pickups[0].get('latitude', 0)), 
                   pickups[0].get('lon', pickups[0].get('longitude', 0)))
        d_coords = (drop.get('lat', drop.get('latitude', 0)), 
                   drop.get('lon', drop.get('longitude', 0)))
        dist = calculate_distance(p_coords, d_coords)
        time = calculate_time(dist)
        return [pickups[0]['id']], dist, time
    
    # Build coordinate mapping
    coords = {}
    for p in pickups:
        coords[p['id']] = (p.get('lat', p.get('latitude', 0)), 
                          p.get('lon', p.get('longitude', 0)))
    
    drop_coords = (drop.get('lat', drop.get('latitude', 0)), 
                  drop.get('lon', drop.get('longitude', 0)))
    
    # Initialize tracking variables
    best_order = None
    min_dist = float('inf')
    
    # Try all permutations
    pickup_ids = [p['id'] for p in pickups]
    for order in permutations(pickup_ids):
        total = 0
        curr = coords[order[0]]
        
        # Calculate distance through this order
        for i in range(len(order) - 1):
            next_loc = coords[order[i + 1]]
            total += calculate_distance(curr, next_loc)
            curr = next_loc
        
        # Add final leg to drop
        total += calculate_distance(curr, drop_coords)
        
        # Update best if this is better
        if total < min_dist:
            min_dist = total
            best_order = list(order)
    
    time = calculate_time(min_dist)
    return best_order, min_dist, time

# ============================================
# AI MODEL API ENDPOINT
# ============================================

@app.route('/api/assign_delivery', methods=['POST'])
def assign_delivery():
    """
    PRIMARY AI MODEL ENDPOINT
    
    Purpose: Intelligent delivery partner assignment and route optimization
    
    AI Algorithms Used:
    - Partner Selection: Greedy nearest-neighbor (O(n))
    - Route Optimization: Brute-force TSP solver (O(n!))
    - Distance: Haversine geodesic formula
    - Time: Average speed estimation model
    
    Input JSON:
    {
        "partners": [{"id", "lat"/"latitude", "lon"/"longitude", "status", "name"}],
        "pickups": [{"id", "lat"/"latitude", "lon"/"longitude"}],
        "drop": {"lat"/"latitude", "lon"/"longitude"}
    }
    
    Output JSON:
    {
        "success": true,
        "assigned_partner": "partner_id",
        "optimized_pickup_order": ["pickup1", "pickup2"],
        "route_distance_km": 42.87,
        "eta_minutes": 85.7,
        "ai_model_used": {...}
    }
    """
    try:
        data = request.json
        
        # Validate input
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        if 'partners' not in data:
            return jsonify({"error": "Missing 'partners' field"}), 400
        
        if 'pickups' not in data:
            return jsonify({"error": "Missing 'pickups' field"}), 400
        
        if 'drop' not in data:
            return jsonify({"error": "Missing 'drop' field"}), 400
        
        partners = data['partners']
        pickups = data['pickups']
        drop = data['drop']
        
        # Filter available partners
        available = [p for p in partners if p.get('status', '').lower() == 'available']
        
        if not available:
            return jsonify({
                "error": "No available partners",
                "total_partners": len(partners),
                "available_partners": 0
            }), 400
        
        if not pickups:
            return jsonify({"error": "No pickup locations provided"}), 400
        
        # STEP 1: AI Partner Selection
        first_pickup = (pickups[0].get('lat', pickups[0].get('latitude', 0)), 
                       pickups[0].get('lon', pickups[0].get('longitude', 0)))
        
        best_partner, p_dist, p_time = find_best_partner(available, first_pickup)
        
        if not best_partner:
            return jsonify({"error": "No suitable partner found"}), 400
        
        # STEP 2: AI Route Optimization
        route_order, route_dist, route_time = optimize_route(pickups, drop)
        
        # STEP 3: Calculate totals
        total_dist = p_dist + route_dist
        total_time = p_time + route_time
        
        # STEP 4: Prepare response
        response = {
            "success": True,
            "ai_model_used": {
                "partner_selection": "Greedy nearest-neighbor algorithm",
                "route_optimization": "Brute-force permutation (TSP solver)",
                "distance_calculation": "Haversine geodesic formula",
                "time_estimation": "Average city speed model (30 km/h)"
            },
            "assigned_partner": best_partner.get('id', 'unknown'),
            "partner_name": best_partner.get('name', best_partner.get('id', 'Unknown')),
            "partner_location": {
                "lat": best_partner.get('lat', best_partner.get('latitude', 0)),
                "lon": best_partner.get('lon', best_partner.get('longitude', 0))
            },
            "optimized_pickup_order": route_order,
            "route_distance_km": round(total_dist, 2),
            "eta_minutes": round(total_time, 1),
            "breakdown": {
                "partner_to_first_pickup_km": round(p_dist, 2),
                "partner_to_first_pickup_min": round(p_time, 1),
                "pickup_route_km": round(route_dist, 2),
                "pickup_route_min": round(route_time, 1)
            },
            "optimization_stats": {
                "partners_evaluated": len(partners),
                "available_partners": len(available),
                "pickups_optimized": len(pickups),
                "routes_checked": len(list(permutations(range(len(pickups))))) if len(pickups) > 1 else 1
            }
        }
        
        return jsonify(response), 200
    
    except Exception as e:
        return jsonify({
            "error": str(e),
            "type": "exception",
            "message": "An error occurred during AI processing"
        }), 500

# ============================================
# DATABASE ENDPOINTS (if enabled)
# ============================================

if DATABASE_ENABLED:
    
    @app.route('/api/donors/register', methods=['POST'])
    def register_donor():
        """Register new donor"""
        try:
            data = request.json
            donor_id = db.add_donor({
                'id': data['id'],
                'name': data['name'],
                'type': data.get('type', 'restaurant'),
                'email': data.get('email'),
                'phone': data.get('phone'),
                'address': data.get('address'),
                'latitude': data['latitude'],
                'longitude': data['longitude']
            })
            return jsonify({'success': True, 'donor_id': donor_id, 'message': 'Donor registered'}), 201
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/food/add', methods=['POST'])
    def add_food():
        """Add food item"""
        try:
            data = request.json
            food_id = db.add_food_item({
                'donor_id': data['donor_id'],
                'food_type': data['food_type'],
                'quantity': data['quantity'],
                'unit': data.get('unit', 'servings'),
                'expiry_time': data.get('expiry_time'),
                'description': data.get('description')
            })
            return jsonify({'success': True, 'food_id': food_id, 'message': 'Food added'}), 201
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/receivers/register', methods=['POST'])
    def register_receiver():
        """Register receiver"""
        try:
            data = request.json
            receiver_id = db.add_receiver({
                'id': data['id'],
                'name': data['name'],
                'type': data['type'],
                'email': data.get('email'),
                'phone': data.get('phone'),
                'address': data.get('address'),
                'latitude': data['latitude'],
                'longitude': data['longitude'],
                'preferred_radius': data.get('preferred_radius', 5)
            })
            return jsonify({'success': True, 'receiver_id': receiver_id, 'message': 'Receiver registered'}), 201
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/partners/register', methods=['POST'])
    def register_partner():
        """Register delivery partner"""
        try:
            data = request.json
            partner_id = db.add_delivery_partner({
                'id': data['id'],
                'name': data['name'],
                'email': data.get('email'),
                'phone': data['phone'],
                'vehicle_type': data.get('vehicle_type', 'bike'),
                'latitude': data.get('latitude'),
                'longitude': data.get('longitude'),
                'status': 'available'
            })
            return jsonify({'success': True, 'partner_id': partner_id, 'message': 'Partner registered'}), 201
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/match_with_charges', methods=['POST'])
    def match_with_charges():
        """Match with AI and calculate charges"""
        try:
            data = request.json
            receiver_id = data['receiver_id']
            
            receiver = db.get_receiver(receiver_id)
            if not receiver:
                return jsonify({'error': 'Receiver not found'}), 404
            
            receiver_location = (receiver['latitude'], receiver['longitude'])
            search_radius = receiver['preferred_radius'] or DEFAULT_SEARCH_RADIUS
            
            food_items = db.get_available_food_items()
            matches = []
            
            for food in food_items:
                donor_location = (food['latitude'], food['longitude'])
                distance = calculate_distance(receiver_location, donor_location)
                
                if distance <= search_radius:
                    delivery_hour = data.get('delivery_hour', datetime.now().hour)
                    
                    charges = charges_calc.calculate_total_charges(
                        distance_km=distance,
                        time_minutes=calculate_time(distance),
                        food_type=food['food_type'].lower(),
                        quantity=food['quantity'],
                        vehicle_type='bike',
                        receiver_type=receiver['type'],
                        delivery_hour=delivery_hour
                    )
                    
                    matches.append({
                        'donor_id': food['donor_id'],
                        'donor_name': food['donor_name'],
                        'food_id': food['id'],
                        'food_type': food['food_type'],
                        'quantity': food['quantity'],
                        'distance_km': round(distance, 2),
                        'eta_minutes': round(calculate_time(distance), 1),
                        'charges': charges
                    })
            
            matches.sort(key=lambda x: x['distance_km'])
            
            if matches:
                return jsonify({
                    'success': True,
                    'matches_found': len(matches),
                    'matches': matches,
                    'message': f'Found {len(matches)} matches within {search_radius} km'
                }), 200
            else:
                return jsonify({
                    'success': False,
                    'matches_found': 0,
                    'message': f'No matches within {search_radius} km'
                }), 200
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/stats', methods=['GET'])
    def get_stats():
        """Get statistics"""
        try:
            stats = db.get_dashboard_stats()
            return jsonify({'success': True, 'statistics': stats}), 200
        except Exception as e:
            return jsonify({'error': str(e)}), 500

# ============================================
# WEB PAGES
# ============================================

@app.route('/')
def home():
    """Homepage"""
    if os.path.exists(os.path.join(app.template_folder or 'templates', 'index.html')):
        return render_template('index.html')
    
    return """
        <html>
        <head>
            <title>SmartServe AI Platform</title>
            <style>
                body {
                    font-family: Arial, sans-serif;
                    text-align: center;
                    padding: 50px;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    margin: 0;
                }
                h1 { font-size: 3em; margin-bottom: 20px; }
                p { font-size: 1.3em; margin-bottom: 40px; }
                .btn {
                    display: inline-block;
                    margin: 10px;
                    padding: 20px 40px;
                    background: white;
                    color: #667eea;
                    text-decoration: none;
                    border-radius: 10px;
                    font-weight: bold;
                    font-size: 1.1em;
                    transition: transform 0.2s;
                }
                .btn:hover { transform: translateY(-5px); box-shadow: 0 10px 20px rgba(0,0,0,0.3); }
            </style>
        </head>
        <body>
            <h1>🤖 SmartServe AI Platform</h1>
            <p>Intelligent Food Redistribution System</p>
            <div>
                <a href="/test" class="btn">🧪 TEST ALL FEATURES</a>
                <a href="/delivery" class="btn">🗺️ AI Delivery Optimizer</a>
            </div>
        </body>
        </html>
    """

@app.route('/test')
def test_page():
    """Test page for all features"""
    if os.path.exists(os.path.join(app.template_folder or 'templates', 'test.html')):
        return render_template('test.html')
    return "<h1>Test page not found. Create templates/test.html</h1>"

@app.route('/delivery')
def delivery_page():
    """Delivery optimization page"""
    if os.path.exists(os.path.join(app.template_folder or 'templates', 'delivery.html')):
        return render_template('delivery.html')
    return "<h1>Delivery page not found. Create templates/delivery.html</h1>"

@app.route('/api/health', methods=['GET'])
def health():
    """Health check with system info"""
    return jsonify({
        "status": "healthy",
        "service": "SmartServe AI Platform",
        "version": "3.0",
        "database_enabled": DATABASE_ENABLED,
        "ai_models_active": [
            "Partner Selection (Greedy Algorithm)",
            "Route Optimization (TSP Solver)",
            "Distance Calculation (Haversine)",
            "Time Estimation Model"
        ],
        "features": {
            "ai_delivery_optimization": True,
            "location_matching": DATABASE_ENABLED,
            "dynamic_charges": DATABASE_ENABLED,
            "database": DATABASE_ENABLED,
            "order_management": DATABASE_ENABLED
        }
    }), 200

@app.errorhandler(404)
def not_found(e):
    """Handle 404 errors"""
    return jsonify({
        "error": "Not Found",
        "message": "The requested URL was not found",
        "available_routes": [
            "/",
            "/test",
            "/delivery",
            "/api/health (GET)",
            "/api/assign_delivery (POST)",
        ] + ([
            "/api/donors/register (POST)",
            "/api/receivers/register (POST)",
            "/api/partners/register (POST)",
            "/api/match_with_charges (POST)",
            "/api/stats (GET)"
        ] if DATABASE_ENABLED else [])
    }), 404

# ============================================
# RUN APPLICATION
# ============================================

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🤖 SMARTSERVE AI PLATFORM")
    print("="*60)
    print(f"\n📊 Status:")
    print(f"   Database: {'✅ Enabled' if DATABASE_ENABLED else '❌ Disabled'}")
    print(f"   AI Model: ✅ Active")
    print(f"\n🌐 Access:")
    print(f"   Homepage: http://localhost:5000/")
    print(f"   Test Page: http://localhost:5000/test")
    print(f"   Delivery: http://localhost:5000/delivery")
    print(f"\n🧠 AI Models:")
    print(f"   • Partner Selection Algorithm")
    print(f"   • Route Optimization (TSP)")
    print(f"   • Distance Calculation (Haversine)")
    print(f"   • Time Estimation")
    if DATABASE_ENABLED:
        print(f"   • Dynamic Pricing Calculator")
    print(f"\n🔗 API Endpoints:")
    print(f"   POST /api/assign_delivery - AI optimization")
    if DATABASE_ENABLED:
        print(f"   POST /api/match_with_charges - Matching + charges")
        print(f"   POST /api/donors/register - Register donor")
        print(f"   POST /api/receivers/register - Register receiver")
        print(f"   POST /api/partners/register - Register partner")
        print(f"   GET  /api/stats - Statistics")
    print(f"   GET  /api/health - Health check")
    print(f"\n⏹️  Press CTRL+C to stop")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)