from dataclasses import dataclass

from . import aes_gcm, rsa_tools


@dataclass
class HybridPackage:
    encrypted_key: bytes
    nonce: bytes
    ciphertext: bytes
    tag: bytes


def encrypt(recipient_public_key, plaintext: bytes) -> tuple[HybridPackage, bytes]:
    session_key = aes_gcm.generate_key(256)
    nonce, ciphertext, tag = aes_gcm.encrypt(plaintext, session_key)
    encrypted_key = rsa_tools.oaep_encrypt(recipient_public_key, session_key)
    return HybridPackage(encrypted_key, nonce, ciphertext, tag), session_key


def decrypt(private_key, package: HybridPackage) -> tuple[bytes, bytes]:
    session_key = rsa_tools.oaep_decrypt(private_key, package.encrypted_key)
    plaintext = aes_gcm.decrypt(session_key, package.nonce, package.ciphertext, package.tag)
    return plaintext, session_key
