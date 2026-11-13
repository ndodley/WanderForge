TOKYO_PLAN = {
    "title": "Tokyo Anime & Street Food Adventure",
    "destination": "Tokyo, Japan",
    "travelers": 2,
    "budget": 1500,
    "interests": "anime, street food",
    "summary": "Three days of anime hotspots and the best street food in Tokyo.",
    "days": [
        {
            "day_number": 1,
            "title": "Akihabara and Ueno",
            "activities": [
                {"time_of_day": "morning", "name": "Akihabara Electric Town", "location": "Akihabara",
                 "category": "shopping", "estimated_cost": 80, "description": "Anime shops and arcades."},
                {"time_of_day": "afternoon", "name": "Ueno Park", "location": "Ueno",
                 "category": "nature", "estimated_cost": 0, "description": "Walk the park and see the temples."},
                {"time_of_day": "evening", "name": "Ameyoko Market street food", "location": "Ueno",
                 "category": "food", "estimated_cost": 40, "description": "Skewers, takoyaki and fresh fruit."},
            ],
        },
        {
            "day_number": 2,
            "title": "Ghibli and Shinjuku",
            "activities": [
                {"time_of_day": "morning", "name": "Ghibli Museum", "location": "Mitaka",
                 "category": "culture", "estimated_cost": 30, "description": "Book tickets in advance."},
                {"time_of_day": "afternoon", "name": "Nakano Broadway", "location": "Nakano",
                 "category": "shopping", "estimated_cost": 60, "description": "Vintage manga and figures."},
                {"time_of_day": "evening", "name": "Omoide Yokocho", "location": "Shinjuku",
                 "category": "food", "estimated_cost": 50, "description": "Tiny yakitori bars in Memory Lane."},
            ],
        },
        {
            "day_number": 3,
            "title": "Tsukiji and Shibuya",
            "activities": [
                {"time_of_day": "morning", "name": "Tsukiji Outer Market", "location": "Tsukiji",
                 "category": "food", "estimated_cost": 45, "description": "Sushi breakfast and tamagoyaki."},
                {"time_of_day": "afternoon", "name": "Shibuya Crossing and Pokemon Center", "location": "Shibuya",
                 "category": "sightseeing", "estimated_cost": 30, "description": "The famous crossing."},
                {"time_of_day": "evening", "name": "Ramen in Shibuya", "location": "Shibuya",
                 "category": "food", "estimated_cost": 30, "description": "End the trip with ramen."},
            ],
        },
    ],
}

LISBON_PLAN = {
    "title": "Lisbon on a Budget",
    "destination": "Lisbon, Portugal",
    "travelers": 1,
    "budget": 400,
    "interests": "history, viewpoints, pastries",
    "summary": "Two easy days of trams, viewpoints and pastel de nata.",
    "days": [
        {
            "day_number": 1,
            "title": "Alfama and Baixa",
            "activities": [
                {"time_of_day": "morning", "name": "Tram 28 ride", "location": "Martim Moniz",
                 "category": "sightseeing", "estimated_cost": 3, "description": "Go early to beat the crowds."},
                {"time_of_day": "evening", "name": "Fado dinner", "location": "Alfama",
                 "category": "culture", "estimated_cost": 45, "description": "Traditional music with dinner."},
            ],
        },
        {
            "day_number": 2,
            "title": "Belem",
            "activities": [
                {"time_of_day": "morning", "name": "Jeronimos Monastery", "location": "Belem",
                 "category": "culture", "estimated_cost": 12, "description": "Stunning architecture."},
                {"time_of_day": "afternoon", "name": "Pasteis de Belem", "location": "Belem",
                 "category": "food", "estimated_cost": 8, "description": "The original pastel de nata."},
            ],
        },
    ],
}

SAMPLE_PLANS = [TOKYO_PLAN, LISBON_PLAN]
