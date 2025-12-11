"""
Extended Knowledge Base with DCG (Definite Clause Grammar) for Natural Language Processing
"""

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

% ============================================
% DCG for Natural Language Query Parsing
% ============================================

% Main parse entry point - parses text input and extracts facts
parse_nl_query(Input, Facts) :-
    atom(Input),
    atom_codes(Input, Codes),
    downcase_codes(Codes, LowerCodes),
    tokenize_codes(LowerCodes, Tokens),
    phrase(statements(Facts), Tokens), !.

parse_nl_query(Input, Facts) :-
    is_list(Input),
    phrase(statements(Facts), Input), !.

parse_nl_query(_, []).

% Helper to convert codes to lowercase
downcase_codes([], []).
downcase_codes([C|Cs], [LC|LCs]) :-
    (C >= 65, C =< 90 -> LC is C + 32 ; LC = C),
    downcase_codes(Cs, LCs).

% Tokenize into words (atoms)
tokenize_codes(Codes, Tokens) :-
    split_on_spaces(Codes, WordCodes),
    codes_to_atoms(WordCodes, Tokens).

split_on_spaces([], []).
split_on_spaces(Codes, [Word|Rest]) :-
    skip_spaces(Codes, C1),
    take_word(C1, Word, C2),
    Word \= [],
    !,
    split_on_spaces(C2, Rest).
split_on_spaces(_, []).

skip_spaces([], []).
skip_spaces([C|Cs], Rest) :-
    (C = 32 ; C = 9 ; C = 10 ; C = 13 ; C = 44 ; C = 46 ; C = 33 ; C = 63),
    !,
    skip_spaces(Cs, Rest).
skip_spaces(Cs, Cs).

take_word([], [], []).
take_word([C|Cs], [], [C|Cs]) :-
    (C = 32 ; C = 9 ; C = 10 ; C = 13 ; C = 44 ; C = 46 ; C = 33 ; C = 63),
    !.
take_word([C|Cs], [C|Word], Rest) :-
    take_word(Cs, Word, Rest).

codes_to_atoms([], []).
codes_to_atoms([[]|Rest], Atoms) :- !, codes_to_atoms(Rest, Atoms).
codes_to_atoms([Codes|Rest], [Atom|Atoms]) :-
    atom_codes(Atom, Codes),
    codes_to_atoms(Rest, Atoms).

% Top-level: parse multiple statements
statements([F|Fs]) --> statement(F), statements(Fs).
statements([F]) --> statement(F).
statements([]) --> [].

% Individual statement parsers
statement(budget(V)) --> budget_expr(V).
statement(distance(V)) --> distance_expr(V).
statement(dietary(V)) --> dietary_expr(V).
statement(meal_type(V)) --> meal_expr(V).
statement(seating(V)) --> seating_expr(V).
statement(cuisine(V)) --> cuisine_expr(V).
statement(healthy(V)) --> healthy_expr(V).
statement(rating(V)) --> rating_expr(V).
statement(_) --> [_].  % Skip unknown words

% Budget expressions
budget_expr(V) --> optional_budget_intro, budget_value(V).

optional_budget_intro --> [budget] | [spend] | [].

budget_value('0-5') --> ['0-5'] | ['0'], ['-'], ['5'] | [cheap] | [low].
budget_value('5-10') --> ['5-10'] | ['5'], ['-'], ['10'] | [affordable].
budget_value('10-15') --> ['10-15'] | ['10'], ['-'], ['15'] | [moderate].
budget_value('15-20') --> ['15-20'] | ['15'], ['-'], ['20'].
budget_value('20-25') --> ['20-25'] | ['20'], ['-'], ['25'].
budget_value('25-30') --> ['25-30'] | ['25'], ['-'], ['30'] | [expensive] | [high].

% Distance expressions
distance_expr(V) --> optional_distance_intro, distance_value(V).

optional_distance_intro --> [distance] | [walk] | [far] | [].

distance_value(5) --> ['5'] | [five].
distance_value(10) --> ['10'] | [ten].
distance_value(15) --> ['15'] | [fifteen].
distance_value(20) --> ['20'] | [twenty].
distance_value(25) --> ['25'].
distance_value(30) --> ['30'] | [thirty].

% Dietary expressions
dietary_expr(V) --> optional_dietary_intro, dietary_value(V).

optional_dietary_intro --> [dietary] | [diet] | [].

dietary_value(vegan) --> [vegan].
dietary_value(vegetarian) --> [vegetarian] | [veggie].
dietary_value(halal) --> [halal].
dietary_value(normal) --> [normal] | [regular] | [omnivore].

% Meal type expressions
meal_expr(V) --> optional_meal_intro, meal_value(V).

optional_meal_intro --> [meal] | [eating] | [].

meal_value(breakfast) --> [breakfast].
meal_value(lunch) --> [lunch].
meal_value(dinner) --> [dinner].
meal_value(snacks) --> [snacks] | [snack].

% Seating expressions
seating_expr(V) --> optional_seating_intro, seating_value(V).

optional_seating_intro --> [seating] | [].

seating_value('can sit') --> [sit] | [dine], [in] | [sitting].
seating_value('take away only') --> [take], [away] | [takeaway] | [takeout].

% Cuisine expressions
cuisine_expr(V) --> optional_cuisine_intro, cuisine_value(V).

optional_cuisine_intro --> [cuisine] | [food] | [].

cuisine_value('Mediterranean') --> [mediterranean].
cuisine_value('Western') --> [western].
cuisine_value('Middle-Eastern') --> [middle], [eastern] | [middleeastern].
cuisine_value('Asian') --> [asian].
cuisine_value('South Asian') --> [south], [asian] | [southasian].

% Healthy food expressions
healthy_expr(V) --> optional_healthy_intro, healthy_value(V).

optional_healthy_intro --> [healthy] | [health] | [].

healthy_value(yes) --> [yes] | [healthy].
healthy_value(no) --> [no] | [unhealthy].

% Rating expressions
rating_expr(V) --> optional_rating_intro, rating_value(V).

optional_rating_intro --> [rating] | [stars] | [star] | [].

rating_value(1) --> ['1'] | [one].
rating_value(2) --> ['2'] | [two].
rating_value(3) --> ['3'] | [three].
rating_value(4) --> ['4'] | [four].
rating_value(5) --> ['5'] | [five].
"""
