"""Номерной фонд пилотного отеля (подтверждён владельцем 2026-12-13). Цены в сомах."""

PILOT = {
    "tenant": "Пилот",
    "property": "MiniHotel (пилот)",
    "room_types": [
        {
            "name": "Стандарт",
            "description": "Двуспальная + односпальная, свой душ и туалет, ТВ",
            "allow_sharing": False,
            "rates": {"per_unit": 6000, "per_place": (2500, 2000)},
            "rooms": [
                {"number": "201", "floor": 2, "beds": [("1", "double"), ("2", "single")]},
                {"number": "202", "floor": 2, "beds": [("1", "double"), ("2", "single")]},
            ],
        },
        {
            "name": "Семейный",
            "description": "Двуспальная + 2 односпальные, свой душ и туалет",
            "allow_sharing": False,
            "rates": {"per_unit": 8000, "per_place": (2500, 2000)},
            "rooms": [{"number": "101", "floor": 1, "beds": [("1", "double"), ("2", "single"), ("3", "single")]}],
        },
        {
            "name": "Хостел",
            "description": "3 двуспальные + 1 односпальная, общий душ и туалет рядом",
            "allow_sharing": True,
            "rates": {"per_place": (1500, 1500)},
            "rooms": [
                {"number": "Х", "floor": None, "beds": [("1", "double"), ("2", "double"), ("3", "double"), ("4", "single")]}
            ],
        },
    ],
    "zones": ["Душ хостела", "Туалет хостела", "Кухня"],
}
