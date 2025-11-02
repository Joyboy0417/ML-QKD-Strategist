from cryptography.hazmat.primitives import hashes, hmac
from cryptography.hazmat.backends import default_backend
import sys
import logging
from typing import Optional

log = logging.getLogger(__name__)

def generate_hmac(key_hex: str, message: str) -> Optional[str]:
    """
    Generates an HMAC-SHA256 signature for a message.
    
    Args:
        key_hex: The final, secure key as a hexadecimal string.
        message: The message to sign.
    
    Returns:
        A hexadecimal string of the HMAC signature, or None on failure.
    """
    try:
        key_bytes = bytes.fromhex(key_hex)
        message_bytes = message.encode('utf-8')
        
        h = hmac.HMAC(key_bytes, hashes.SHA256(), backend=default_backend())
        h.update(message_bytes)
        signature = h.finalize()
        
        return signature.hex()
        
    except ValueError as e:
        log.error(f"HMAC generation failed: Invalid hex key. {e}")
        return None
    except Exception as e:
        log.error(f"An unexpected error occurred in HMAC generation: {e}")
        return None

if __name__ == '__main__':
    # A test to prove the module's truth
    logging.basicConfig(level=logging.INFO)
    log.info("--- Testing Auth Layer Module ---")
    test_key = "a1b2c3d4" * 8
    test_message = "This is a secret packet."
    
    signature = generate_hmac(test_key, test_message)
    
    if signature:
        log.info(f"HMAC: {signature}")
        log.info("Auth Layer test successful.")
    else:
        log.error("❌ Auth Layer test FAILED.")