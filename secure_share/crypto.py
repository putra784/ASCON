import os
import ascon

ALGORITHM = "Ascon-128"

def encrypt_file(plaintext: bytes, key: bytes, associated_data: bytes) -> tuple[bytes, bytes]:
    nonce = os.urandom(16)
    ciphertext = ascon.encrypt(
        key=key,
        nonce=nonce,
        associateddata=associated_data,
        plaintext=plaintext,
        variant=ALGORITHM
    )
    return ciphertext, nonce


def decrypt_file(ciphertext: bytes, key: bytes, nonce: bytes, associated_data: bytes) -> bytes:
    try:
        plaintext = ascon.decrypt(
            key=key,
            nonce=nonce,
            associateddata=associated_data,
            ciphertext=ciphertext,
            variant=ALGORITHM
        )
        return plaintext
    except Exception:
        raise ValueError("Dekripsi gagal: Authentication tag tidak valid. File mungkin corrupt atau dimanipulasi.")