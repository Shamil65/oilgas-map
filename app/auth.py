import hashlib
import hmac
import secrets

ROLES = {'viewer': 'Категория 1', 'editor': 'Категория 2', 'admin': 'Категория 3'}
HASH_ITERATIONS = 600_000


def password_hash(password, salt=None):
    salt = salt if salt is not None else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, HASH_ITERATIONS)
    return f'{salt.hex()}:{digest.hex()}'


def verify_password(password, stored_hash):
    salt_hex, _, _ = stored_hash.partition(':')
    return hmac.compare_digest(password_hash(password, bytes.fromhex(salt_hex)), stored_hash)
