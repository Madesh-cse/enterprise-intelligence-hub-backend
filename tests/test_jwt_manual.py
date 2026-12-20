from jose import JWTError
from app.core.jwt import verify_access_token

try:
    verify_access_token("invalid.token.value")
    print("ERROR: Invalid token accepted")

except JWTError:
    print("Invalid token rejected successfully")