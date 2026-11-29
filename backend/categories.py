"""Expense categories (US23)."""

MAX_CATEGORY_LENGTH = 40
DEFAULT_CATEGORY = "General"

# Built-in categories offered in the UI. Free-text categories are still accepted
# so bills created before Sprint 4 (e.g. "Rent") keep working.
CATEGORIES = [
    {"name": "Food",          "icon": "🍔"},
    {"name": "Groceries",     "icon": "🛒"},
    {"name": "Transport",     "icon": "🚗"},
    {"name": "Rent",          "icon": "🏠"},
    {"name": "Utilities",     "icon": "💡"},
    {"name": "Entertainment", "icon": "🎬"},
    {"name": "Shopping",      "icon": "🛍️"},
    {"name": "Travel",        "icon": "✈️"},
    {"name": "Health",        "icon": "💊"},
    {"name": "General",       "icon": "🧾"},
]

_BY_LOWER = {c["name"].lower(): c["name"] for c in CATEGORIES}
ICONS = {c["name"]: c["icon"] for c in CATEGORIES}


def normalize_category(raw):
    """Return (category, error). Built-ins match case-insensitively."""
    if raw is None:
        return DEFAULT_CATEGORY, None
    if not isinstance(raw, str):
        return None, "Category must be text."
    value = " ".join(raw.split())
    if not value:
        return DEFAULT_CATEGORY, None
    if len(value) > MAX_CATEGORY_LENGTH:
        return None, f"Category must be {MAX_CATEGORY_LENGTH} characters or fewer."
    return _BY_LOWER.get(value.lower(), value), None
