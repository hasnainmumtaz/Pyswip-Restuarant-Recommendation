"""
Natural Language Helper Module
Provides natural language question prompts and parsing utilities
"""

# Natural language question prompts
NL_PROMPTS = {
    'budget': "What is the maximum you would like to spend per person (in ARS thousands)?",
    'walking_distance': "How far (in walking minutes) would you be willing to go?",
    'dietary': "Do you follow a dietary practice such as vegan, vegetarian, or halal?",
    'meal_type': "Are you looking for breakfast, lunch, dinner, or a snack?",
    'seating_availability': "Would you prefer to sit in or take away?",
    'cuisine': "What type of cuisine would you like (Mediterranean, Western, Middle-Eastern, Asian, South Asian)?",
    'healthy_food': "Do you prefer healthy food options?",
    'rating': "What minimum rating (1-5 stars) are you looking for?"
}

def try_parse_nl_response(prolog, response, attribute):
    """
    Try to parse natural language response using DCG.
    Returns the parsed value or None if parsing fails.
    
    Args:
        prolog: PySwip Prolog instance
        response: User's text response
        attribute: The attribute being asked about
    
    Returns:
        Parsed value or None
    """
    try:
        # Clean the response
        response_clean = response.lower().strip().replace("'", "")
        
        # Query the Prolog DCG parser
        query_str = f"parse_nl_query('{response_clean}', Facts)"
        results = list(prolog.query(query_str))
        
        if results and 'Facts' in results[0]:
            facts = results[0]['Facts']
            # Look for the attribute we're asking about
            # DCG returns facts like budget('5-10'), dietary(vegan), etc.
            for fact in facts:
                fact_str = str(fact)
                # Check if this fact matches our attribute
                if attribute == 'budget' and 'budget(' in fact_str:
                    # Extract value from fact structure
                    import re
                    match = re.search(r"budget\('?([^']+)'?\)", fact_str)
                    if match:
                        return match.group(1)
                elif attribute == 'walking_distance' and 'distance(' in fact_str:
                    import re
                    match = re.search(r'distance\((\d+)\)', fact_str)
                    if match:
                        return match.group(1)
                elif attribute == 'dietary' and 'dietary(' in fact_str:
                    import re
                    match = re.search(r"dietary\('?([^']+)'?\)", fact_str)
                    if match:
                        return match.group(1)
                elif attribute == 'meal_type' and 'meal_type(' in fact_str:
                    import re
                    match = re.search(r"meal_type\('?([^']+)'?\)", fact_str)
                    if match:
                        return match.group(1)
                elif attribute == 'seating_availability' and 'seating(' in fact_str:
                    import re
                    match = re.search(r"seating\('?([^']+)'?\)", fact_str)
                    if match:
                        return match.group(1)
                elif attribute == 'cuisine' and 'cuisine(' in fact_str:
                    import re
                    match = re.search(r"cuisine\('?([^']+)'?\)", fact_str)
                    if match:
                        return match.group(1)
                elif attribute == 'healthy_food' and 'healthy(' in fact_str:
                    import re
                    match = re.search(r"healthy\('?([^']+)'?\)", fact_str)
                    if match:
                        value = match.group(1)
                        return 'yes' if value in ['yes', 'healthy'] else 'no'
                elif attribute == 'rating' and 'rating(' in fact_str:
                    import re
                    match = re.search(r'rating\((\d+)\)', fact_str)
                    if match:
                        return match.group(1)
    except Exception as e:
        pass
    return None


def format_option_display(attribute, value):
    """Format an option value for display"""
    if attribute == 'budget':
        return f"{value} ARS (thousands)"
    elif attribute == 'walking_distance':
        return f"{value} minutes"
    elif attribute == 'rating':
        return f"{value} stars"
    else:
        return value
