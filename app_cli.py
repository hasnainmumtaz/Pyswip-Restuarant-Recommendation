import pyswip
import pandas as pd
from pyswip.easy import *
import os
import tempfile
from kb import KB

# Initialize the Prolog interpreter
prolog = pyswip.Prolog()
retractall = Functor("retractall")
known = Functor("known",3)

# Read the restaurant data from the CSV file
restaurant_data = pd.read_csv('restuarant_data.csv')

# Function to quote a value for Prolog
def quote_prolog_value(value):
    """Quote a value for Prolog"""
    # Handle NaN/empty values by returning an empty string
    if pd.isna(value) or value == '':
        return "''"
    
    value_str = str(value)
    
    # Try to convert to number first
    try:
        float(value_str)
        return value_str  # Don't quote numbers
    except ValueError:
        # Not a number, so ALWAYS quote it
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
    
    # Helper function to get value from cache or Prolog
    def get_value(attr_name, default='no_preference'):
        attr_key = str(attr_name)
        # Check cache first
        if attr_key in current_answers:
            return current_answers[attr_key]
        # Query Prolog
        try:
            results = list(prolog.query(f"known(Value, {attr_name}, Value)."))
            if results:
                value = results[0]['Value']
                current_answers[attr_key] = value  # Cache it
                return value
        except:
            pass
        return default
    
    try:
        # Check budget (skip if this is the attribute being asked now)
        if exclude_attribute != 'budget':
            budget = get_value('budget')
            if budget != 'no_preference':
                filtered = filtered[filtered['Max Budget (ARS thousands)'] == budget]
        
        # Check dietary
        if exclude_attribute != 'dietary':
            dietary = get_value('dietary')
            if dietary != 'no_preference':
                filtered = filtered[filtered['Dietary Type'] == dietary]
        
        # Check meal_type
        if exclude_attribute != 'meal_type':
            meal_type = get_value('meal_type')
            if meal_type != 'no_preference':
                filtered = filtered[filtered['Meal Type'] == meal_type]
        
        # Check walking_distance
        if exclude_attribute != 'walking_distance':
            walking = get_value('walking_distance', '999')
            if walking != '999':
                try:
                    max_walking = int(walking)
                    filtered = filtered[filtered['Max Walking Distance (min)'] <= max_walking]
                except:
                    pass
        
        # Check seating_availability
        if exclude_attribute != 'seating_availability':
            seating = get_value('seating_availability')
            if seating != 'no_preference':
                filtered = filtered[filtered['Seating Availability'] == seating]
        
        # Check cuisine
        if exclude_attribute != 'cuisine':
            cuisine = get_value('cuisine')
            if cuisine != 'no_preference':
                filtered = filtered[filtered['Cuisine'] == cuisine]
        
        # Check healthy_food
        if exclude_attribute != 'healthy_food':
            healthy = get_value('healthy_food')
            if healthy != 'no_preference':
                filtered = filtered[filtered['Healthy Food'] == healthy]
        
        # Check rating
        if exclude_attribute != 'rating':
            rating = get_value('rating', '0')
            if rating != '0':
                try:
                    min_rating = float(rating)
                    filtered = filtered[filtered['Minimum Rating'] >= min_rating]
                except:
                    pass
    except Exception as e:
        print(f"Error filtering: {e}")
        pass  # If query fails, return all restaurants
    
    return filtered


def check_and_auto_fill_remaining():
    """Check if we're down to 1 restaurant, and if so, auto-fill remaining attributes"""
    filtered = get_filtered_restaurants()
    if len(filtered) == 1:
        restaurant_name = filtered.iloc[0]['Restaurant Name']
        
        # Auto-set remaining attributes to "no_preference" or appropriate defaults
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
                # Also assert to Prolog so ask() predicate finds it
                try:
                    prolog.assertz(f"known('{default_value}', {attr}, '{default_value}').")
                except:
                    pass
        return True
    return False


def read_py(A,V,Y):
    if isinstance(Y, Variable):
        # Check if we're already down to 1 restaurant - if so, skip this question
        filtered_before = get_filtered_restaurants(exclude_attribute=str(A))
        if len(filtered_before) == 1:
            # We already have a unique match, auto-set this to "no_preference"
            restaurant_name = filtered_before.iloc[0]['Restaurant Name']
            
            # Set appropriate default based on attribute
            if str(A) == "walking_distance":
                default = "999"
            elif str(A) == "rating":
                default = "0"
            else:
                default = "no_preference"
            
            Y.unify(Atom(default))
            current_answers[str(A)] = default
            # Auto-fill all remaining
            check_and_auto_fill_remaining()
            return True
        
        # Get filtered restaurants, excluding current attribute
        filtered = get_filtered_restaurants(exclude_attribute=str(A))

        if str(A) == "budget":
            options = filtered['Max Budget (ARS thousands)'].unique().tolist()
            if len(options) == 0:
                options = restaurant_data['Max Budget (ARS thousands)'].unique().tolist()
            print("="*10)
            print(f"Available Budgets (from {len(filtered)} possible restaurants):")
            for i in range(len(options)):
                print(f"{i + 1}. {options[i]}")
            print(f"{len(options)+1}. No Preference")
            try:
                option = int(input(f"What is your budget? "))
            except ValueError:
                print("Invalid input. Using no preference.")
                budget = 'no_preference'
                Y.unify(Atom(budget))
                current_answers[str(A)] = 'no_preference'
                return True
            try:
                budget = options[option - 1]
                Y.unify(Atom(budget))
                print(f"You have selected {budget} as your budget")
                current_answers[str(A)] = budget
                check_and_auto_fill_remaining()
                return True
            except IndexError:
                budget = 'no_preference'
                Y.unify(Atom(budget))
                print("You have selected no preference as your budget")
                current_answers[str(A)] = 'no_preference'
                return True

        elif str(A) == "walking_distance":
            # Get max walking distances from filtered restaurants
            if len(filtered) > 0:
                max_distances = filtered['Max Walking Distance (min)'].unique().tolist()
                options = sorted([d for d in [0, 5, 10, 15, 20, 25, 30] if any(fd <= d for fd in max_distances)])
            else:
                options = [0, 5, 10, 15, 20, 25, 30]
            print("="*10)
            print(f"Available Walking Distances (from {len(filtered)} possible restaurants):")
            for i in range(len(options)):
                print(f"{i + 1}. {options[i]}")
            print(f"{len(options)+1}. No Preference")
            try:
                option = int(input(f"What is your walking distance? "))
            except ValueError:
                print("Invalid input. Using no preference.")
                Y.unify(Atom("999"))
                current_answers[str(A)] = '999'
                return True
            try:
                walking_distance = options[option - 1]
                Y.unify(Atom(str(walking_distance)))
                print(f"You have selected {walking_distance} as your walking distance")
                current_answers[str(A)] = str(walking_distance)
                check_and_auto_fill_remaining()
                return True
            except IndexError:
                walking_distance = 999
                Y.unify(Atom(str(walking_distance)))
                print("You have selected no preference as your walking distance")
                current_answers[str(A)] = '999'
                return True

        elif str(A) == "dietary":
            options = filtered['Dietary Type'].unique().tolist()
            if len(options) == 0:
                options = restaurant_data['Dietary Type'].unique().tolist()
            print("="*10)
            print(f"Available Dietaries (from {len(filtered)} possible restaurants):")
            for i in range(len(options)):
                print(f"{i + 1}. {options[i]}")
            print(f"{len(options)+1}. No Preference")
            try:
                option = int(input(f"What is your dietary preference? "))
            except ValueError:
                print("Invalid input. Using no preference.")
                dietary = 'no_preference'
                Y.unify(Atom(dietary))
                current_answers[str(A)] = 'no_preference'
                return True
            try:
                dietary = options[option - 1]
                Y.unify(Atom(dietary))
                print(f"You have selected {dietary} as your dietary preference")
                current_answers[str(A)] = dietary
                check_and_auto_fill_remaining()
                return True
            except IndexError:
                dietary = 'no_preference'
                Y.unify(Atom(dietary))
                print("You have selected no preference as your dietary preference")
                current_answers[str(A)] = 'no_preference'
                return True

        elif str(A) == "meal_type":
            options = filtered['Meal Type'].unique().tolist()
            if len(options) == 0:
                options = restaurant_data['Meal Type'].unique().tolist()
            print("="*10)
            print(f"Available Meal Types (from {len(filtered)} possible restaurants):")
            for i in range(len(options)):
                print(f"{i + 1}. {options[i]}")
            print(f"{len(options)+1}. No Preference")
            try:
                option = int(input(f"What is your meal type preference? "))
            except ValueError:
                print("Invalid input. Using no preference.")
                meal_type = 'no_preference'
                Y.unify(Atom(meal_type))
                current_answers[str(A)] = 'no_preference'
                return True
            try:
                meal_type = options[option - 1]
                Y.unify(Atom(meal_type))
                print(f"You have selected {meal_type} as your meal type preference")
                current_answers[str(A)] = meal_type
                check_and_auto_fill_remaining()
                return True
            except IndexError:
                meal_type = 'no_preference'
                Y.unify(Atom(meal_type))
                print("You have selected no preference as your meal type preference")
                current_answers[str(A)] = 'no_preference'
                return True

        elif str(A) == "seating_availability":
            options = filtered['Seating Availability'].unique().tolist()
            if len(options) == 0:
                options = restaurant_data['Seating Availability'].unique().tolist()
            print("="*10)
            print(f"Available Seating Availabilities (from {len(filtered)} possible restaurants):")
            for i in range(len(options)):
                print(f"{i + 1}. {options[i]}")
            print(f"{len(options)+1}. No Preference")
            try:
                option = int(input(f"What is your seating availability preference? "))
            except ValueError:
                print("Invalid input. Using no preference.")
                seating_availability = 'no_preference'
                Y.unify(Atom(seating_availability))
                current_answers[str(A)] = 'no_preference'
                return True
            try:
                seating_availability = options[option - 1]
                Y.unify(Atom(seating_availability))
                print(f"You have selected {seating_availability} as your seating availability preference")
                current_answers[str(A)] = seating_availability
                check_and_auto_fill_remaining()
                return True
            except IndexError:
                seating_availability = 'no_preference'
                Y.unify(Atom(seating_availability))
                print("You have selected no preference as your seating availability preference")
                current_answers[str(A)] = 'no_preference'
                return True
        
        elif str(A) == "cuisine":
            options = filtered['Cuisine'].unique().tolist()
            if len(options) == 0:
                options = restaurant_data['Cuisine'].unique().tolist()
            print("="*10)
            print(f"Available Cuisines (from {len(filtered)} possible restaurants):")
            for i in range(len(options)):
                print(f"{i + 1}. {options[i]}")
            print(f"{len(options)+1}. No Preference")
            try:
                option = int(input(f"What is your cuisine preference? "))
            except ValueError:
                print("Invalid input. Using no preference.")
                cuisine = 'no_preference'
                Y.unify(Atom(cuisine))
                current_answers[str(A)] = 'no_preference'
                return True
            try:
                cuisine = options[option - 1]
                Y.unify(Atom(cuisine))
                print(f"You have selected {cuisine} as your cuisine preference")
                current_answers[str(A)] = cuisine
                check_and_auto_fill_remaining()
                return True
            except IndexError:
                cuisine = 'no_preference'
                Y.unify(Atom(cuisine))
                print("You have selected no preference as your cuisine preference")
                current_answers[str(A)] = 'no_preference'
                return True

        elif str(A) == "healthy_food":
            options = filtered['Healthy Food'].unique().tolist()
            if len(options) == 0:
                options = restaurant_data['Healthy Food'].unique().tolist()
            print("="*10)
            print(f"Available Healthy Foods (from {len(filtered)} possible restaurants):")
            for i in range(len(options)):
                print(f"{i + 1}. {options[i]}")
            print(f"{len(options)+1}. No Preference")
            try:
                option = int(input(f"What is your healthy food preference? "))
            except ValueError:
                print("Invalid input. Using no preference.")
                healthy_food = 'no_preference'
                Y.unify(Atom(healthy_food))
                current_answers[str(A)] = 'no_preference'
                return True
            try:
                healthy_food = options[option - 1]
                Y.unify(Atom(healthy_food))
                print(f"You have selected {healthy_food} as your healthy food preference")
                current_answers[str(A)] = healthy_food
                check_and_auto_fill_remaining()
                return True
            except IndexError:
                healthy_food = 'no_preference'
                Y.unify(Atom(healthy_food))
                print("You have selected no preference as your healthy food preference")
                current_answers[str(A)] = 'no_preference'
                return True

        elif str(A) == "rating":
            # Get minimum ratings from filtered restaurants
            if len(filtered) > 0:
                min_ratings = filtered['Minimum Rating'].unique().tolist()
                options = sorted([r for r in [4, 4.2, 4.4, 4.6, 4.8] if any(mr >= r for mr in min_ratings)])
            else:
                options = [4, 4.2, 4.4, 4.6, 4.8]
            print("="*10)
            print(f"Available Ratings (from {len(filtered)} possible restaurants):")
            for i in range(len(options)):
                print(f"{i + 1}. {options[i]}")
            print(f"{len(options)+1}. No Preference")
            try:
                option = int(input(f"What is your rating preference? "))
            except ValueError:
                print("Invalid input. Using no preference.")
                Y.unify(Atom("0"))
                current_answers[str(A)] = '0'
                return True
            try:
                rating = options[option - 1]
                Y.unify(Atom(str(rating)))
                print(f"You have selected {rating} as your rating preference")
                current_answers[str(A)] = str(rating)
                check_and_auto_fill_remaining()
                return True
            except IndexError:
                rating = 0
                Y.unify(Atom(str(rating)))
                print("You have selected no preference as your rating preference")
                current_answers[str(A)] = '0'
                return True
        else:
            print(f"Invalid input: {A}")
            return False
    return False

read_py.arity = 3
registerForeign(read_py)

(FD, name) = tempfile.mkstemp(suffix='.pl', text=True)
with os.fdopen(FD, "w") as text_file:
    text_file.write(KB)
prolog.consult(name) # open the KB for consulting
os.unlink(name) # Remove the temporary file

call(retractall(known))
restaurants = list(prolog.query("find_restaurant(X)."))
known_restaurants = []
if restaurants:
    print("You can go to:")
    for result in restaurants:
        if result['X'] not in known_restaurants:
            known_restaurants.append(result['X'])
            print(f"- {result['X']}")
else:
    print("No restaurants found.")