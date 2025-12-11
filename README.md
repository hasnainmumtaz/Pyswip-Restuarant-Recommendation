# 🍽️ Restaurant Recommendation System

An intelligent restaurant recommendation system that uses **Prolog-based declarative logic** combined with a modern **Flask web interface** to help users find the perfect dining spot based on their preferences.

## 📋 Table of Contents

- [Features](#features)
- [System Architecture](#system-architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [How It Works](#how-it-works)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)
- [Future Enhancements](#future-enhancements)

## ✨ Features

- **Intelligent Filtering**: Uses Prolog's declarative logic for robust restaurant matching
- **Interactive Interface**: Clean, modern web UI with real-time feedback
- **Dynamic Questions**: Only asks relevant questions based on available restaurants
- **Early Termination**: Stops asking questions when only one match remains
- **Rich Restaurant Data**: 
  - Google Maps integration with clickable links
  - Automatic image extraction from Open Graph meta tags
  - Detailed restaurant information (budget, cuisine, dietary options, etc.)
- **Search Management**:
  - Save searches with custom names
  - View search history
  - Delete saved searches
- **Session Management**: Each user gets an independent session
- **Responsive Design**: Works on desktop and mobile devices

## 🏗️ System Architecture

### Technologies Used

- **Backend**: Python 3.x with Flask web framework
- **Logic Engine**: SWI-Prolog via PySwip
- **Data Processing**: Pandas for CSV handling and data manipulation
- **Web Scraping**: BeautifulSoup4 for Open Graph image extraction
- **Frontend**: HTML, Tailwind CSS, Vanilla JavaScript

### Architecture Diagram

```
┌─────────────┐
│   Browser   │
│  (HTML/JS)  │
└──────┬──────┘
       │ HTTP
       ↓
┌─────────────┐      ┌──────────────┐
│    Flask    │◄────►│   Prolog KB  │
│  (Python)   │      │  (find_rest) │
└──────┬──────┘      └──────────────┘
       │
       ↓
┌─────────────┐      ┌──────────────┐
│  Pandas DF  │◄────►│ restaurant   │
│ (Filtering) │      │  _data.csv   │
└─────────────┘      └──────────────┘
```

## 📦 Prerequisites

- **Python**: Version 3.8 or higher
- **SWI-Prolog**: Version 8.0 or higher
  - Download from: https://www.swi-prolog.org/Download.html
  - **Important**: Make sure to add SWI-Prolog to your system PATH during installation
- **pip**: Python package manager (usually comes with Python)

### Installing SWI-Prolog

#### Windows
1. Download the installer from https://www.swi-prolog.org/Download.html
2. Run the installer and **check the option to add to PATH**
3. Verify installation: Open Command Prompt and run `swipl --version`

#### macOS
```bash
brew install swi-prolog
```

#### Linux (Ubuntu/Debian)
```bash
sudo apt-get update
sudo apt-get install swi-prolog
```

## 🚀 Installation

1. **Clone or download the project**
   ```bash
   cd "path/to/CS152 - LBA"
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv .venv
   
   # On Windows
   .venv\Scripts\activate
   
   # On macOS/Linux
   source .venv/bin/activate
   ```

3. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Verify SWI-Prolog installation**
   ```bash
   swipl --version
   ```
   You should see the SWI-Prolog version information.

## 💻 Usage

### Starting the Application

1. **Activate your virtual environment** (if using one)
   ```bash
   # Windows
   .venv\Scripts\activate
   
   # macOS/Linux
   source .venv/bin/activate
   ```

2. **Run the Flask application**
   ```bash
   python app.py
   ```

3. **Open your web browser** and navigate to:
   ```
   http://localhost:5000
   ```

### Using the Application

1. **Start a Search**: Click the "Start" button
2. **Answer Questions**: Select your preferences from the provided options
   - Budget range (ARS thousands)
   - Maximum walking distance (minutes)
   - Dietary preferences (normal, vegetarian, vegan, halal)
   - Meal type (breakfast, lunch, dinner, snacks)
   - Seating availability (can sit, take away only)
   - Cuisine preference (Asian, Western, Mediterranean, etc.)
   - Healthy food preference
   - Minimum rating
3. **View Results**: See matched restaurants with:
   - Restaurant name and details
   - Google Maps link (click to open)
   - Restaurant image (if available)
4. **Save Search**: Click "Save Search" to save results with a custom name
5. **Start Over**: Click "Start Over" to begin a new search

### Command-Line Interface (Optional)

For testing or debugging, you can use the command-line interface:

```bash
python app_cli.py
```

## 📁 Project Structure

```
CS152 - LBA/
│
├── app.py                  # Main Flask application (Web Interface)
├── app_cli.py              # Command-line interface version
├── kb.py                   # Prolog knowledge base definitions
├── resturant_data.csv      # Restaurant data
├── requirements.txt        # Python dependencies
├── README.md              # This file
│
├── templates/
│   └── index.html         # Main web interface template
│
└── static/               # (Optional) Static assets
    ├── css/
    └── js/
```

## 🔍 How It Works

### 1. Data Loading
- Restaurant data is loaded from `resturant_data.csv` into a Pandas DataFrame
- Each restaurant is asserted into the Prolog knowledge base as a fact:
  ```prolog
  restaurant(Name, Budget, WalkingDistance, Dietary, MealType, 
             SeatingAvailability, Cuisine, HealthyFood, Rating).
  ```

### 2. Question Flow
- **Python (Flask)** handles the question flow:
  - Filters restaurants based on current answers
  - Generates dynamic options from available restaurants
  - Shows restaurant count after each answer
  - Stops early if only 1 restaurant remains

### 3. Final Query
- **Prolog** performs the final matching:
  - User answers are asserted as `known/3` facts
  - The `find_restaurant/1` predicate queries matching restaurants
  - Prolog's declarative logic ensures consistent, logical matching

### 4. Result Enrichment
- Python enriches results with:
  - Full restaurant data from CSV
  - Google Maps URLs
  - Open Graph images from URLs
  - Formatted data for display

### Key Design Decisions

- **Hybrid Approach**: Python for UI/filtering, Prolog for logic reasoning
- **Early Termination**: Improves UX by not asking unnecessary questions
- **Deduplication**: Handles Prolog's multiple solutions (due to backtracking)
- **Robust State Clearing**: Uses `prolog.query("retractall(known(_,_,_)).")` to avoid access violations
- **Image Caching**: Reduces repeated HTTP requests for images

## ⚙️ Configuration

### Modifying Restaurant Data

Edit `resturant_data.csv` with the following columns:
- `Restaurant Name`: Name of the restaurant
- `Max Budget (ARS thousands)`: Budget range (e.g., "10-15", "25-30")
- `Max Walking Distance (min)`: Maximum walking distance in minutes
- `Dietary Type`: normal, vegetarian, vegan, halal
- `Meal Type`: breakfast, lunch, dinner, snacks
- `Seating Availability`: "can sit", "take away only"
- `Cuisine`: Asian, Western, Mediterranean, etc.
- `Healthy Food`: yes, no
- `Minimum Rating`: Numeric rating (e.g., 4.5, 4.7)
- `Source`: Google Maps URL

### Modifying the Knowledge Base

Edit `kb.py` to change the Prolog logic:
- Add new attributes to `find_restaurant/1`
- Modify matching rules
- Add new predicates

### Changing the Port

In `app.py`, modify the last line:
```python
app.run(debug=True, port=5000)  # Change 5000 to your desired port
```

## 🔧 Troubleshooting

### Common Issues

**1. "ModuleNotFoundError: No module named 'pyswip'"**
- Solution: Install dependencies: `pip install -r requirements.txt`

**2. "Could not find the SWI-Prolog library"**
- Solution: 
  - Install SWI-Prolog from https://www.swi-prolog.org/Download.html
  - Make sure it's added to your system PATH
  - Restart your terminal/IDE after installation

**3. "Access violation" errors when clearing Prolog facts**
- Solution: The code has been updated to use `prolog.query("retractall(...)")` instead of `call(retractall(...))` to avoid this issue

**4. Wrong restaurants in results**
- Solution: Make sure to click "Start Over" between searches to clear previous answers

**5. Images not loading**
- Solution: 
  - Check your internet connection
  - Some URLs may not have Open Graph images
  - Images are cached after first fetch

### Debug Mode

The application runs in debug mode by default. Check the terminal output for:
- `DEBUG: Prolog returned X result(s)` - Number of matches found
- `DEBUG: Answers being used: {...}` - Current user answers
- Error messages and stack traces

## 🚀 Future Enhancements

- [ ] **User Authentication**: Allow users to save preferences across sessions
- [ ] **Rating System**: Let users rate restaurants after visiting
- [ ] **Advanced Filters**: Price ranges, opening hours, distance from location
- [ ] **Map Integration**: Interactive map showing restaurant locations
- [ ] **Recommendation Algorithm**: ML-based recommendations based on user history
- [ ] **Mobile App**: Native mobile application
- [ ] **Multi-language Support**: Support for multiple languages
- [ ] **Admin Panel**: Web interface for managing restaurant data

## 📝 License

This project is for educational purposes (CS152 - Logic and Automated Reasoning course).

## 👥 Contributors

This project was created as part of the CS152 - LBA coursework.

## 🙏 Acknowledgments

- SWI-Prolog for the powerful logic programming engine
- Flask for the lightweight web framework
- Tailwind CSS for the beautiful UI components
- shadcn/ui for design inspiration

---

**Happy Restaurant Hunting! 🍽️✨**
