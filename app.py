"""
Restaurant Recommendation System with Flask Web Interface

This application uses Prolog-based logic reasoning to recommend restaurants
based on user preferences. It features a web interface built with Flask,
allowing users to interactively answer questions to find suitable restaurants.

Key Features:
- Prolog-based declarative logic for restaurant matching
- Interactive question-and-answer interface
- Dynamic filtering based on user preferences
- Integration with Google Maps links
- Open Graph image extraction for restaurant previews
- Search history and saved searches functionality
"""

# Import required libraries
import pyswip  # Interface to SWI-Prolog
import pandas as pd  # Data manipulation and CSV handling
from pyswip.easy import *  # Prolog integration utilities
import os
import tempfile
from kb import KB  # Prolog knowledge base definitions
from flask import Flask, request, jsonify, render_template, session  # Web framework
import uuid  # Unique identifier generation
import requests  # HTTP requests for fetching images
from bs4 import BeautifulSoup  # HTML parsing for Open Graph tags
from urllib.parse import urlparse, urljoin  # URL manipulation
import re

# Initialize Flask application
app = Flask(__name__)  
app.secret_key = 'abcdefghijklmnopqrstuvwxyz'  # Change this in production for security

# Initialize the Prolog interpreter
prolog = pyswip.Prolog()
retractall = Functor("retractall")  # Functor for clearing Prolog facts
known = Functor("known", 3)  # Functor for known/3 predicate

# Read restaurant data from CSV file
restaurant_data = pd.read_csv('restuarant_data.csv')

# Global state management
user_sessions = {}  # Maps session_id to user answers: {session_id: {attribute: value}}
restaurant_image_cache = {}  # Cache for fetched restaurant images: {url: image_url}
search_history = []  # List of previous searches with timestamps
saved_searches = {}  # Maps session_id to saved searches: {session_id: [saved_search_objects]}

# ============================================================================
# PROLOG INTEGRATION FUNCTIONS
# ============================================================================

def quote_prolog_value(value):
    """
    Properly quote a value for Prolog assertion.
    
    Numbers are left unquoted, while strings are wrapped in single quotes.
    This ensures Prolog can correctly parse the asserted facts.
    
    Args:
        value: The value to quote (can be string, number, or NaN)
    
    Returns:
        str: Properly formatted value for Prolog assertion
    """
    # Handle NaN/empty values by returning an empty string
    if pd.isna(value) or value == '':
        return "''"
    
    value_str = str(value)
    
    # Try to convert to number first
    try:
        float(value_str)
        return value_str  # Don't quote numbers
    except ValueError:
        # Not a number, so quote it as a Prolog atom
        return f"'{value_str}'"

def assert_restaurant(row):
    """
    Assert a restaurant's data into the Prolog knowledge base.
    
    Converts a pandas DataFrame row into a Prolog fact with the format:
    restaurant(Name, Budget, WalkingDistance, Dietary, MealType, 
               SeatingAvailability, Cuisine, HealthyFood, Rating)
    
    Args:
        row: pandas Series containing restaurant data
    
    Returns:
        bool: True if assertion was successful
    """
    # Extract and quote all values from the CSV row
    name = quote_prolog_value(row['Restaurant Name'])
    budget = quote_prolog_value(row['Max Budget (ARS thousands)'])
    walking_distance = quote_prolog_value(row['Max Walking Distance (min)'])
    dietary = quote_prolog_value(row['Dietary Type'])
    meal_type = quote_prolog_value(row['Meal Type'])
    seating_availability = quote_prolog_value(row['Seating Availability'])
    cuisine = quote_prolog_value(row['Cuisine'])
    healthy_food = quote_prolog_value(row['Healthy Food'].lower())
    rating = quote_prolog_value(row['Minimum Rating'])

    # Assert the restaurant fact into Prolog
    prolog.assertz(f"restaurant({name}, {budget}, {walking_distance}, {dietary}, {meal_type}, {seating_availability}, {cuisine}, {healthy_food}, {rating})")
    return True

# Load all restaurants from CSV into Prolog knowledge base
for index, row in restaurant_data.iterrows():
    assert_restaurant(row)

# ============================================================================
# FILTERING AND QUESTION LOGIC
# ============================================================================

def get_filtered_restaurants(session_id, exclude_attribute=None):
    """
    Filter restaurants based on currently known preferences for a session.
    
    This function performs Python-based filtering to:
    1. Show accurate restaurant counts during the question flow
    2. Generate relevant options for the next question
    3. Determine when to stop asking questions (only 1 match left)
    
    Args:
        session_id: Unique identifier for the user session
        exclude_attribute: Attribute to exclude from filtering (the one being asked about)
    
    Returns:
        pd.DataFrame: Filtered DataFrame containing matching restaurants
    """
    filtered = restaurant_data.copy()
    answers = user_sessions.get(session_id, {})
    
    try:
        # Check budget (skip if this is the attribute being asked now)
        if exclude_attribute != 'budget':
            budget = answers.get('budget', 'no_preference')
            if budget != 'no_preference':
                filtered = filtered[filtered['Max Budget (ARS thousands)'] == budget]
        
        # Check dietary
        if exclude_attribute != 'dietary':
            dietary = answers.get('dietary', 'no_preference')
            if dietary != 'no_preference':
                filtered = filtered[filtered['Dietary Type'] == dietary]
        
        # Check meal_type
        if exclude_attribute != 'meal_type':
            meal_type = answers.get('meal_type', 'no_preference')
            if meal_type != 'no_preference':
                filtered = filtered[filtered['Meal Type'] == meal_type]
        
        # Check walking_distance
        if exclude_attribute != 'walking_distance':
            walking = answers.get('walking_distance', '999')
            if walking != '999':
                try:
                    max_walking = int(walking)
                    filtered = filtered[filtered['Max Walking Distance (min)'] <= max_walking]
                except:
                    pass
        
        # Check seating_availability
        if exclude_attribute != 'seating_availability':
            seating = answers.get('seating_availability', 'no_preference')
            if seating != 'no_preference':
                filtered = filtered[filtered['Seating Availability'] == seating]
        
        # Check cuisine
        if exclude_attribute != 'cuisine':
            cuisine = answers.get('cuisine', 'no_preference')
            if cuisine != 'no_preference':
                filtered = filtered[filtered['Cuisine'] == cuisine]
        
        # Check healthy_food
        if exclude_attribute != 'healthy_food':
            healthy = answers.get('healthy_food', 'no_preference')
            if healthy != 'no_preference':
                filtered = filtered[filtered['Healthy Food'] == healthy]
        
        # Check rating
        if exclude_attribute != 'rating':
            rating = answers.get('rating', '0')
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

def check_and_auto_fill_remaining(session_id):
    """
    Check if filtering has narrowed down to exactly 1 restaurant.
    
    If only one restaurant matches, automatically fills remaining unanswered
    attributes with "no_preference" to skip unnecessary questions.
    
    Args:
        session_id: Unique identifier for the user session
    
    Returns:
        bool: True if auto-fill occurred, False otherwise
    """
    filtered = get_filtered_restaurants(session_id)
    if len(filtered) == 1:
        answers = user_sessions.get(session_id, {})
        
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
            if attr not in answers:
                answers[attr] = default_value
                # Also assert to Prolog so ask() predicate finds it
                try:
                    prolog.assertz(f"known('{default_value}', '{attr}', '{default_value}')")
                except:
                    pass
        
        user_sessions[session_id] = answers
        return True
    return False

def get_next_question(session_id):
    """
    Determine the next question to ask based on current answers.
    
    Questions are asked in a predefined order. The function checks if each
    attribute has been answered and returns the next unanswered one.
    
    Args:
        session_id: Unique identifier for the user session
    
    Returns:
        str: The next attribute to ask about, or None if all questions answered
    """
    answers = user_sessions.get(session_id, {})
    attributes = ['budget', 'walking_distance', 'dietary', 'meal_type', 
                  'seating_availability', 'cuisine', 'healthy_food', 'rating']
    
    for attr in attributes:
        if attr not in answers:
            # Check if we're down to 1 restaurant - if so, skip remaining
            filtered = get_filtered_restaurants(session_id, exclude_attribute=attr)
            if len(filtered) == 1:
                # Auto-fill remaining
                check_and_auto_fill_remaining(session_id)
                return None  # All done
            return attr
    return None

def get_options_for_attribute(attr, filtered):
    """
    Get available options for an attribute based on filtered restaurants.
    
    Dynamically generates options by examining what values exist in the
    currently filtered set of restaurants. This ensures users only see
    options that will yield results.
    
    Args:
        attr: The attribute to get options for
        filtered: DataFrame of currently filtered restaurants
    
    Returns:
        list: Available options for the attribute
    """
    if attr == 'budget':
            options = filtered['Max Budget (ARS thousands)'].unique().tolist()
            if len(options) == 0:
                options = restaurant_data['Max Budget (ARS thousands)'].unique().tolist()
    elif attr == 'walking_distance':
            if len(filtered) > 0:
                max_distances = filtered['Max Walking Distance (min)'].unique().tolist()
                options = sorted([d for d in [0, 5, 10, 15, 20, 25, 30] if any(fd <= d for fd in max_distances)])
            else:
                options = [0, 5, 10, 15, 20, 25, 30]
    elif attr == 'dietary':
            options = filtered['Dietary Type'].unique().tolist()
            if len(options) == 0:
                options = restaurant_data['Dietary Type'].unique().tolist()
    elif attr == 'meal_type':
            options = filtered['Meal Type'].unique().tolist()
            if len(options) == 0:
                options = restaurant_data['Meal Type'].unique().tolist()
    elif attr == 'seating_availability':
            options = filtered['Seating Availability'].unique().tolist()
            if len(options) == 0:
                options = restaurant_data['Seating Availability'].unique().tolist()
    elif attr == 'cuisine':
            options = filtered['Cuisine'].unique().tolist()
            if len(options) == 0:
                options = restaurant_data['Cuisine'].unique().tolist()
    elif attr == 'healthy_food':
            options = filtered['Healthy Food'].unique().tolist()
            if len(options) == 0:
                options = restaurant_data['Healthy Food'].unique().tolist()
    elif attr == 'rating':
            if len(filtered) > 0:
                min_ratings = filtered['Minimum Rating'].unique().tolist()
                options = sorted([r for r in [4, 4.2, 4.4, 4.6, 4.8] if any(mr >= r for mr in min_ratings)])
            else:
                options = [4, 4.2, 4.4, 4.6, 4.8]
    else:
        options = []
    
    return options

# Modified read_py for Flask - stores question info instead of asking directly
def read_py(A, V, Y):
    """
    Bridge function between Prolog's ask/2 predicate and Python.
    
    This function is called by Prolog when it needs to ask the user a question.
    In the Flask web interface, questions are handled via API endpoints,
    so this function always returns False to indicate the question should
    be deferred to the web interface.
    
    Args:
        A: Attribute being asked about
        V: Value being queried
        Y: Expected response
    
    Returns:
        bool: Always False (questions handled by Flask)
    """
    if isinstance(Y, Variable):
        # This will be handled by Flask API endpoints
        # Return False to indicate we need to ask via the web interface
        return False
    return False

# Register the read_py function with Prolog
read_py.arity = 3
registerForeign(read_py)

# Load Prolog knowledge base from kb.py
(FD, name) = tempfile.mkstemp(suffix='.pl', text=True)
with os.fdopen(FD, "w") as text_file:
    text_file.write(KB)
prolog.consult(name)  # Load the KB into Prolog
os.unlink(name)  # Clean up temp file

# Clear any existing known facts
call(retractall(known))

# ============================================================================
# FLASK ROUTES - WEB INTERFACE
# ============================================================================

@app.route('/')
def index():
    """
    Main page route - serves the web interface.
    
    Initializes a new session if one doesn't exist and renders
    the main HTML template.
    
    Returns:
        Rendered HTML template
    """
    # Initialize session if it doesn't exist
    if 'session_id' not in session:
        session['session_id'] = str(uuid.uuid4())
        user_sessions[session['session_id']] = {}
    
    return render_template('index.html')

@app.route('/api/fetch-image/<path:url>')
def fetch_image(url):
    """
    API endpoint to fetch Open Graph image from a URL.
    
    Args:
        url: The URL to fetch the image from (URL-encoded)
    
    Returns:
        JSON: {'image': image_url} or {'image': None}
    """
    # Decode URL
    from urllib.parse import unquote
    url = unquote(url)
    
    og_image = get_og_image_from_url(url)
    return jsonify({'image': og_image})

@app.route('/api/save-search', methods=['POST'])
def save_search():
    """
    Save a search with a custom name for later retrieval.
    
    Request JSON:
        {
            "name": "Search name"
        }
    
    Returns:
        JSON: {'success': True, 'saved_search': saved_search_object}
    """
    session_id = session.get('session_id')
    if not session_id:
        return jsonify({'error': 'No session found'}), 400
    
    data = request.json
    search_name = data.get('name', '').strip()
    
    if not search_name:
        return jsonify({'error': 'Search name is required'}), 400
    
    # Get last search from session
    last_search = user_sessions.get(session_id, {}).get('last_search')
    if not last_search:
        return jsonify({'error': 'No search to save'}), 400
    
    # Initialize saved searches for this session if needed
    if session_id not in saved_searches:
        saved_searches[session_id] = []
    
    # Create saved search entry
    from datetime import datetime
    saved_search = {
        'id': str(uuid.uuid4()),
        'name': search_name,
        'timestamp': datetime.now().isoformat(),
        'answers': last_search['answers'].copy(),
        'restaurants': last_search['restaurants'].copy(),
        'count': last_search['count']
    }
    
    saved_searches[session_id].append(saved_search)
    
    return jsonify({
        'success': True,
        'saved_search': saved_search
    })

@app.route('/api/saved-searches', methods=['GET'])
def get_saved_searches():
    """Get all saved searches for the current session"""
    session_id = session.get('session_id')
    if not session_id:
        return jsonify({'saved_searches': []})
    
    searches = saved_searches.get(session_id, [])
    # Return only essential info (not full restaurant data)
    simplified_searches = [
        {
            'id': s['id'],
            'name': s['name'],
            'timestamp': s['timestamp'],
            'count': s['count']
        }
        for s in searches
    ]
    
    return jsonify({'saved_searches': simplified_searches})

@app.route('/api/saved-search/<search_id>', methods=['GET'])
def get_saved_search(search_id):
    """Get a specific saved search by ID"""
    session_id = session.get('session_id')
    if not session_id:
        return jsonify({'error': 'No session found'}), 400
    
    searches = saved_searches.get(session_id, [])
    saved_search = next((s for s in searches if s['id'] == search_id), None)
    
    if not saved_search:
        return jsonify({'error': 'Search not found'}), 404
    
    return jsonify({
        'saved_search': saved_search
    })

@app.route('/api/delete-saved-search/<search_id>', methods=['DELETE'])
def delete_saved_search(search_id):
    """Delete a saved search"""
    session_id = session.get('session_id')
    if not session_id:
        return jsonify({'error': 'No session found'}), 400
    
    if session_id in saved_searches:
        saved_searches[session_id] = [s for s in saved_searches[session_id] if s['id'] != search_id]
    
    return jsonify({'success': True})

@app.route('/api/start', methods=['POST'])
def start():
    """
    Initialize or reset a user session.
    
    Clears all previous answers and starts a new restaurant search.
    Returns the first question to ask the user.
    
    Returns:
        JSON: First question with options and restaurant count
    """
    session_id = session.get('session_id')
    if not session_id:
        session_id = str(uuid.uuid4())
        session['session_id'] = session_id
    
    # Clear all previous answers for this session
    user_sessions[session_id] = {}
    print(f"DEBUG: Started new session/reset session {session_id}, cleared all answers")
    
    # Get first question
    next_question = get_next_question(session_id)
    if next_question is None:
        # All done, get results
        return get_results(session_id)
    
    filtered = get_filtered_restaurants(session_id, exclude_attribute=next_question)
    options = get_options_for_attribute(next_question, filtered)
    
    # Add "No Preference" option
    if next_question == 'walking_distance':
        options_display = [str(opt) for opt in options] + ["No Preference"]
    elif next_question == 'rating':
        options_display = [str(opt) for opt in options] + ["No Preference"]
    else:
        options_display = options + ["No Preference"]
    
    question_texts = {
        'budget': "What is your budget?",
        'walking_distance': "What is your maximum walking distance (minutes)?",
        'dietary': "What is your dietary preference?",
        'meal_type': "What meal type are you looking for?",
        'seating_availability': "What seating availability do you need?",
        'cuisine': "What cuisine do you prefer?",
        'healthy_food': "Do you want healthy food?",
        'rating': "What is your minimum rating requirement?"
    }
    
    return jsonify({
        'question': question_texts[next_question],
        'attribute': next_question,
        'options': options_display,
        'restaurant_count': len(filtered)
    })

@app.route('/api/answer', methods=['POST'])
def answer():
    """
    Process a user's answer and return the next question or final results.
    
    Request JSON:
        {
            "attribute": "budget",
            "value": "10-15"
        }
    
    Returns:
        JSON: Next question with options, or final results if all questions answered
    """
    session_id = session.get('session_id')
    if not session_id:
        return jsonify({'error': 'No session found'}), 400
    
    data = request.json
    attribute = data.get('attribute')
    value = data.get('value')
    
    if not attribute or not value:
        return jsonify({'error': 'Missing attribute or value'}), 400
    
    # Store answer
    answers = user_sessions.get(session_id, {})
    
    # Handle "No Preference"
    if value == "No Preference":
        if attribute == 'walking_distance':
            value = '999'
        elif attribute == 'rating':
            value = '0'
        else:
            value = 'no_preference'
    elif attribute in ['walking_distance', 'rating']:
        value = str(value)
    
    answers[attribute] = value
    user_sessions[session_id] = answers
    
    # Note: We'll assert to Prolog when getting results, not here
    
    # Check if we're down to 1 restaurant
    check_and_auto_fill_remaining(session_id)
    
    # Get next question
    next_question = get_next_question(session_id)
    if next_question is None:
        # All done, get results
        return get_results(session_id)
    
    filtered = get_filtered_restaurants(session_id, exclude_attribute=next_question)
    options = get_options_for_attribute(next_question, filtered)
    
    # Add "No Preference" option
    if next_question == 'walking_distance':
        options_display = [str(opt) for opt in options] + ["No Preference"]
    elif next_question == 'rating':
        options_display = [str(opt) for opt in options] + ["No Preference"]
    else:
        options_display = options + ["No Preference"]
    
    question_texts = {
        'budget': "What is your budget?",
        'walking_distance': "What is your maximum walking distance (minutes)?",
        'dietary': "What is your dietary preference?",
        'meal_type': "What meal type are you looking for?",
        'seating_availability': "What seating availability do you need?",
        'cuisine': "What cuisine do you prefer?",
        'healthy_food': "Do you want healthy food?",
        'rating': "What is your minimum rating requirement?"
    }
    
    return jsonify({
        'question': question_texts[next_question],
        'attribute': next_question,
        'options': options_display,
        'restaurant_count': len(filtered)
    })

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def to_python_type(value):
    """
    Convert numpy/pandas types to native Python types for JSON serialization.
    
    Pandas often returns numpy-specific types (int64, float64) which aren't
    JSON serializable. This function converts them to standard Python types.
    
    Args:
        value: Value to convert (can be numpy type or regular Python type)
    
    Returns:
        Native Python type suitable for JSON serialization
    """
    import numpy as np
    if pd.isna(value):
        return None
    if isinstance(value, (np.integer, np.int64, np.int32)):
        return int(value)
    if isinstance(value, (np.floating, np.float64, np.float32)):
        return float(value)
    if isinstance(value, np.ndarray):
        return value.tolist()
    return value

def get_og_image_from_url(url):
    """
    Fetch Open Graph image from a URL (typically Google Maps).
    
    Attempts to extract the og:image meta tag from the provided URL.
    Results are cached to avoid repeated requests to the same URL.
    
    Args:
        url: The URL to fetch the image from
    
    Returns:
        str: URL of the Open Graph image, or None if not found
    """
    if not url or url == '':
        return None
    
    # Check cache first
    if url in restaurant_image_cache:
        return restaurant_image_cache[url]
    
    try:
        # Set headers to mimic a browser
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        # Fetch the page
        response = requests.get(url, headers=headers, timeout=5, allow_redirects=True)
        response.raise_for_status()
        
        # Parse HTML
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Try to find Open Graph image
        og_image = None
        
        # Check for og:image meta tag
        og_image_tag = soup.find('meta', property='og:image')
        if og_image_tag and og_image_tag.get('content'):
            og_image = og_image_tag.get('content')
        else:
            # Try alternate format
            og_image_tag = soup.find('meta', attrs={'name': 'og:image'})
            if og_image_tag and og_image_tag.get('content'):
                og_image = og_image_tag.get('content')
        
        # If no OG image, try to find any image in the page
        if not og_image:
            # Look for images in the page
            img_tags = soup.find_all('img')
            for img in img_tags:
                src = img.get('src') or img.get('data-src')
                if src and ('maps' in src.lower() or 'google' in src.lower() or 'restaurant' in src.lower()):
                    # Make absolute URL if relative
                    if src.startswith('//'):
                        og_image = 'https:' + src
                    elif src.startswith('/'):
                        parsed_url = urlparse(url)
                        og_image = f"{parsed_url.scheme}://{parsed_url.netloc}{src}"
                    elif not src.startswith('http'):
                        og_image = urljoin(url, src)
                    else:
                        og_image = src
                    break
        
        # Cache the result (even if None)
        restaurant_image_cache[url] = og_image
        return og_image
        
    except Exception as e:
        print(f"Error fetching OG image from {url}: {e}")
        # Cache None to avoid repeated failed requests
        restaurant_image_cache[url] = None
        return None

# ============================================================================
# PROLOG QUERY AND RESULTS
# ============================================================================

def get_results(session_id):
    """
    Query Prolog for final restaurant recommendations.
    
    This function:
    1. Clears previous Prolog facts
    2. Asserts all user answers as known/3 facts
    3. Queries Prolog's find_restaurant/1 predicate
    4. Enriches results with CSV data and images
    5. Returns JSON response with matched restaurants
    
    Args:
        session_id: Unique identifier for the user session
    
    Returns:
        Flask JSON response with restaurant recommendations
    """
    answers = user_sessions.get(session_id, {})
    
    print(f"DEBUG: get_results called for session {session_id}")
    print(f"DEBUG: Answers being used: {answers}")
    
    # Clear previous known facts for this session
    # Use query interface instead of call() to avoid access violations
    try:
        # Method 1: Use prolog.query to retract all known facts
        retract_query = prolog.query("retractall(known(_,_,_)).")
        list(retract_query)  # Execute the query
        retract_query.close()
        print("DEBUG: Cleared previous known facts using query interface")
    except Exception as e:
        print(f"DEBUG: Error clearing known facts: {e}")
        # Fallback: try alternative method
        try:
            prolog.assertz("clear_all :- retractall(known(_,_,_)).")
            clear_query = prolog.query("clear_all.")
            list(clear_query)
            clear_query.close()
            print("DEBUG: Cleared using fallback method")
        except Exception as e2:
            print(f"DEBUG: Fallback also failed: {e2}")
    
    # Assert all answers to Prolog
    for attr, value in answers.items():
        try:
            # Quote the attribute name to make it an atom, and ensure value is properly quoted
            prolog.assertz(f"known('{value}', '{attr}', '{value}')")
            print(f"DEBUG: Asserted known('{value}', '{attr}', '{value}')")
        except Exception as e:
            print(f"Error asserting {attr}={value}: {e}")
    
    # Query Prolog for restaurants - get ALL matching restaurants
    try:
        # Get all solutions from Prolog query
        query = prolog.query("find_restaurant(X).")
        restaurants = list(query)
        query.close()  # Close the query to free resources
        
        restaurant_list = []
        seen = set()
        
        # Process all results
        print(f"DEBUG: Prolog returned {len(restaurants)} result(s)")
        for result in restaurants:
            if 'X' not in result:
                continue
                
            restaurant_name = result['X']
            # Remove quotes if present (Prolog returns quoted strings)
            if isinstance(restaurant_name, str):
                restaurant_name = restaurant_name.strip("'\"")
            
            # Normalize name for deduplication (strip whitespace, lowercase for comparison)
            normalized_name = restaurant_name.strip()
            
            if normalized_name in seen:
                print(f"DEBUG: Skipping duplicate: '{restaurant_name}'")
                continue
            
            print(f"DEBUG: Processing restaurant: '{restaurant_name}' (normalized: '{normalized_name}')")
            
            # Get full restaurant data from CSV including Source
            restaurant_row = restaurant_data[restaurant_data['Restaurant Name'] == restaurant_name]
            if not restaurant_row.empty:
                print(f"DEBUG: Found in CSV: {restaurant_name}")
                try:
                    row = restaurant_row.iloc[0]
                    source_url = str(row['Source']) if 'Source' in restaurant_row.columns and pd.notna(row['Source']) else ''
                    
                    # Get Open Graph image from the URL (don't let this block or fail processing)
                    og_image = None
                    if source_url:
                        try:
                            og_image = get_og_image_from_url(source_url)
                        except Exception as img_error:
                            print(f"DEBUG: Error fetching image for {restaurant_name}: {img_error}")
                            og_image = None
                    
                    restaurant_info = {
                        'name': restaurant_name,
                        'source': source_url,
                        'image': og_image,
                        'budget': str(row['Max Budget (ARS thousands)']) if pd.notna(row['Max Budget (ARS thousands)']) else '',
                        'walking_distance': to_python_type(row['Max Walking Distance (min)']),
                        'dietary': str(row['Dietary Type']) if pd.notna(row['Dietary Type']) else '',
                        'meal_type': str(row['Meal Type']) if pd.notna(row['Meal Type']) else '',
                        'seating': str(row['Seating Availability']) if pd.notna(row['Seating Availability']) else '',
                        'cuisine': str(row['Cuisine']) if pd.notna(row['Cuisine']) else '',
                        'healthy': str(row['Healthy Food']) if pd.notna(row['Healthy Food']) else '',
                        'rating': to_python_type(row['Minimum Rating'])
                    }
                    restaurant_list.append(restaurant_info)
                    print(f"DEBUG: Successfully added {restaurant_name} (total: {len(restaurant_list)})")
                except Exception as e:
                    print(f"DEBUG: Error processing {restaurant_name}: {e}")
                    import traceback
                    traceback.print_exc()
                    # Still add basic info even if there's an error
                    restaurant_list.append({
                        'name': restaurant_name,
                        'source': ''
                    })
            else:
                # Fallback if restaurant not found in CSV
                print(f"DEBUG: Restaurant '{restaurant_name}' NOT found in CSV")
                # Try to find similar names (case-insensitive, strip whitespace)
                possible_matches = restaurant_data[
                    restaurant_data['Restaurant Name'].str.strip().str.lower() == restaurant_name.strip().lower()
                ]
                if not possible_matches.empty:
                    print(f"DEBUG: Found case-insensitive match: {possible_matches.iloc[0]['Restaurant Name']}")
                    restaurant_name = possible_matches.iloc[0]['Restaurant Name']
                    restaurant_row = possible_matches
                    row = restaurant_row.iloc[0]
                    source_url = str(row['Source']) if 'Source' in restaurant_row.columns and pd.notna(row['Source']) else ''
                    og_image = None
                    if source_url:
                        try:
                            og_image = get_og_image_from_url(source_url)
                        except:
                            og_image = None
                    restaurant_info = {
                        'name': restaurant_name,
                        'source': source_url,
                        'image': og_image,
                        'budget': str(row['Max Budget (ARS thousands)']) if pd.notna(row['Max Budget (ARS thousands)']) else '',
                        'walking_distance': to_python_type(row['Max Walking Distance (min)']),
                        'dietary': str(row['Dietary Type']) if pd.notna(row['Dietary Type']) else '',
                        'meal_type': str(row['Meal Type']) if pd.notna(row['Meal Type']) else '',
                        'seating': str(row['Seating Availability']) if pd.notna(row['Seating Availability']) else '',
                        'cuisine': str(row['Cuisine']) if pd.notna(row['Cuisine']) else '',
                        'healthy': str(row['Healthy Food']) if pd.notna(row['Healthy Food']) else '',
                        'rating': to_python_type(row['Minimum Rating'])
                    }
                    restaurant_list.append(restaurant_info)
                else:
                    print(f"DEBUG: No match found for '{restaurant_name}'")
                    restaurant_list.append({
                        'name': restaurant_name,
                        'source': ''
                    })
            seen.add(normalized_name)
        
        # Only use Prolog results - it's the source of truth
        # Python filtering was causing contamination from previous searches
        print(f"Found {len(restaurant_list)} restaurants matching criteria (from Prolog query)")
        
        # Store last search for this session
        from datetime import datetime
        last_search = {
            'timestamp': datetime.now().isoformat(),
            'answers': answers.copy(),
            'restaurants': restaurant_list.copy(),
            'count': len(restaurant_list)
        }
        user_sessions[session_id]['last_search'] = last_search
        
        return jsonify({
            'completed': True,
            'restaurants': restaurant_list,
            'last_search': last_search
        })
    except Exception as e:
        print(f"Error querying Prolog: {e}")
        return jsonify({
            'completed': True,
            'restaurants': []
        })

# ============================================================================
# APPLICATION ENTRY POINT
# ============================================================================

if __name__ == '__main__':
    # Run Flask development server
    # Note: For production, use a WSGI server like Gunicorn
    app.run(debug=True, port=5000)
