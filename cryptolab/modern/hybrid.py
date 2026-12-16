"""Hybrid encryption: AES-256-GCM for the data + RSA-OAEP to protect the AES key.

Sender (has the recipient's PUBLIC key):
  1. Generate a fresh random 256-bit AES key (the "session key").
  2. Encrypt the data with AES-GCM  -> nonce, ciphertext, tag.
  3. Encrypt the AES key with the recipient's RSA public key (OAEP) -> encrypted_key.
  4. Send {encrypted_key, nonce, ciphertext, tag}.

Recipient (has the PRIVATE key):
  5. Decrypt encrypted_key with the RSA private key -> AES key.
  6. Decrypt and verify the data with AES-GCM.

Why: RSA is slow and limited to ~190 bytes; AES is fast for any size. RSA
solves the key-distribution problem, AES does the bulk work.
"""

from dataclasses import dataclass

from . import aes_gcm, rsa_tools


@dataclass
class HybridPackage:
    encrypted_key: bytes
    nonce: bytes
    ciphertext: bytes
    tag: bytes


def encrypt(recipient_public_key, plaintext: bytes) -> tuple[HybridPackage, bytes]:
    """Return (package, session_key). session_key is returned ONLY so the demo can display it."""
    session_key = aes_gcm.generate_key(256)
    nonce, ciphertext, tag = aes_gcm.encrypt(plaintext, session_key)
    encrypted_key = rsa_tools.oaep_encrypt(recipient_public_key, session_key)
    return HybridPackage(encrypted_key, nonce, ciphertext, tag), session_key


def decrypt(private_key, package: HybridPackage) -> tuple[bytes, bytes]:
    """Return (plaintext, recovered_session_key). Raises ValueError on any failure."""
    session_key = rsa_tools.oaep_decrypt(private_key, package.encrypted_key)
    plaintext = aes_gcm.decrypt(session_key, package.nonce, package.ciphertext, package.tag)
    return plaintext, session_key
