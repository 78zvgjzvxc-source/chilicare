"""Lightweight admin auth: shared password -> signed, time-limited token."""
from functools import wraps

from flask import current_app, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="admin")


def make_token():
    return _serializer().dumps({"role": "admin"})


def verify_token(token):
    try:
        _serializer().loads(token, max_age=current_app.config["TOKEN_MAX_AGE"])
        return True
    except (BadSignature, SignatureExpired):
        return False


def require_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        token = header[7:] if header.startswith("Bearer ") else ""
        if not token or not verify_token(token):
            return jsonify({"error": "Unauthorized — admin login required."}), 401
        return fn(*args, **kwargs)

    return wrapper
