"""Single source of truth for what we ask the model to return."""

CARD_SCHEMA = {
    "type": "object",
    "properties": {
        "full_name": {"type": ["string", "null"], "description": "Person's name only."},
        "job_title": {"type": ["string", "null"]},
        "company": {"type": ["string", "null"], "description": "Organisation / brand name."},
        "department": {"type": ["string", "null"]},
        "emails": {"type": "array", "items": {"$ref": "#/$defs/labeled"}},
        "phones": {
            "type": "array",
            "items": {"$ref": "#/$defs/labeled"},
            "description": "Every phone-like number. label: mobile, office, fax, whatsapp, toll-free, or other.",
        },
        "websites": {"type": "array", "items": {"type": "string"}},
        "social": {
            "type": "array",
            "items": {"$ref": "#/$defs/labeled"},
            "description": "label = platform (linkedin, twitter, instagram, facebook...), value = handle or URL.",
        },
        "address": {"type": ["string", "null"], "description": "Full postal address on one line."},
        "extra": {
            "type": "object",
            "additionalProperties": {"type": "string"},
            "description": "Any other labeled info (NTN, Reg No, License, Tagline, Services...) as label -> value, using the card's own label.",
        },
        "raw_text": {"type": "string", "description": "All text visible on the card, line by line."},
        "uncertain_fields": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Values you could NOT read with full certainty (blurry, cut off, glare). Write each as 'field: value as read', e.g. 'phone: 0300-12?4567'.",
        },
    },
    "required": ["emails", "phones", "websites", "social", "extra", "raw_text", "uncertain_fields"],
    "$defs": {
        "labeled": {
            "type": "object",
            "properties": {"value": {"type": "string"}, "label": {"type": ["string", "null"]}},
            "required": ["value"],
        }
    },
}
