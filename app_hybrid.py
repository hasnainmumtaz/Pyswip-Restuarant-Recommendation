"""
Restaurant Recommendation System - Hybrid Version
Combines DCG (Definite Clause Grammar) and Menu-Based Interactions

DCG Attributes (free text input):
- Budget (max budget)
- Walking Distance (max walking distance in minutes)
- Dietary Type
- Rating (minimum rating)

Menu-Based Attributes:
- Meal Type
- Seating Availability
- Cuisine
- Healthy Food
"""

import pyswip
import pandas as pd
from pyswip.easy import *
import os
import tempfile
import re
from kb_dcg import KB

# Initialize the Prolog interpreter
prolog = pyswip.Prolog()
retractall = Functor("retractall")
known = Functor("known", 3)

# Read the restaurant data from the CSV file
restaurant_data = pd.read_csv('resturant_data.csv')

# Function to quote a value for Prolog
def quote_prolog_value(value):
    """Quote a value for Prolog"""
    if pd.isna(value) or value == '':
        return "''"
    
    value_str = str(value)
    
    try:
        float(value_str)
        return value_str  # Don't quote numbers
    except ValueError:
        return f"'{value_str}'"

def assert_restaurant(row):
    name = quote_prolog_value(row['Restaurant Name'])
    budget = quote_prolog_value(row['Max Budget (ARS thousands)'])
    walking_distance = quote_prolog_value(row['Max Walking Distance (min)'])
    dietary = quote_prolog_value(row['Dietary Type'])
    meal_type = quote_prolog_value(row['Meal Type'])
    seating_availability = quote_prolog_value(row['Seating Availability'])
    cuisine = quote_prolog_value(row['Cuisine'])
    healthy_food = quote_prolog_value(row['Healthy Food'].lower())
    rating = quote_prolog_value(row['Minimum Rating'])

    prolog.assertz(f"restaurant({name}, {budget}, {walking_distance}, {dietary}, {meal_type}, {seating_availability}, {cuisine}, {healthy_food}, {rating})")
    return True

for index, row in restaurant_data.iterrows():
    assert_restaurant(row)

current_answers = {}

def get_filtered_restaurants(exclude_attribute=None):
    """Filter restaurants based on currently known preferences"""
    filtered = restaurant_data.copy()
    
    def get_value(attr_name, default='no_preference'):
        attr_key = str(attr_name)
        if attr_key in current_answers:
            return current_answers[attr_key]
        try:
            results = list(prolog.query(f"known(Value, {attr_name}, Value)."))
            if results:
                value = results[0]['Value']
                current_answers[attr_key] = value
                return value
        except:
            pass
        return default
    
    try:
        if exclude_attribute != 'budget':
            budget = get_value('budget')
            if budget != 'no_preference':
                filtered = filtered[filtered['Max Budget (ARS thousands)'] == budget]
        
        if exclude_attribute != 'dietary':
            dietary = get_value('dietary')
            if dietary != 'no_preference':
                filtered = filtered[filtered['Dietary Type'] == dietary]
        
        if exclude_attribute != 'meal_type':
            meal_type = get_value('meal_type')
            if meal_type != 'no_preference':
                filtered = filtered[filtered['Meal Type'] == meal_type]
        
        if exclude_attribute != 'walking_distance':
            walking = get_value('walking_distance', '999')
            if walking != '999':
                try:
                    max_walking = int(walking)
                    filtered = filtered[filtered['Max Walking Distance (min)'] <= max_walking]
                except:
                    pass
        
        if exclude_attribute != 'seating_availability':
            seating = get_value('seating_availability')
            if seating != 'no_preference':
                filtered = filtered[filtered['Seating Availability'] == seating]
        
        if exclude_attribute != 'cuisine':
            cuisine = get_value('cuisine')
            if cuisine != 'no_preference':
                filtered = filtered[filtered['Cuisine'] == cuisine]
        
        if exclude_attribute != 'healthy_food':
            healthy = get_value('healthy_food')
            if healthy != 'no_preference':
                filtered = filtered[filtered['Healthy Food'] == healthy]
        
        if exclude_attribute != 'rating':
            rating = get_value('rating', '0')
            if rating != '0':
                try:
                    min_rating = float(rating)
                    filtered = filtered[filtered['Minimum Rating'] >= min_rating]
                except:
                    pass
    except Exception as e:
        pass
    
    return filtered


def check_and_auto_fill_remaining():
    """Check if we're down to 1 restaurant, and if so, auto-fill remaining attributes"""
    filtered = get_filtered_restaurants()
    if len(filtered) == 1:
        restaurant_name = filtered.iloc[0]['Restaurant Name']
        print(f"\n✅ We've identified your restaurant: {restaurant_name}")
        print("Skipping remaining questions...\n")
        
        remaining_attrs = {
            'walking_distance': '999',
            'dietary': 'no_preference',
            'meal_type': 'no_preference',
            'seating_availability': 'no_preference',
            'cuisine': 'no_preference',
            'healthy_food': 'no_preference',
            'rating': '0'
        }
        
        for attr, default_value in remaining_attrs.items():
            if attr not in current_answers:
                current_answers[attr] = default_value
                try:
                    prolog.assertz(f"known('{default_value}', {attr}, '{default_value}').")
                except:
                    pass
        return True
    return False


def parse_dcg_input(user_input, attribute):
    """Parse user input using DCG and extract the value for the specified attribute"""
    if not user_input or user_input.strip() == '':
        return 'no_preference'
    
    try:
        # Clean the input
        user_input_clean = user_input.lower().strip().replace("'", "")
        
        # Query the Prolog DCG parser
        query_str = f"parse_nl_query('{user_input_clean}', Facts)"
        results = list(prolog.query(query_str))
        
        if results and 'Facts' in results[0]:
            facts = results[0]['Facts']
            
            # Look for the attribute we're asking about
            for fact in facts:
                fact_str = str(fact)
                
                if attribute == 'budget' and 'budget(' in fact_str:
                    match = re.search(r"budget\('?([^']+)'?\)", fact_str)
                    if match:
                        return match.group(1)
                
                elif attribute == 'walking_distance' and 'distance(' in fact_str:
                    match = re.search(r'distance\((\d+)\)', fact_str)
                    if match:
                        return match.group(1)
                
                elif attribute == 'dietary' and 'dietary(' in fact_str:
                    match = re.search(r"dietary\('?([^']+)'?\)", fact_str)
                    if match:
                        return match.group(1)
                
                elif attribute == 'rating' and 'rating(' in fact_str:
                    match = re.search(r'rating\((\d+)\)', fact_str)
                    if match:
                        return match.group(1)
    except Exception as e:
        pass
    
    return 'no_preference'


def read_py(A, V, Y):
    if isinstance(Y, Variable):
        # Check if we already have a unique match
        filtered_before = get_filtered_restaurants(exclude_attribute=str(A))
        if len(filtered_before) == 1:
            if str(A) == "walking_distance":
                default = "999"
            elif str(A) == "rating":
                default = "0"
            else:
                default = "no_preference"
            
            Y.unify(Atom(default))
            current_answers[str(A)] = default
            check_and_auto_fill_remaining()
            return True
        
        # Get filtered restaurants, excluding current attribute
        filtered = get_filtered_restaurants(exclude_attribute=str(A))

        # ============================================
        # DCG-BASED ATTRIBUTES (FREE TEXT INPUT)
        # ============================================
        
        if str(A) == "budget":
            print("\n" + "="*70)
            print("💰 BUDGET")
            print("="*70)
            print(f"What is the maximum you would like to spend per person (in ARS thousands)?")
            print(f"(Currently {len(filtered)} restaurants match your preferences)")
            print("\n💡 Examples: '10-15', '5-10', 'affordable', 'expensive'")
            print("📝 Leave empty if no preference")
            print("="*70)
            
            user_input = input("→ Your response: ").strip()
            
            if user_input == '':
                budget = 'no_preference'
            else:
                budget = parse_dcg_input(user_input, 'budget')
                
                # Validate against available options
                available_budgets = restaurant_data['Max Budget (ARS thousands)'].unique().tolist()
                if budget != 'no_preference' and budget not in available_budgets:
                    print(f"⚠️  '{budget}' not recognized. Setting to no preference.")
                    budget = 'no_preference'
            
            Y.unify(Atom(budget))
            current_answers[str(A)] = budget
            print(f"✓ Selected: {budget}\n")
            check_and_auto_fill_remaining()
            return True

        elif str(A) == "walking_distance":
            print("\n" + "="*70)
            print("🚶 WALKING DISTANCE")
            print("="*70)
            print(f"How far (in walking minutes) would you be willing to go?")
            print(f"(Currently {len(filtered)} restaurants match your preferences)")
            print("\n💡 Examples: '5', '10', '15', '20'")
            print("📝 Leave empty if no preference")
            print("="*70)
            
            user_input = input("→ Your response: ").strip()
            
            if user_input == '':
                walking_distance = '999'
            else:
                parsed = parse_dcg_input(user_input, 'walking_distance')
                if parsed != 'no_preference':
                    walking_distance = parsed
                else:
                    # Try direct number parsing
                    try:
                        num = int(user_input)
                        walking_distance = str(num)
                    except ValueError:
                        walking_distance = '999'
            
            Y.unify(Atom(str(walking_distance)))
            current_answers[str(A)] = str(walking_distance)
            display_val = walking_distance if walking_distance != '999' else 'no preference'
            print(f"✓ Selected: {display_val} minutes\n")
            check_and_auto_fill_remaining()
            return True

        elif str(A) == "dietary":
            print("\n" + "="*70)
            print("🥗 DIETARY TYPE")
            print("="*70)
            print(f"Do you follow a dietary practice?")
            print(f"(Currently {len(filtered)} restaurants match your preferences)")
            print("\n💡 Examples: 'vegan', 'vegetarian', 'halal', 'normal'")
            print("📝 Leave empty if no preference")
            print("="*70)
            
            user_input = input("→ Your response: ").strip()
            
            if user_input == '':
                dietary = 'no_preference'
            else:
                dietary = parse_dcg_input(user_input, 'dietary')
                
                # Validate against available options
                available_dietary = restaurant_data['Dietary Type'].unique().tolist()
                if dietary != 'no_preference' and dietary not in available_dietary:
                    print(f"⚠️  '{dietary}' not recognized. Setting to no preference.")
                    dietary = 'no_preference'
            
            Y.unify(Atom(dietary))
            current_answers[str(A)] = dietary
            print(f"✓ Selected: {dietary}\n")
            check_and_auto_fill_remaining()
            return True

        elif str(A) == "rating":
            print("\n" + "="*70)
            print("⭐ MINIMUM RATING")
            print("="*70)
            print(f"What minimum rating (1-5 stars) are you looking for?")
            print(f"(Currently {len(filtered)} restaurants match your preferences)")
            print("\n💡 Examples: '4', '5', 'four stars'")
            print("📝 Leave empty if no preference")
            print("="*70)
            
            user_input = input("→ Your response: ").strip()
            
            if user_input == '':
                rating = '0'
            else:
                parsed = parse_dcg_input(user_input, 'rating')
                if parsed != 'no_preference':
                    rating = parsed
                else:
                    # Try direct number parsing
                    try:
                        num = float(user_input)
                        if 1 <= num <= 5:
                            rating = str(num)
                        else:
                            rating = '0'
                    except ValueError:
                        rating = '0'
            
            Y.unify(Atom(str(rating)))
            current_answers[str(A)] = str(rating)
            display_val = rating if rating != '0' else 'no preference'
            print(f"✓ Selected: {display_val} stars\n")
            check_and_auto_fill_remaining()
            return True

        # ============================================
        # MENU-BASED ATTRIBUTES (MULTIPLE CHOICE)
        # ============================================

        elif str(A) == "meal_type":
            options = filtered['Meal Type'].unique().tolist()
            if len(options) == 0:
                options = restaurant_data['Meal Type'].unique().tolist()
            
            print("\n" + "="*70)
            print("🍽️  MEAL TYPE")
            print("="*70)
            print(f"What type of meal are you looking for?")
            print(f"(Currently {len(filtered)} restaurants match your preferences)")
            print("\n📋 Available options:")
            for i, opt in enumerate(options, 1):
                print(f"   {i}. {opt.title()}")
            print(f"   {len(options)+1}. No Preference")
            print("="*70)
            
            try:
                choice = int(input("→ Enter option number: "))
                if 1 <= choice <= len(options):
                    meal_type = options[choice - 1]
                else:
                    meal_type = 'no_preference'
            except ValueError:
                meal_type = 'no_preference'
            
            Y.unify(Atom(meal_type))
            current_answers[str(A)] = meal_type
            print(f"✓ Selected: {meal_type}\n")
            check_and_auto_fill_remaining()
            return True

        elif str(A) == "seating_availability":
            options = filtered['Seating Availability'].unique().tolist()
            if len(options) == 0:
                options = restaurant_data['Seating Availability'].unique().tolist()
            
            print("\n" + "="*70)
            print("🪑 SEATING AVAILABILITY")
            print("="*70)
            print(f"Would you prefer to sit in or take away?")
            print(f"(Currently {len(filtered)} restaurants match your preferences)")
            print("\n📋 Available options:")
            for i, opt in enumerate(options, 1):
                print(f"   {i}. {opt.title()}")
            print(f"   {len(options)+1}. No Preference")
            print("="*70)
            
            try:
                choice = int(input("→ Enter option number: "))
                if 1 <= choice <= len(options):
                    seating = options[choice - 1]
                else:
                    seating = 'no_preference'
            except ValueError:
                seating = 'no_preference'
            
            Y.unify(Atom(seating))
            current_answers[str(A)] = seating
            print(f"✓ Selected: {seating}\n")
            check_and_auto_fill_remaining()
            return True
        
        elif str(A) == "cuisine":
            options = filtered['Cuisine'].unique().tolist()
            if len(options) == 0:
                options = restaurant_data['Cuisine'].unique().tolist()
            
            print("\n" + "="*70)
            print("🌍 CUISINE")
            print("="*70)
            print(f"What type of cuisine would you like?")
            print(f"(Currently {len(filtered)} restaurants match your preferences)")
            print("\n📋 Available options:")
            for i, opt in enumerate(options, 1):
                print(f"   {i}. {opt}")
            print(f"   {len(options)+1}. No Preference")
            print("="*70)
            
            try:
                choice = int(input("→ Enter option number: "))
                if 1 <= choice <= len(options):
                    cuisine = options[choice - 1]
                else:
                    cuisine = 'no_preference'
            except ValueError:
                cuisine = 'no_preference'
            
            Y.unify(Atom(cuisine))
            current_answers[str(A)] = cuisine
            print(f"✓ Selected: {cuisine}\n")
            check_and_auto_fill_remaining()
            return True

        elif str(A) == "healthy_food":
            options = filtered['Healthy Food'].unique().tolist()
            if len(options) == 0:
                options = restaurant_data['Healthy Food'].unique().tolist()
            
            print("\n" + "="*70)
            print("🥬 HEALTHY FOOD")
            print("="*70)
            print(f"Do you prefer healthy food options?")
            print(f"(Currently {len(filtered)} restaurants match your preferences)")
            print("\n📋 Available options:")
            for i, opt in enumerate(options, 1):
                print(f"   {i}. {opt.title()}")
            print(f"   {len(options)+1}. No Preference")
            print("="*70)
            
            try:
                choice = int(input("→ Enter option number: "))
                if 1 <= choice <= len(options):
                    healthy = options[choice - 1]
                else:
                    healthy = 'no_preference'
            except ValueError:
                healthy = 'no_preference'
            
            Y.unify(Atom(healthy))
            current_answers[str(A)] = healthy
            print(f"✓ Selected: {healthy}\n")
            check_and_auto_fill_remaining()
            return True

        else:
            print(f"❌ Invalid attribute: {A}")
            return False
    return False

read_py.arity = 3
registerForeign(read_py)

# Load the KB with DCG support
(FD, name) = tempfile.mkstemp(suffix='.pl', text=True)
with os.fdopen(FD, "w") as text_file:
    text_file.write(KB)
prolog.consult(name)
os.unlink(name)

# Start the recommendation process
print("\n" + "="*70)
print("🍽️  RESTAURANT RECOMMENDATION SYSTEM - HYBRID VERSION")
print("="*70)
print("\nWelcome! I'll help you find the perfect restaurant.")
print("\n📝 DCG Questions: Type your answer naturally (or leave empty)")
print("📋 Menu Questions: Select a number from the options")
print("="*70)

call(retractall(known))
restaurants = list(prolog.query("find_restaurant(X)."))
known_restaurants = []

print("\n" + "="*70)
if restaurants:
    print("✨ RECOMMENDATIONS:")
    print("="*70)
    for result in restaurants:
        if result['X'] not in known_restaurants:
            known_restaurants.append(result['X'])
            print(f"   🍴 {result['X']}")
else:
    print("❌ No restaurants found matching your criteria.")
print("="*70 + "\n")
