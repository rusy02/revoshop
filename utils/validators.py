"""Input validation helpers shared by the route files (no database access here)."""

from decimal import Decimal

DIFFICULTY_LEVELS = ("beginner", "intermediate", "advanced")
MAX_PRICE = Decimal("9999999999.99")  # the largest value that fits NUMERIC(12,2)

PRODUCT_FIELDS = (
    "category_id",
    "product_name",
    "sku",
    "description",
    "difficulty_level",
    "estimated_duration_hours",
    "price_idr",
    "is_active",
)
PRODUCT_REQUIRED = (
    "category_id",
    "product_name",
    "sku",
    "difficulty_level",
    "estimated_duration_hours",
    "price_idr",
)


def clean_str(value):
    """Return a stripped string, or an empty string if the value is not a string."""
    return value.strip() if isinstance(value, str) else ""


def parse_int(value):
    """Return a whole number from an int or a digit string, otherwise None (booleans are rejected)."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdecimal():
        return int(value.strip())
    return None


def parse_decimal(value):
    """Return a Decimal with at most 2 decimal places, otherwise None."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        number = Decimal(str(value).strip())
    except ArithmeticError:
        return None
    if not number.is_finite() or number.as_tuple().exponent < -2:
        return None
    return number


def validate_product(data, partial=False):
    """Validate a product payload and return (clean_data, errors).

    partial=False (POST): every required field must be present.
    partial=True  (PUT):  only the fields that are present are validated.
    """
    clean, errors = {}, {}

    for field in data:
        if field not in PRODUCT_FIELDS:
            errors[field] = "Unknown field"

    if not partial:
        for field in PRODUCT_REQUIRED:
            if field not in data:
                errors[field] = "This field is required"

    if "category_id" in data:
        value = parse_int(data["category_id"])
        if value is None or value < 1:
            errors["category_id"] = "Must be a positive whole number"
        else:
            clean["category_id"] = value

    if "product_name" in data:
        value = clean_str(data["product_name"])
        if not value or len(value) > 150:
            errors["product_name"] = "Must be between 1 and 150 characters"
        else:
            clean["product_name"] = value

    if "sku" in data:
        value = clean_str(data["sku"]).upper()
        if not value or len(value) > 50 or " " in value:
            errors["sku"] = "Must be 1 to 50 characters without spaces"
        else:
            clean["sku"] = value

    if "description" in data:
        value = data["description"]
        if value is None:
            clean["description"] = None
        elif isinstance(value, str) and len(value) <= 5000:
            clean["description"] = value.strip() or None
        else:
            errors["description"] = "Must be text of at most 5000 characters, or null"

    if "difficulty_level" in data:
        value = clean_str(data["difficulty_level"]).lower()
        if value not in DIFFICULTY_LEVELS:
            errors["difficulty_level"] = "Must be one of: " + ", ".join(
                DIFFICULTY_LEVELS
            )
        else:
            clean["difficulty_level"] = value

    if "estimated_duration_hours" in data:
        value = parse_int(data["estimated_duration_hours"])
        if value is None or not 1 <= value <= 32767:
            errors["estimated_duration_hours"] = (
                "Must be a whole number between 1 and 32767"
            )
        else:
            clean["estimated_duration_hours"] = value

    if "price_idr" in data:
        value = parse_decimal(data["price_idr"])
        if value is None or value < 0 or value > MAX_PRICE:
            errors["price_idr"] = (
                "Must be a number from 0 to 9999999999.99 with at most 2 decimals"
            )
        else:
            clean["price_idr"] = value

    if "is_active" in data:
        if isinstance(data["is_active"], bool):
            clean["is_active"] = data["is_active"]
        else:
            errors["is_active"] = "Must be true or false"

    if partial and not clean and not errors:
        errors["body"] = "Provide at least one field to update"

    return clean, errors


CATEGORY_FIELDS = ("category_name", "description")


def validate_category(data, partial=False):
    """Validate a category payload and return (clean_data, errors).

    partial=False (POST): category_name is required.
    partial=True  (PUT):  only the fields that are present are validated.
    """
    clean, errors = {}, {}

    for field in data:
        if field not in CATEGORY_FIELDS:
            errors[field] = "Unknown field"

    if not partial and "category_name" not in data:
        errors["category_name"] = "This field is required"

    if "category_name" in data:
        value = clean_str(data["category_name"])
        if not value or len(value) > 100:
            errors["category_name"] = "Must be between 1 and 100 characters"
        else:
            clean["category_name"] = value

    if "description" in data:
        value = data["description"]
        if value is None:
            clean["description"] = None
        elif isinstance(value, str) and len(value) <= 5000:
            clean["description"] = value.strip() or None
        else:
            errors["description"] = "Must be text of at most 5000 characters, or null"

    if partial and not clean and not errors:
        errors["body"] = "Provide at least one field to update"

    return clean, errors


USER_FIELDS = ("username", "email", "password", "full_name", "phone_number")
USER_REQUIRED = ("username", "email", "password")


def is_valid_email(value):
    """Very small email check: one '@', text before it, and a dot inside the domain."""
    local, separator, domain = value.partition("@")
    return (
        separator == "@"
        and bool(local)
        and "@" not in domain
        and " " not in value
        and "." in domain
        and not domain.startswith(".")
        and not domain.endswith(".")
    )


def validate_user(data):
    """Validate a registration payload and return (clean_data, errors).

    Unknown fields are rejected, so nobody can set their own role while registering.
    """
    clean, errors = {}, {}

    for field in data:
        if field not in USER_FIELDS:
            errors[field] = "Unknown field"

    for field in USER_REQUIRED:
        if field not in data:
            errors[field] = "This field is required"

    if "username" in data:
        value = clean_str(data["username"]).lower()
        allowed = value.isascii() and all(
            char.isalnum() or char in "_.-" for char in value
        )
        if not 3 <= len(value) <= 50 or not allowed:
            errors["username"] = (
                "Must be 3 to 50 characters: letters, numbers, underscore, dot, or hyphen"
            )
        else:
            clean["username"] = value

    if "email" in data:
        value = clean_str(data["email"]).lower()
        if len(value) > 255 or not is_valid_email(value):
            errors["email"] = "Must be a valid email address"
        else:
            clean["email"] = value

    if "password" in data:
        value = data["password"]
        if not isinstance(value, str) or not 8 <= len(value) <= 128:
            errors["password"] = "Must be 8 to 128 characters"
        else:
            clean["password"] = value

    if "full_name" in data:
        value = clean_str(data["full_name"])
        if not value or len(value) > 100:
            errors["full_name"] = "Must be between 1 and 100 characters"
        else:
            clean["full_name"] = value

    if "phone_number" in data:
        value = data["phone_number"]
        if value is None:
            clean["phone_number"] = None
        else:
            text = clean_str(value)
            if not 6 <= len(text) <= 20 or not all(
                char.isdigit() or char in "+-() " for char in text
            ):
                errors["phone_number"] = (
                    "Must be 6 to 20 characters: digits, +, -, (, ) or spaces"
                )
            else:
                clean["phone_number"] = text

    return clean, errors
