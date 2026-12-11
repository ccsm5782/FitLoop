"""AI 응답 검증용 JSON Schema (명세서 부록 B, C)."""

ROUTINE_RESPONSE_SCHEMA = {
    "type": "object",
    "required": ["title", "weeks"],
    "properties": {
        "title": {"type": "string"},
        "weeks": {
            "type": "array",
            "minItems": 4,
            "maxItems": 4,
            "items": {
                "type": "object",
                "required": ["week_number", "focus", "days"],
                "properties": {
                    "week_number": {"type": "integer", "minimum": 1, "maximum": 4},
                    "focus": {"type": "string"},
                    "days": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["day_offset", "title", "estimated_minutes", "exercises"],
                            "properties": {
                                "day_offset": {"type": "integer", "minimum": 0, "maximum": 27},
                                "title": {"type": "string"},
                                "estimated_minutes": {"type": "integer", "minimum": 10, "maximum": 240},
                                "exercises": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "required": ["exercise_id", "sets", "reps_min", "reps_max", "rest_seconds"],
                                        "properties": {
                                            "exercise_id": {"type": "integer"},
                                            "sets": {"type": "integer", "minimum": 1, "maximum": 10},
                                            "reps_min": {"type": "integer", "minimum": 1, "maximum": 100},
                                            "reps_max": {"type": "integer", "minimum": 1, "maximum": 100},
                                            "rest_seconds": {"type": "integer", "minimum": 10, "maximum": 600},
                                            "note": {"type": "string"},
                                        },
                                    },
                                },
                            },
                        },
                    },
                },
            },
        },
    },
}

INBODY_RESPONSE_SCHEMA = {
    "type": "object",
    "required": [
        "measured_at",
        "weight_kg",
        "skeletal_muscle_mass_kg",
        "body_fat_mass_kg",
        "body_fat_percentage",
        "bmi",
        "confidence",
        "warnings",
    ],
    "properties": {
        "measured_at": {"type": ["string", "null"]},
        "weight_kg": {"type": ["number", "null"]},
        "skeletal_muscle_mass_kg": {"type": ["number", "null"]},
        "body_fat_mass_kg": {"type": ["number", "null"]},
        "body_fat_percentage": {"type": ["number", "null"]},
        "bmi": {"type": ["number", "null"]},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "warnings": {"type": "array", "items": {"type": "string"}},
    },
}
