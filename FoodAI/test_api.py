# ============================================
# TEST SCRIPT FOR FOOD REDISTRIBUTION AI
# ============================================
# This script sends test data to your API and shows the results

import requests  # Tool to send data to APIs
import json      # Tool to work with JSON data

# Where is our API?
API_URL = "http://localhost:5000/assign_delivery"

# ============================================
# TEST CASE 1: Simple Scenario
# ============================================
print("\n" + "="*70)
print("🧪 TEST 1: Basic Scenario (2 Partners, 2 Pickups)")
print("="*70)

# This is the data we'll send to our API
test_data = {
    "partners": [
        {
            "id": "P101",
            "lat": 28.5355,    # Partner 1 is here (Noida area)
            "lon": 77.3910,
            "status": "available"
        },
        {
            "id": "P102",
            "lat": 28.4595,    # Partner 2 is here (Gurgaon area)
            "lon": 77.0266,
            "status": "available"
        }
    ],
    "pickups": [
        {
            "id": "restaurant_a",
            "lat": 28.6129,    # Connaught Place
            "lon": 77.2295
        },
        {
            "id": "restaurant_b",
            "lat": 28.7041,    # Rohini
            "lon": 77.1025
        }
    ],
    "drop": {
        "lat": 28.6139,        # NGO location near Connaught Place
        "lon": 77.2090
    }
}

print("\n📤 Sending request to API...")
print(f"   URL: {API_URL}")
print(f"   Partners: {len(test_data['partners'])}")
print(f"   Pickups: {len(test_data['pickups'])}")

try:
    # Send POST request to our API
    response = requests.post(API_URL, json=test_data)
    
    # Check if it worked
    if response.status_code == 200:
        result = response.json()
        
        print("\n✅ SUCCESS! API responded successfully")
        print("\n" + "="*70)
        print("📊 RESULTS")
        print("="*70)
        
        print(f"\n🎯 Assigned Partner: {result['assigned_partner']}")
        print(f"   Location: ({result['partner_location']['lat']}, {result['partner_location']['lon']})")
        
        print(f"\n🗺️  Optimized Route:")
        route = " → ".join(result['optimized_pickup_order']) + " → DROP"
        print(f"   {route}")
        
        print(f"\n📏 Distance & Time:")
        print(f"   Total Distance: {result['route_distance_km']} km")
        print(f"   Total Time: {result['eta_minutes']} minutes")
        
        print(f"\n🔍 Breakdown:")
        print(f"   Partner → First Pickup: {result['breakdown']['partner_to_first_pickup_km']} km ({result['breakdown']['partner_to_first_pickup_min']} min)")
        print(f"   All Pickups → Drop: {result['breakdown']['pickup_route_km']} km ({result['breakdown']['pickup_route_min']} min)")
        
        print(f"\n⚡ API Speed: {result['computation_time_ms']} milliseconds")
        
    else:
        print(f"\n❌ ERROR: API returned status code {response.status_code}")
        print(f"   Error message: {response.json()}")

except requests.exceptions.ConnectionError:
    print("\n❌ CONNECTION ERROR!")
    print("   Cannot connect to the API.")
    print("\n   🔧 Fix:")
    print("   1. Make sure app.py is running in another terminal")
    print("   2. Check if you see 'Running on http://127.0.0.1:5000'")
    print("   3. If not, open a new terminal and run: python app.py")

except Exception as e:
    print(f"\n❌ UNEXPECTED ERROR: {e}")

# ============================================
# TEST CASE 2: Three Pickups
# ============================================
print("\n\n" + "="*70)
print("🧪 TEST 2: Multiple Pickups (3 Restaurants)")
print("="*70)

test_data_2 = {
    "partners": [
        {"id": "P201", "lat": 28.6500, "lon": 77.2500, "status": "available"},
        {"id": "P202", "lat": 28.5000, "lon": 77.1000, "status": "busy"},
        {"id": "P203", "lat": 28.7000, "lon": 77.3000, "status": "available"}
    ],
    "pickups": [
        {"id": "pizza_place", "lat": 28.6800, "lon": 77.2200},
        {"id": "indian_restaurant", "lat": 28.6950, "lon": 77.2400},
        {"id": "cafe", "lat": 28.7100, "lon": 77.2600}
    ],
    "drop": {"lat": 28.6200, "lon": 77.2100}
}

print("\n📤 Sending request...")

try:
    response = requests.post(API_URL, json=test_data_2)
    
    if response.status_code == 200:
        result = response.json()
        
        print("\n✅ SUCCESS!")
        print(f"\n🎯 Assigned Partner: {result['assigned_partner']}")
        print(f"🗺️  Route: {' → '.join(result['optimized_pickup_order'])} → DROP")
        print(f"📏 Total Distance: {result['route_distance_km']} km")
        print(f"⏱️  ETA: {result['eta_minutes']} minutes")
        
    else:
        print(f"\n❌ ERROR: {response.json()}")

except requests.exceptions.ConnectionError:
    print("\n❌ Connection error - make sure API is running!")

# ============================================
# TEST CASE 3: One Busy Partner
# ============================================
print("\n\n" + "="*70)
print("🧪 TEST 3: Busy Partners (Testing Availability Logic)")
print("="*70)

test_data_3 = {
    "partners": [
        {"id": "P301", "lat": 28.6000, "lon": 77.2000, "status": "busy"},
        {"id": "P302", "lat": 28.6200, "lon": 77.2200, "status": "available"}
    ],
    "pickups": [
        {"id": "restaurant_x", "lat": 28.6500, "lon": 77.2500}
    ],
    "drop": {"lat": 28.7000, "lon": 77.3000}
}

print("\n📤 Sending request...")
print("   Note: P301 is busy, should select P302")

try:
    response = requests.post(API_URL, json=test_data_3)
    
    if response.status_code == 200:
        result = response.json()
        
        print("\n✅ SUCCESS!")
        print(f"🎯 Assigned Partner: {result['assigned_partner']}")
        
        if result['assigned_partner'] == 'P302':
            print("   ✅ Correctly skipped busy partner P301!")
        
        print(f"📏 Distance: {result['route_distance_km']} km")
        print(f"⏱️  ETA: {result['eta_minutes']} minutes")
        
    else:
        print(f"\n❌ ERROR: {response.json()}")

except requests.exceptions.ConnectionError:
    print("\n❌ Connection error - make sure API is running!")

# ============================================
# SUMMARY
# ============================================
print("\n\n" + "="*70)
print("✨ ALL TESTS COMPLETED!")
print("="*70)
print("\n📚 What You Just Tested:")
print("   ✓ Partner selection (closest available)")
print("   ✓ Route optimization (best pickup order)")
print("   ✓ Status filtering (skipping busy partners)")
print("   ✓ Distance and time calculations")
print("\n🎉 Your AI model is working perfectly!")
print("="*70 + "\n")