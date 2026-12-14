"""Hybrid AES-256-GCM + RSA-2048 (OAEP SHA-256) cryptography utilities.

Used to protect sensitive LP portfolio/report inputs and outputs before
uploading to decentralized storage (IPFS) and retrieving them via RBAC.
"""

from __future__ import annotations

import base64
import json
import os
from typing import Any

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def generate_rsa_keypair(key_size: int = 2048) -> tuple[bytes, bytes]:
    """Generate a PEM-encoded RSA private/public keypair."""
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=key_size)
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return private_pem, public_pem


def encrypt_aes_gcm(plaintext: bytes, aes_key: bytes | None = None) -> tuple[bytes, bytes, bytes]:
    """Encrypt raw bytes using AES-256-GCM. Returns (aes_key, nonce, ciphertext)."""
    key = aes_key if aes_key is not None else AESGCM.generate_key(bit_length=256)
    nonce = os.urandom(12)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, None)
    return key, nonce, ciphertext


def decrypt_aes_gcm(ciphertext: bytes, aes_key: bytes, nonce: bytes) -> bytes:
    """Decrypt AES-256-GCM ciphertext back to plaintext bytes."""
    return AESGCM(aes_key).decrypt(nonce, ciphertext, None)


def encrypt_key_rsa(aes_key: bytes, public_pem: bytes) -> bytes:
    """Wrap an AES session key using RSA-OAEP (SHA-256)."""
    public_key = serialization.load_pem_public_key(public_pem)
    return public_key.encrypt(
        aes_key,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )


def decrypt_key_rsa(encrypted_key: bytes, private_pem: bytes) -> bytes:
    """Unwrap an RSA-OAEP encrypted AES key using the RSA private key."""
    private_key = serialization.load_pem_private_key(private_pem, password=None)
    return private_key.decrypt(
        encrypted_key,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )


def encrypt_payload_hybrid(
    raw_bytes: bytes,
    public_pem: bytes,
    filename: str = "payload.bin",
    content_type: str = "application/octet-stream",
) -> bytes:
    """Encrypt arbitrary bytes with a fresh AES-256-GCM key wrapped by RSA-2048.

    Returns a UTF-8 JSON envelope suitable for storing directly on IPFS.
    """
    aes_key, nonce, ciphertext = encrypt_aes_gcm(raw_bytes)
    wrapped_key = encrypt_key_rsa(aes_key, public_pem)
    envelope: dict[str, Any] = {
        "scheme": "AES-256-GCM+RSA-2048-OAEP",
        "filename": filename,
        "content_type": content_type,
        "nonce_b64": base64.b64encode(nonce).decode("ascii"),
        "wrapped_key_b64": base64.b64encode(wrapped_key).decode("ascii"),
        "ciphertext_b64": base64.b64encode(ciphertext).decode("ascii"),
    }
    return json.dumps(envelope, indent=2).encode("utf-8")


def decrypt_payload_hybrid(envelope_bytes: bytes, private_pem: bytes) -> tuple[bytes, dict[str, str]]:
    """Decrypt a hybrid AES-256-GCM+RSA-2048 envelope back to original bytes."""
    envelope = json.loads(envelope_bytes.decode("utf-8"))
    nonce = base64.b64decode(envelope["nonce_b64"])
    wrapped_key = base64.b64decode(envelope["wrapped_key_b64"])
    ciphertext = base64.b64decode(envelope["ciphertext_b64"])

    aes_key = decrypt_key_rsa(wrapped_key, private_pem)
    plaintext = decrypt_aes_gcm(ciphertext, aes_key, nonce)
    meta = {
        "scheme": str(envelope.get("scheme", "")),
        "filename": str(envelope.get("filename", "")),
        "content_type": str(envelope.get("content_type", "")),
    }
    return plaintext, meta
