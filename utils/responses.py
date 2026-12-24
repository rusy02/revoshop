"""Small helpers for building consistent JSON responses."""

from flask import jsonify, request


def get_json_object():
    """Return the request body as a dict, or None if it is missing or not a JSON object."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


def bad_body_error():
    """400 response for a missing or malformed JSON body."""
    return jsonify({"error": "Request body must be a JSON object"}), 400


def validation_error(errors):
    """400 response that lists every invalid field."""
    return jsonify({"error": "Validation failed", "errors": errors}), 400
