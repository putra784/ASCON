import os
from dotenv import load_dotenv
import os
from dotenv import load_dotenv

load_dotenv()

ASCON_KEY = bytes.fromhex(os.getenv("ASCON_KEY_HEX"))
SECRET_KEY = os.getenv("SECRET_KEY")

UPLOAD_FOLDER = "uploads"

SHARE_EXPIRY_MINUTES = 5

print("ASCON_KEY =", ASCON_KEY)
print("ASCON_KEY length =", len(ASCON_KEY))

load_dotenv()

ASCON_KEY = bytes.fromhex(os.getenv("ASCON_KEY_HEX"))
SECRET_KEY = os.getenv("SECRET_KEY")

UPLOAD_FOLDER = "uploads"

print("ASCON_KEY =", ASCON_KEY)
print("ASCON_KEY length =", len(ASCON_KEY))