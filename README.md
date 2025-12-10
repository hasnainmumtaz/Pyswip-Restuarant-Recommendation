# Restaurant Recommendation System

An intelligent restaurant recommendation system built with Python and Prolog that uses dynamic questioning to help users find the perfect restaurant based on their preferences.

## Features

- **Dynamic Questioning**: Only asks questions that are necessary to narrow down restaurant options
- **Smart Filtering**: Options are dynamically filtered based on previous answers, showing only relevant choices
- **Early Termination**: Automatically stops asking questions once a unique restaurant is identified
- **Flexible Preferences**: Users can select "No Preference" for any attribute to keep options open
- **Real-time Updates**: Shows how many restaurants remain possible after each answer

## Requirements

### System Requirements
- Python 3.7+
- SWI-Prolog (must be installed separately)

### Python Dependencies
- `pyswip` - Python interface to SWI-Prolog
- `pandas` - For CSV data handling

## Installation

### 1. Install SWI-Prolog

**Windows:**
- Download from [SWI-Prolog Downloads](https://www.swi-prolog.org/download/stable)
- Install and ensure it's added to your system PATH
- Or use Chocolatey: `choco install swi-prolog`

**macOS:**
```bash
brew install swi-prolog
```

**Linux:**
```bash
sudo apt-get install swi-prolog
```

### 2. Install Python Dependencies

```bash
pip install pyswip pandas
```

Or create a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install pyswip pandas
```

## Usage

1. Ensure your `resturant_data.csv` file is in the same directory as `app.py`
2. Run the application:

```bash
python app.py
```

3. Answer the questions as they appear. The system will:
   - Show you filtered options based on previous answers
   - Display how many restaurants are still possible
   - Automatically skip remaining questions if a unique restaurant is found

## Project Structure

```
CS152 - LBA/
├── app.py                 # Main application file
├── kb.py                  # Prolog knowledge base with rules and ask predicates
├── resturant_data.csv     # Restaurant database
└── README.md              # This file
```

## How It Works

### Architecture

The system uses a hybrid approach combining:
- **Prolog** for declarative logic and rule-based reasoning
- **Python** for data handling, user interaction, and dynamic filtering

### Key Components

1. **Data Loading** (`app.py`):
   - Reads restaurant data from CSV
   - Converts and asserts restaurant facts into Prolog

2. **Dynamic Questioning** (`kb.py`):
   - Uses `ask/2` predicate to cache answers and avoid redundant questions
   - Only prompts when necessary

3. **Smart Filtering** (`app.py`):
   - Filters restaurant options based on current preferences
   - Updates available choices dynamically
   - Shows count of remaining possible restaurants

4. **Early Termination** (`app.py`):
   - Checks after each answer if only 1 restaurant remains
   - Automatically fills remaining attributes with "no preference"
   - Skips unnecessary questions

### Query Attributes

The system asks about:
- **Budget**: Price range in ARS (thousands)
- **Walking Distance**: Maximum walking distance in minutes
- **Dietary Type**: normal, vegan, vegetarian, halal
- **Meal Type**: breakfast, lunch, dinner, snacks
- **Seating Availability**: can sit, take away only
- **Cuisine**: Mediterranean, Western, Middle-Eastern, Asian, South Asian
- **Healthy Food**: yes, no
- **Minimum Rating**: 1-5 scale

## Example Session

```
==========
Available Budgets (from 12 possible restaurants):
1. 25-30
2. 10-15
3. 5-10
4. 15-20
5. 0-5
6. No Preference
What is your budget? 1
You have selected 25-30 as your budget

✓ We've identified your restaurant: Don Julio
Skipping remaining questions...

You can go to:
- Don Julio
```

## Customization

### Adding More Restaurants

Edit `resturant_data.csv` and add new rows with the following columns:
- Restaurant Name
- Max Budget (ARS thousands)
- Max Walking Distance (min)
- Dietary Type
- Meal Type
- Seating Availability
- Cuisine
- Healthy Food
- Minimum Rating

### Modifying Rules

Edit `kb.py` to change the Prolog rules that determine restaurant matching logic.

## Troubleshooting

### SWI-Prolog Not Found Error

If you see `SwiPrologNotFoundError`:
1. Ensure SWI-Prolog is installed
2. Verify it's in your system PATH
3. Restart your terminal/IDE after installation

### Import Errors

If `pyswip` import fails:
- Make sure you're using the correct Python environment
- Reinstall: `pip install --upgrade pyswip`

### CSV File Not Found

Ensure `resturant_data.csv` is in the same directory as `app.py`

## License

This project is part of CS152 coursework.

