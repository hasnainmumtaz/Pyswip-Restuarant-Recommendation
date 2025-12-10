KB = r"""
%  Tell prolog that known/3 and multivalued/1 will be added later
:- dynamic known/3, multivalued/1.
:- discontiguous restaurant/9.

% Enter your KB below this line:

% Askables
budget(X):- ask(budget, X).
walking_distance(X) :- ask(walking_distance, X).
dietary(X) :- ask(dietary, X).
meal_type(X) :- ask(meal_type, X).
seating_availability(X) :- ask(seating_availability, X).
cuisine(X) :- ask(cuisine, X).
healthy_food(X) :- ask(healthy_food, X).
rating(X) :- ask(rating, X).

find_restaurant(X):-
    % Get user preferences with defaults
    (budget(UserBudget) -> true; UserBudget = 'no_preference'),
    (walking_distance(MaxWalkingDistanceStr) -> true; MaxWalkingDistanceStr = '999'),
    (nonvar(MaxWalkingDistanceStr) -> atom_number(MaxWalkingDistanceStr, MaxWalkingDistance); MaxWalkingDistance = 999),
    (dietary(UserDietary) -> true; UserDietary = 'no_preference'),
    (meal_type(UserMealType) -> true; UserMealType = 'no_preference'),
    (seating_availability(UserSeatingAvailability) -> true; UserSeatingAvailability = 'no_preference'),
    (cuisine(UserCuisine) -> true; UserCuisine = 'no_preference'),
    (healthy_food(UserHealthyFood) -> true; UserHealthyFood = 'no_preference'),
    (rating(MinRatingStr) -> true; MinRatingStr = '0'),
    (nonvar(MinRatingStr) -> atom_number(MinRatingStr, MinRating); MinRating = 0),
    % Find matching restaurant
    restaurant(X, Budget, WalkingDistance, Dietary, MealType, SeatingAvailability, Cuisine, HealthyFood, Rating),
    (UserBudget = 'no_preference'; Budget = UserBudget),
    (MaxWalkingDistance = 999; number(WalkingDistance), WalkingDistance =< MaxWalkingDistance),
    (UserDietary = 'no_preference'; Dietary = UserDietary),
    (UserMealType = 'no_preference'; MealType = UserMealType),
    (UserSeatingAvailability = 'no_preference'; SeatingAvailability = UserSeatingAvailability),
    (UserCuisine = 'no_preference'; Cuisine = UserCuisine),
    (UserHealthyFood = 'no_preference'; HealthyFood = UserHealthyFood),
    (MinRating = 0; number(Rating), Rating >= MinRating).

% Ask clauses - ensure variable is always instantiated
ask(A, V):-
    known(StoredValue, A, StoredV),
    StoredValue \== no,
    nonvar(StoredV),  % Ensure StoredV is instantiated
    V = StoredV,
    !.

ask(A, V):-
    \+multivalued(A),
    known(_, A, V2),
    nonvar(V2),
    V \== V2,
    !, fail.

ask(A, V):-
    read_py(A, V, Y),
    nonvar(Y),  % Ensure Y is instantiated
    assertz(known(Y, A, V)),
    V = Y,
    true.
"""