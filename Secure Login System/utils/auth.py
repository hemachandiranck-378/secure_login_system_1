import bcrypt
import pyotp

def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    # Generate a salt and hash the password
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')

def check_password(password: str, hashed_password: str) -> bool:
    """Check a password against its bcrypt hash."""
    return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))

def generate_totp_secret() -> str:
    """Generate a new base32 secret for TOTP."""
    return pyotp.random_base32()

def get_totp_uri(username: str, secret: str) -> str:
    """Generate a provisioning URI for the authenticator app."""
    return pyotp.totp.TOTP(secret).provisioning_uri(
        name=username,
        issuer_name="SecureLoginApp"
    )

def verify_totp(secret: str, token: str) -> bool:
    """Verify a TOTP token against the secret."""
    totp = pyotp.TOTP(secret)
    return totp.verify(token)
