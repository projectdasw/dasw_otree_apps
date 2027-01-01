import base64
import hashlib
import hmac
import json
import os
import time

SESSION_COOKIE_NAME = 'dasw_status_session'
SESSION_TTL_SECONDS = 12 * 60 * 60  # 12 hours


def get_configured_credentials():
    """Return (username, password) from environment variables."""
    username = os.environ.get('DASW_ADMIN_USERNAME', '').strip()
    password = os.environ.get('DASW_ADMIN_PASSWORD', '')
    return username, password


def is_auth_configured():
    username, password = get_configured_credentials()
    return bool(username and password)


def _get_signing_key():
    explicit_secret = os.environ.get('DASW_SESSION_SECRET', '')
    if explicit_secret:
        return explicit_secret.encode('utf-8')
    try:
        import settings as otree_settings
        base_secret = getattr(otree_settings, 'SECRET_KEY', 'dasw-fallback-secret')
    except Exception:
        base_secret = 'dasw-fallback-secret'
    _, password = get_configured_credentials()
    # Derive key from SECRET_KEY + password so changing password invalidates existing sessions
    material = f'{base_secret}:{password}'.encode('utf-8')
    return hashlib.sha256(material).digest()


def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b'=').decode('ascii')


def _b64d(text: str) -> bytes:
    padding = '=' * (-len(text) % 4)
    return base64.urlsafe_b64decode((text + padding).encode('ascii'))


def verify_credentials(username: str, password: str) -> bool:
    expected_user, expected_pass = get_configured_credentials()
    if not expected_user or not expected_pass:
        return False
    user_ok = hmac.compare_digest(str(username).strip().encode('utf-8'), expected_user.encode('utf-8'))
    pass_ok = hmac.compare_digest(str(password).encode('utf-8'), expected_pass.encode('utf-8'))
    return user_ok and pass_ok


def create_session_token(username: str) -> str:
    payload = {
        'u': username,
        'exp': int(time.time()) + SESSION_TTL_SECONDS,
    }
    payload_b64 = _b64e(json.dumps(payload, separators=(',', ':')).encode('utf-8'))
    sig = hmac.new(_get_signing_key(), payload_b64.encode('ascii'), hashlib.sha256).digest()
    return f'{payload_b64}.{_b64e(sig)}'


def get_authenticated_user(request):
    """Return authenticated username string if valid session cookie exists, else None."""
    if not is_auth_configured():
        return None
    token = request.cookies.get(SESSION_COOKIE_NAME, '')
    if not token or '.' not in token:
        return None
    payload_b64, sig_b64 = token.split('.', 1)
    expected_sig = _b64e(
        hmac.new(_get_signing_key(), payload_b64.encode('ascii'), hashlib.sha256).digest()
    )
    if not hmac.compare_digest(sig_b64, expected_sig):
        return None
    try:
        payload = json.loads(_b64d(payload_b64).decode('utf-8'))
    except Exception:
        return None
    exp = payload.get('exp', 0)
    if not isinstance(exp, (int, float)) or time.time() > exp:
        return None
    expected_user, _ = get_configured_credentials()
    user = str(payload.get('u', ''))
    if not hmac.compare_digest(user.encode('utf-8'), expected_user.encode('utf-8')):
        return None
    return user


def _is_https(request) -> bool:
    forwarded_proto = request.headers.get('x-forwarded-proto', '').lower()
    if forwarded_proto:
        return forwarded_proto.split(',')[0].strip() == 'https'
    return request.url.scheme == 'https'


def set_session_cookie(response, token: str, request):
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        samesite='lax',
        secure=_is_https(request),
        path='/',
    )


def clear_session_cookie(response):
    response.delete_cookie(key=SESSION_COOKIE_NAME, path='/')
