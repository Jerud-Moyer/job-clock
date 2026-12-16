"""
Authentication for job-clock, backed by the JM-Dev auth API.

Flow ("backend-for-frontend"):
  1. The SPA posts { email, password } to POST /api/auth/login (this app).
  2. We forward them server-to-server to the auth API (token mode) and get a JWT back.
  3. We verify the JWT locally with the shared APP_SECRET, check the email against
     ALLOWED_EMAILS, and store the token in our own first-party httpOnly cookie.
  4. Every other /api route requires that cookie (see require_auth).

Why the allowlist: the auth API's signup is open, and its tokens aren't scoped to an
app, so a valid signature alone is not enough to let someone into your billing data.

Settings (.env / Heroku config vars):
  AUTH_API_URL    e.g. https://your-api.herokuapp.com/api/v1/auth
  APP_SECRET      the same secret the auth API signs tokens with
  ALLOWED_EMAILS  comma-separated emails that may use this app
  AUTH_CLIENT     user table prefix in the auth API (default: job_clock -> job_clock_users)
"""
import os
from datetime import datetime, timezone
from urllib.parse import urlparse

import jwt
import requests
from flask import Blueprint, g, jsonify, request

SESSION_COOKIE = 'jc_session'

auth_controller = Blueprint('auth_controller', __name__)

# Endpoints reachable without a session.
PUBLIC_ENDPOINTS = {'api.auth_controller.login', 'api.auth_controller.logout', 'api.auth_controller.me'}


def _config():
    return {
        'api_url': os.getenv('AUTH_API_URL', '').rstrip('/'),
        'secret': os.getenv('APP_SECRET', ''),
        'allowed': {e.strip().lower() for e in os.getenv('ALLOWED_EMAILS', '').split(',') if e.strip()},
        'client': os.getenv('AUTH_CLIENT', 'job_clock'),
    }


def _misconfigured(cfg):
    missing = [name for name, key in
               (('AUTH_API_URL', 'api_url'), ('APP_SECRET', 'secret'), ('ALLOWED_EMAILS', 'allowed'))
               if not cfg[key]]
    return f"Auth is not configured; missing: {', '.join(missing)}" if missing else None


def verify_token(token, cfg=None):
    """Return (user_dict, exp_datetime) for a valid, allowed token; otherwise None."""
    cfg = cfg or _config()
    if not token or not cfg['secret']:
        return None
    try:
        claims = jwt.decode(token, cfg['secret'], algorithms=['HS256'], options={'require': ['exp']})
    except jwt.PyJWTError:
        return None

    user = claims.get('payload') or {}
    email = (user.get('email') or '').lower()
    if not email or email not in cfg['allowed']:
        return None

    exp = datetime.fromtimestamp(claims['exp'], tz=timezone.utc)
    return {'id': user.get('id'), 'email': email, 'first_name': user.get('firstName')}, exp


def _set_session_cookie(response, token, expires):
    response.set_cookie(
        SESSION_COOKIE,
        token,
        expires=expires,
        httponly=True,
        # Secure whenever we're served over https (Heroku, via ProxyFix); plain http on localhost still works.
        secure=request.is_secure,
        samesite='Lax',
        path='/',
    )


def _same_origin():
    """Reject cross-site state-changing requests (defense in depth on top of SameSite=Lax)."""
    origin = request.headers.get('Origin') or request.headers.get('Referer')
    if not origin:
        return True  # non-browser clients / same-origin requests that omit it
    return urlparse(origin).netloc == request.host


def require_auth():
    """before_request hook for the /api blueprint."""
    if request.method in ('POST', 'PUT', 'PATCH', 'DELETE') and not _same_origin():
        return jsonify({'error': 'Cross-site request blocked.'}), 403

    if request.endpoint in PUBLIC_ENDPOINTS:
        return None

    result = verify_token(request.cookies.get(SESSION_COOKIE))
    if result is None:
        return jsonify({'error': 'Not logged in.', 'auth_required': True}), 401
    g.user = result[0]
    return None


@auth_controller.route('/login', methods=['POST'])
def login():
    cfg = _config()
    problem = _misconfigured(cfg)
    if problem:
        return jsonify({'error': problem}), 500

    data = request.get_json(silent=True) or {}
    email = (data.get('email') or '').strip()
    password = data.get('password') or ''
    if not email or not password:
        return jsonify({'error': 'Email and password are required.'}), 400

    # Check the allowlist before bothering the auth API.
    if email.lower() not in cfg['allowed']:
        return jsonify({'error': 'Invalid email or password.'}), 401

    try:
        res = requests.post(
            f"{cfg['api_url']}/login",
            json={'email': email, 'password': password, 'client': cfg['client'], 'cookiePlease': False},
            timeout=30,  # the auth API may be waking from sleep
        )
    except requests.RequestException:
        return jsonify({'error': 'Could not reach the auth service. Try again in a moment.'}), 502

    # The auth API answers bad credentials with a 500, so any non-200 means "no".
    if res.status_code != 200:
        return jsonify({'error': 'Invalid email or password.'}), 401

    try:
        token = res.json().get('token')
    except ValueError:
        token = None

    result = verify_token(token, cfg)
    if result is None:
        return jsonify({'error': 'Login failed: the auth service returned a token this app cannot verify.'}), 401

    user, exp = result
    response = jsonify({'user': user, 'expires_at': exp.isoformat()})
    _set_session_cookie(response, token, exp)
    return response, 200


@auth_controller.route('/logout', methods=['POST'])
def logout():
    response = jsonify({'message': 'Logged out.'})
    response.delete_cookie(SESSION_COOKIE, path='/', samesite='Lax')
    return response, 200


@auth_controller.route('/me', methods=['GET'])
def me():
    """Who am I? 200 with the user, or 200 with user: null (so the SPA can check quietly)."""
    result = verify_token(request.cookies.get(SESSION_COOKIE))
    if result is None:
        return jsonify({'user': None}), 200
    user, exp = result
    return jsonify({'user': user, 'expires_at': exp.isoformat()}), 200
