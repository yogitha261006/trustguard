import os
import base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import logging

logger = logging.getLogger(__name__)

class PIIEncryption:
    def __init__(self, key: bytes = None):
        if key is None:
            key_b64 = os.environ.get('PII_ENCRYPTION_KEY')
            if key_b64:
                self.key = base64.b64decode(key_b64)
            else:
                logger.warning("No PII_ENCRYPTION_KEY found. Generating a random key for session.")
                self.key = AESGCM.generate_key(bit_length=256)
        else:
            self.key = key
        self.aesgcm = AESGCM(self.key)
    
    def encrypt(self, plaintext: str) -> str:
        if not plaintext:
            return plaintext
        nonce = os.urandom(12)
        ciphertext = self.aesgcm.encrypt(nonce, plaintext.encode('utf-8'), None)
        return base64.b64encode(nonce + ciphertext).decode('utf-8')
    
    def decrypt(self, ciphertext_b64: str) -> str:
        if not ciphertext_b64:
            return ciphertext_b64
        try:
            data = base64.b64decode(ciphertext_b64)
            nonce = data[:12]
            ciphertext = data[12:]
            return self.aesgcm.decrypt(nonce, ciphertext, None).decode('utf-8')
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            return "<DECRYPTION_ERROR>"
    
    def encrypt_dict_fields(self, data: dict, fields: set) -> dict:
        result = data.copy()
        for key in result:
            if key in fields and isinstance(result[key], str):
                result[key] = self.encrypt(result[key])
            elif isinstance(result[key], dict):
                result[key] = self.encrypt_dict_fields(result[key], fields)
        return result
