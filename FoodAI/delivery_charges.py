# ============================================
# DELIVERY CHARGES CALCULATION SYSTEM
# ============================================

class DeliveryChargesCalculator:
    """
    Calculate delivery charges based on multiple factors
    """
    
    # Base configuration
    BASE_CHARGE = 20  # ₹20 base charge
    PER_KM_CHARGE = 8  # ₹8 per km
    TIME_CHARGE_PER_MIN = 0.5  # ₹0.50 per minute
    
    # Surge pricing during peak hours
    PEAK_HOURS_MULTIPLIER = 1.5  # 50% extra during peak
    PEAK_HOURS = [(11, 14), (18, 21)]  # 11am-2pm, 6pm-9pm
    
    # Food type surcharges
    FOOD_TYPE_CHARGES = {
        'perishable': 15,  # Extra ₹15 for perishable items
        'frozen': 20,      # Extra ₹20 for frozen items
        'hot': 10,         # Extra ₹10 for hot food
        'standard': 0      # No extra charge
    }
    
    # Quantity-based discounts
    BULK_DISCOUNTS = {
        50: 0.10,   # 10% off for 50+ servings
        100: 0.15,  # 15% off for 100+ servings
        200: 0.20   # 20% off for 200+ servings
    }
    
    # Partner vehicle type charges
    VEHICLE_CHARGES = {
        'bike': 0,       # No extra
        'scooter': 0,    # No extra
        'car': 30,       # ₹30 extra
        'van': 50        # ₹50 extra for large orders
    }
    
    # NGO discount (for receivers)
    NGO_DISCOUNT = 0.30  # 30% discount for NGOs
    INDIVIDUAL_DISCOUNT = 0.10  # 10% discount for individuals
    
    @staticmethod
    def calculate_base_charge(distance_km, time_minutes):
        """
        Calculate base charge based on distance and time
        """
        distance_charge = distance_km * DeliveryChargesCalculator.PER_KM_CHARGE
        time_charge = time_minutes * DeliveryChargesCalculator.TIME_CHARGE_PER_MIN
        
        base = DeliveryChargesCalculator.BASE_CHARGE + distance_charge + time_charge
        return base
    
    @staticmethod
    def apply_peak_hours(base_charge, delivery_hour):
        """
        Apply surge pricing during peak hours
        """
        for start, end in DeliveryChargesCalculator.PEAK_HOURS:
            if start <= delivery_hour < end:
                return base_charge * DeliveryChargesCalculator.PEAK_HOURS_MULTIPLIER
        return base_charge
    
    @staticmethod
    def apply_food_type_charge(base_charge, food_type):
        """
        Add surcharge based on food type
        """
        food_type = food_type.lower()
        extra = DeliveryChargesCalculator.FOOD_TYPE_CHARGES.get(food_type, 0)
        return base_charge + extra
    
    @staticmethod
    def apply_bulk_discount(base_charge, quantity):
        """
        Apply discount for bulk orders
        """
        discount_percent = 0
        for threshold, discount in sorted(DeliveryChargesCalculator.BULK_DISCOUNTS.items(), reverse=True):
            if quantity >= threshold:
                discount_percent = discount
                break
        
        discount_amount = base_charge * discount_percent
        return base_charge - discount_amount, discount_amount
    
    @staticmethod
    def apply_vehicle_charge(base_charge, vehicle_type):
        """
        Add charge based on vehicle type
        """
        extra = DeliveryChargesCalculator.VEHICLE_CHARGES.get(vehicle_type.lower(), 0)
        return base_charge + extra
    
    @staticmethod
    def apply_receiver_discount(base_charge, receiver_type):
        """
        Apply discount based on receiver type (NGO/Individual)
        """
        if receiver_type.lower() == 'ngo':
            discount_percent = DeliveryChargesCalculator.NGO_DISCOUNT
        elif receiver_type.lower() == 'individual':
            discount_percent = DeliveryChargesCalculator.INDIVIDUAL_DISCOUNT
        else:
            discount_percent = 0
        
        discount_amount = base_charge * discount_percent
        return base_charge - discount_amount, discount_amount
    
    @staticmethod
    def calculate_total_charges(distance_km, time_minutes, food_type='standard',
                               quantity=1, vehicle_type='bike', receiver_type='individual',
                               delivery_hour=12):
        """
        Calculate total delivery charges with all factors
        
        Args:
            distance_km: Distance in kilometers
            time_minutes: Estimated time in minutes
            food_type: Type of food (perishable/frozen/hot/standard)
            quantity: Number of servings
            vehicle_type: Type of vehicle (bike/scooter/car/van)
            receiver_type: Type of receiver (ngo/individual/other)
            delivery_hour: Hour of delivery (0-23) for peak pricing
        
        Returns:
            dict with breakdown of all charges
        """
        
        # Step 1: Base charge
        base = DeliveryChargesCalculator.calculate_base_charge(distance_km, time_minutes)
        
        # Step 2: Peak hours surge
        after_peak = DeliveryChargesCalculator.apply_peak_hours(base, delivery_hour)
        peak_surge = after_peak - base
        
        # Step 3: Food type surcharge
        after_food = DeliveryChargesCalculator.apply_food_type_charge(after_peak, food_type)
        food_surcharge = after_food - after_peak
        
        # Step 4: Vehicle charge
        after_vehicle = DeliveryChargesCalculator.apply_vehicle_charge(after_food, vehicle_type)
        vehicle_charge = after_vehicle - after_food
        
        # Step 5: Bulk discount
        after_bulk, bulk_discount = DeliveryChargesCalculator.apply_bulk_discount(after_vehicle, quantity)
        
        # Step 6: Receiver discount
        final_charge, receiver_discount = DeliveryChargesCalculator.apply_receiver_discount(after_bulk, receiver_type)
        
        # Total discounts and surcharges
        total_surcharges = peak_surge + food_surcharge + vehicle_charge
        total_discounts = bulk_discount + receiver_discount
        
        # Platform fee (optional - 5% of base)
        platform_fee = base * 0.05
        
        # Tax (GST 5%)
        subtotal = final_charge + platform_fee
        tax = subtotal * 0.05
        
        # Grand total
        grand_total = subtotal + tax
        
        return {
            'base_charge': round(base, 2),
            'distance_km': round(distance_km, 2),
            'time_minutes': round(time_minutes, 1),
            'surcharges': {
                'peak_hours': round(peak_surge, 2),
                'food_type': round(food_surcharge, 2),
                'vehicle': round(vehicle_charge, 2),
                'total': round(total_surcharges, 2)
            },
            'discounts': {
                'bulk_discount': round(bulk_discount, 2),
                'receiver_discount': round(receiver_discount, 2),
                'total': round(total_discounts, 2)
            },
            'platform_fee': round(platform_fee, 2),
            'subtotal': round(subtotal, 2),
            'tax_gst': round(tax, 2),
            'grand_total': round(grand_total, 2),
            'savings': round(total_discounts, 2),
            'breakdown': {
                'base_charge': f"₹{round(base, 2)}",
                'surcharges': f"+₹{round(total_surcharges, 2)}",
                'discounts': f"-₹{round(total_discounts, 2)}",
                'platform_fee': f"+₹{round(platform_fee, 2)}",
                'tax': f"+₹{round(tax, 2)}",
                'total': f"₹{round(grand_total, 2)}"
            }
        }

# ============================================
# USAGE EXAMPLES
# ============================================

if __name__ == "__main__":
    calc = DeliveryChargesCalculator()
    
    # Example 1: Short distance, individual receiver
    print("Example 1: Short Distance Delivery")
    charges1 = calc.calculate_total_charges(
        distance_km=5,
        time_minutes=20,
        food_type='standard',
        quantity=10,
        vehicle_type='bike',
        receiver_type='individual',
        delivery_hour=15  # 3 PM (not peak)
    )
    print(f"Total: {charges1['breakdown']['total']}")
    print(f"Savings: ₹{charges1['savings']}\n")
    
    # Example 2: Long distance, NGO, bulk order
    print("Example 2: Bulk Order for NGO")
    charges2 = calc.calculate_total_charges(
        distance_km=15,
        time_minutes=45,
        food_type='hot',
        quantity=150,  # Bulk order
        vehicle_type='van',
        receiver_type='ngo',  # NGO discount
        delivery_hour=19  # 7 PM (peak hour)
    )
    print(f"Total: {charges2['breakdown']['total']}")
    print(f"Savings: ₹{charges2['savings']}\n")
    
    # Example 3: Peak hour, perishable food
    print("Example 3: Peak Hour Perishable Delivery")
    charges3 = calc.calculate_total_charges(
        distance_km=8,
        time_minutes=30,
        food_type='perishable',
        quantity=25,
        vehicle_type='bike',
        receiver_type='individual',
        delivery_hour=20  # 8 PM (peak hour)
    )
    print(f"Total: {charges3['breakdown']['total']}")
    print(f"Peak surge applied: ₹{charges3['surcharges']['peak_hours']}")