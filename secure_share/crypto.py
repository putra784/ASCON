import os
import ascon

ALGORITHM = "Ascon-128"
KEY_SIZE = 16
NONCE_SIZE = 16


def generate_key() -> bytes:
    """Membuat key ASCON-128 acak (16 byte) untuk sekali proses enkripsi."""
    return os.urandom(KEY_SIZE)


def encrypt_file(plaintext: bytes, key: bytes, associated_data: bytes) -> tuple[bytes, bytes]:
    nonce = os.urandom(NONCE_SIZE)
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
    except Exception:
        raise ValueError("Dekripsi gagal: Authentication tag tidak valid. File mungkin corrupt, key salah, atau dimanipulasi.")

    if plaintext is None:
        # Library ascon tidak melempar exception saat verifikasi tag gagal,
        # melainkan mengembalikan None. Harus dicek manual di sini.
        raise ValueError("Dekripsi gagal: Authentication tag tidak valid. File mungkin corrupt, key salah, atau dimanipulasi.")

    return plaintext


def pack_enc_file(original_name: str, nonce: bytes, ciphertext: bytes) -> bytes:
    """
    Menggabungkan nama file asli + nonce + ciphertext jadi satu file .enc
    yang self-contained, sehingga bisa didekripsi user lain hanya dengan
    key-nya (tanpa perlu akses ke database).

    Format: [2 byte panjang nama][nama file][16 byte nonce][ciphertext]
    """
    name_bytes = original_name.encode("utf-8")
    header = len(name_bytes).to_bytes(2, "big") + name_bytes + nonce
    return header + ciphertext


def unpack_enc_file(data: bytes) -> tuple[str, bytes, bytes]:
    """Membongkar file .enc menjadi (original_name, nonce, ciphertext)."""
    try:
        name_len = int.from_bytes(data[:2], "big")
        name = data[2:2 + name_len].decode("utf-8")
        nonce = data[2 + name_len:2 + name_len + NONCE_SIZE]
        ciphertext = data[2 + name_len + NONCE_SIZE:]
        if len(nonce) != NONCE_SIZE:
            raise ValueError
        return name, nonce, ciphertext
    except Exception:
        raise ValueError("Format file .enc tidak valid.")