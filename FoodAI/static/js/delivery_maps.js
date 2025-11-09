// ============================================
// SMARTSERVE AI DELIVERY WITH GOOGLE MAPS
// ============================================

let map;
let markers = {
    partners: [],
    pickups: [],
    drop: null
};
let currentMode = 'partner';
let routeLine = null;
let directionsService;
let directionsRenderer;

// Counter for generating IDs
let partnerCounter = 1;
let pickupCounter = 1;

// ============================================
// INITIALIZE MAP
// ============================================
function initMap() {
    // Default center (India - Delhi)
    const defaultCenter = { lat: 28.6139, lng: 77.2090 };
    
    // Create map
    map = new google.maps.Map(document.getElementById('map'), {
        center: defaultCenter,
        zoom: 11,
        mapTypeControl: true,
        streetViewControl: false,
        fullscreenControl: true
    });
    
    // Initialize directions service
    directionsService = new google.maps.DirectionsService();
    directionsRenderer = new google.maps.DirectionsRenderer({
        map: map,
        suppressMarkers: true, // We'll use custom markers
        polylineOptions: {
            strokeColor: '#667eea',
            strokeWeight: 4
        }
    });
    
    // Add click listener to map
    map.addListener('click', function(event) {
        addLocation(event.latLng);
    });
    
    console.log('Map initialized successfully');
}

// ============================================
// MODE MANAGEMENT
// ============================================
function setMode(mode) {
    currentMode = mode;
    
    // Update button states
    document.querySelectorAll('.mode-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    document.getElementById(`mode-${mode}`).classList.add('active');
    
    // Update instruction text
    const instructions = {
        'partner': 'Click on the map to add a delivery partner location',
        'pickup': 'Click on the map to add a pickup location (restaurant/donor)',
        'drop': 'Click on the map to set the final drop-off location'
    };
    document.getElementById('instruction-text').textContent = instructions[mode];
}

// ============================================
// ADD LOCATION FROM MAP CLICK
// ============================================
function addLocation(latLng) {
    const lat = latLng.lat();
    const lng = latLng.lng();
    
    if (currentMode === 'partner') {
        addPartner(lat, lng);
    } else if (currentMode === 'pickup') {
        addPickup(lat, lng);
    } else if (currentMode === 'drop') {
        setDropLocation(lat, lng);
    }
}

// ============================================
// ADD PARTNER
// ============================================
function addPartner(lat, lng) {
    const id = `P${partnerCounter++}`;
    
    // Create marker
    const marker = new google.maps.Marker({
        position: { lat, lng },
        map: map,
        title: id,
        icon: {
            path: google.maps.SymbolPath.CIRCLE,
            scale: 10,
            fillColor: '#4CAF50',
            fillOpacity: 1,
            strokeColor: 'white',
            strokeWeight: 2
        },
        label: {
            text: id,
            color: 'white',
            fontSize: '12px',
            fontWeight: 'bold'
        }
    });
    
    // Store marker
    markers.partners.push({
        id: id,
        marker: marker,
        lat: lat,
        lng: lng,
        status: 'available'
    });
    
    // Update list
    updatePartnersList();
}

// ============================================
// ADD PICKUP
// ============================================
function addPickup(lat, lng) {
    const id = `pickup_${pickupCounter++}`;
    
    // Create marker
    const marker = new google.maps.Marker({
        position: { lat, lng },
        map: map,
        title: id,
        icon: {
            path: google.maps.SymbolPath.CIRCLE,
            scale: 10,
            fillColor: '#FF9800',
            fillOpacity: 1,
            strokeColor: 'white',
            strokeWeight: 2
        },
        label: {
            text: `${pickupCounter - 1}`,
            color: 'white',
            fontSize: '12px',
            fontWeight: 'bold'
        }
    });
    
    // Store marker
    markers.pickups.push({
        id: id,
        marker: marker,
        lat: lat,
        lng: lng
    });
    
    // Update list
    updatePickupsList();
}

// ============================================
// SET DROP LOCATION
// ============================================
function setDropLocation(lat, lng) {
    // Remove existing drop marker
    if (markers.drop) {
        markers.drop.marker.setMap(null);
    }
    
    // Create new marker
    const marker = new google.maps.Marker({
        position: { lat, lng },
        map: map,
        title: 'Drop Location',
        icon: {
            path: google.maps.SymbolPath.CIRCLE,
            scale: 12,
            fillColor: '#F44336',
            fillOpacity: 1,
            strokeColor: 'white',
            strokeWeight: 2
        },
        label: {
            text: '🎯',
            color: 'white',
            fontSize: '16px'
        }
    });
    
    // Store marker
    markers.drop = {
        marker: marker,
        lat: lat,
        lng: lng
    };
    
    // Update display
    updateDropInfo();
}

// ============================================
// UPDATE LISTS
// ============================================
function updatePartnersList() {
    const container = document.getElementById('partners-list');
    
    if (markers.partners.length === 0) {
        container.innerHTML = '<p class="empty-message">Click on map to add partners</p>';
        return;
    }
    
    container.innerHTML = markers.partners.map((p, index) => `
        <div class="location-item">
            <span class="location-name">${p.id}</span>
            <span class="location-coords">${p.lat.toFixed(4)}, ${p.lng.toFixed(4)}</span>
            <span class="location-status ${p.status}">${p.status}</span>
            <button class="btn-remove-location" onclick="removePartner(${index})">✕</button>
        </div>
    `).join('');
}

function updatePickupsList() {
    const container = document.getElementById('pickups-list');
    
    if (markers.pickups.length === 0) {
        container.innerHTML = '<p class="empty-message">Click on map to add pickups</p>';
        return;
    }
    
    container.innerHTML = markers.pickups.map((p, index) => `
        <div class="location-item">
            <span class="location-name">${p.id}</span>
            <span class="location-coords">${p.lat.toFixed(4)}, ${p.lng.toFixed(4)}</span>
            <button class="btn-remove-location" onclick="removePickup(${index})">✕</button>
        </div>
    `).join('');
}

function updateDropInfo() {
    const container = document.getElementById('drop-info');
    
    if (!markers.drop) {
        container.innerHTML = '<p class="empty-message">Click on map to set drop location</p>';
        return;
    }
    
    container.innerHTML = `
        <div class="location-item">
            <span class="location-name">Drop Location</span>
            <span class="location-coords">${markers.drop.lat.toFixed(4)}, ${markers.drop.lng.toFixed(4)}</span>
            <button class="btn-remove-location" onclick="removeDrop()">✕</button>
        </div>
    `;
}

// ============================================
// REMOVE LOCATIONS
// ============================================
function removePartner(index) {
    markers.partners[index].marker.setMap(null);
    markers.partners.splice(index, 1);
    updatePartnersList();
}

function removePickup(index) {
    markers.pickups[index].marker.setMap(null);
    markers.pickups.splice(index, 1);
    updatePickupsList();
}

function removeDrop() {
    if (markers.drop) {
        markers.drop.marker.setMap(null);
        markers.drop = null;
        updateDropInfo();
    }
}

// ============================================
// CLEAR ALL
// ============================================
function clearAll() {
    // Remove all partner markers
    markers.partners.forEach(p => p.marker.setMap(null));
    markers.partners = [];
    
    // Remove all pickup markers
    markers.pickups.forEach(p => p.marker.setMap(null));
    markers.pickups = [];
    
    // Remove drop marker
    if (markers.drop) {
        markers.drop.marker.setMap(null);
        markers.drop = null;
    }
    
    // Clear route
    if (directionsRenderer) {
        directionsRenderer.setMap(null);
        directionsRenderer = new google.maps.DirectionsRenderer({
            map: map,
            suppressMarkers: true,
            polylineOptions: {
                strokeColor: '#667eea',
                strokeWeight: 4
            }
        });
    }
    
    // Hide results
    document.getElementById('results-section').style.display = 'none';
    
    // Update displays
    updatePartnersList();
    updatePickupsList();
    updateDropInfo();
    
    // Reset counters
    partnerCounter = 1;
    pickupCounter = 1;
}

// ============================================
// LOAD DEMO DATA
// ============================================
function loadDemoLocations() {
    clearAll();
    
    // Add demo partners
    addPartner(28.5355, 77.3910); // Noida
    addPartner(28.4595, 77.0266); // Gurgaon
    
    // Add demo pickups
    addPickup(28.6129, 77.2295); // Connaught Place
    addPickup(28.7041, 77.1025); // Rohini
    
    // Set drop location
    setDropLocation(28.6139, 77.2090); // Near CP
    
    alert('Demo locations loaded! Click "Optimize Delivery" to see AI in action.');
}

// ============================================
// OPTIMIZE DELIVERY
// ============================================
async function optimizeDelivery() {
    // Validate input
    if (markers.partners.length === 0) {
        alert('Please add at least one delivery partner');
        return;
    }
    
    if (markers.pickups.length === 0) {
        alert('Please add at least one pickup location');
        return;
    }
    
    if (!markers.drop) {
        alert('Please set a drop location');
        return;
    }
    
    // Show loading
    document.getElementById('loading-overlay').style.display = 'flex';
    
    try {
        // Prepare data for API
        const requestData = {
            partners: markers.partners.map(p => ({
                id: p.id,
                lat: p.lat,
                lon: p.lng,
                status: p.status
            })),
            pickups: markers.pickups.map(p => ({
                id: p.id,
                lat: p.lat,
                lon: p.lng
            })),
            drop: {
                lat: markers.drop.lat,
                lon: markers.drop.lng
            }
        };
        
        // Call API
        const response = await fetch('/api/assign_delivery', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(requestData)
        });
        
        if (!response.ok) {
            throw new Error('API request failed');
        }
        
        const result = await response.json();
        
        // Display results
        displayResults(result);
        
        // Draw route on map
        drawRoute(result);
        
    } catch (error) {
        alert('Error: ' + error.message);
        console.error(error);
    } finally {
        document.getElementById('loading-overlay').style.display = 'none';
    }
}

// ============================================
// DISPLAY RESULTS
// ============================================
function displayResults(data) {
    document.getElementById('results-section').style.display = 'block';
    document.getElementById('result-partner').textContent = data.assigned_partner;
    document.getElementById('result-route').textContent = 
        data.optimized_pickup_order.join(' → ') + ' → DROP';
    document.getElementById('result-distance').textContent = data.route_distance_km;
    document.getElementById('result-time').textContent = data.eta_minutes;
    
    // Scroll to results
    document.getElementById('results-section').scrollIntoView({ 
        behavior: 'smooth', 
        block: 'nearest' 
    });
}

// ============================================
// DRAW ROUTE ON MAP
// ============================================
function drawRoute(result) {
    // Find selected partner
    const selectedPartner = markers.partners.find(p => p.id === result.assigned_partner);
    if (!selectedPartner) return;
    
    // Build waypoints in optimized order
    const waypoints = result.optimized_pickup_order.map(pickupId => {
        const pickup = markers.pickups.find(p => p.id === pickupId);
        return {
            location: new google.maps.LatLng(pickup.lat, pickup.lng),
            stopover: true
        };
    });
    
    // Request directions
    const request = {
        origin: new google.maps.LatLng(selectedPartner.lat, selectedPartner.lng),
        destination: new google.maps.LatLng(markers.drop.lat, markers.drop.lng),
        waypoints: waypoints,
        travelMode: 'DRIVING'
    };
    
    directionsService.route(request, function(response, status) {
        if (status === 'OK') {
            directionsRenderer.setDirections(response);
        } else {
            console.error('Directions request failed:', status);
        }
    });
}

// ============================================
// INITIALIZE ON LOAD
// ============================================
window.initMap = initMap;