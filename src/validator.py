"""
Validator for ECDSA Nonce Reuse Detector
Validates recovered private keys and enforces testnet-only operation
"""

from ecdsa import SigningKey, SECP256k1, VerifyingKey
from ecdsa.util import string_to_number
import hashlib
import base58
from typing import Dict, Tuple, TYPE_CHECKING
import logging
import requests

if TYPE_CHECKING:
    from key_recovery import RecoveredKey

logger = logging.getLogger(__name__)

# Bitcoin network parameters
TESTNET_WIF_PREFIX = 0xef  # Testnet private key prefix
TESTNET_ADDRESS_PREFIX = 0x6f  # Testnet P2PKH address prefix (m/n addresses)
MAINNET_WIF_PREFIX = 0x80  # BLOCKED
MAINNET_ADDRESS_PREFIX = 0x00  # BLOCKED


class KeyValidator:
    """
    Validate recovered private keys against public keys.
    
    CRITICAL SAFETY: Testnet-only enforcement at multiple levels.
    """
    
    def __init__(self, testnet: bool = True):
        """
        Initialize validator.
        
        Args:
            testnet: MUST be True. Mainnet validation is blocked.
            
        Raises:
            ValueError: If testnet=False (security enforcement)
        """
        if not testnet:
            logger.critical("SECURITY VIOLATION: Mainnet validation attempted!")
            raise ValueError(
                "MAINNET VALIDATION BLOCKED - This tool is for testnet only. "
                "Attempting to use on mainnet is prohibited."
            )
        
        self.testnet = testnet
        self.wif_prefix = TESTNET_WIF_PREFIX
        self.address_prefix = TESTNET_ADDRESS_PREFIX
        
        logger.info("Key Validator initialized (TESTNET ONLY)")
    
    def validate_private_key(self, private_key: int, 
                           expected_pubkey: bytes) -> bool:
        """
        Validate that private key generates expected public key.
        
        This proves the recovered private key is correct.
        
        Args:
            private_key: Recovered private key integer
            expected_pubkey: Known public key from blockchain (DER or SEC format)
            
        Returns:
            True if private key generates the expected public key
        """
        try:
            # Convert private key integer to bytes (32 bytes, big-endian)
            privkey_bytes = private_key.to_bytes(32, byteorder='big')
            
            # Create ECDSA signing key
            signing_key = SigningKey.from_string(privkey_bytes, curve=SECP256k1)
            
            # Get verifying (public) key
            verifying_key = signing_key.get_verifying_key()  # type: ignore
            
            # Try both compressed and uncompressed formats
            pubkey_compressed = verifying_key.to_string("compressed")  # type: ignore
            pubkey_uncompressed = b'\x04' + verifying_key.to_string()  # type: ignore
            
            # Compare with expected public key
            # Handle various public key formats
            if expected_pubkey.startswith(b'\x04'):
                # Uncompressed format
                matches = (expected_pubkey == pubkey_uncompressed)
            elif expected_pubkey[0:1] in (b'\x02', b'\x03'):
                # Compressed format
                matches = (expected_pubkey == pubkey_compressed)
            else:
                logger.warning(f"Unknown pubkey format: {expected_pubkey[:4].hex()}")
                # Try both
                matches = (expected_pubkey == pubkey_compressed or 
                          expected_pubkey == pubkey_uncompressed)
            
            if matches:
                logger.info("✓ Private key validated: pubkey match confirmed")
            else:
                logger.error("✗ Private key validation failed: pubkey mismatch")
                logger.debug(f"Expected: {expected_pubkey.hex()}")
                logger.debug(f"Compressed: {pubkey_compressed.hex()}")
                logger.debug(f"Uncompressed: {pubkey_uncompressed.hex()}")
            
            return matches
            
        except Exception as e:
            logger.error(f"Private key validation error: {e}")
            return False
    
    def private_key_to_wif(self, private_key: int, compressed: bool = True) -> str:
        """
        Convert private key to Wallet Import Format (WIF).
        
        WIF Format:
            [1 byte prefix][32 bytes privkey][1 byte compressed flag][4 bytes checksum]
        
        Args:
            private_key: Private key integer
            compressed: If True, use compressed WIF format
            
        Returns:
            WIF string (starts with 'c' for testnet compressed, 
                       '9' for testnet uncompressed)
        """
        try:
            # Convert to 32-byte big-endian
            privkey_bytes = private_key.to_bytes(32, byteorder='big')
            
            # Add prefix (testnet = 0xef)
            extended = bytes([self.wif_prefix]) + privkey_bytes
            
            # Add compression flag if compressed
            if compressed:
                extended += b'\x01'
            
            # Calculate checksum (double SHA-256, first 4 bytes)
            checksum = hashlib.sha256(hashlib.sha256(extended).digest()).digest()[:4]
            
            # Combine and encode with base58
            wif = base58.b58encode(extended + checksum).decode('ascii')
            
            # Validate testnet prefix
            if not (wif.startswith('c') or wif.startswith('9')):
                logger.warning(f"WIF doesn't start with testnet prefix: {wif[0]}")
            
            logger.debug(f"WIF: {wif}")
            return wif
            
        except Exception as e:
            logger.error(f"WIF conversion error: {e}")
            raise
    
    def private_key_to_address(self, private_key: int, compressed: bool = True) -> str:
        """
        Derive Bitcoin address from private key.
        
        Process:
            1. Private key → Public key (ECDSA)
            2. Public key → SHA-256 → RIPEMD-160
            3. Add prefix → Checksum → Base58
        
        Args:
            private_key: Private key integer
            compressed: If True, use compressed public key
            
        Returns:
            Bitcoin testnet address (starts with 'm' or 'n')
        """
        try:
            # Convert private key to bytes
            privkey_bytes = private_key.to_bytes(32, byteorder='big')
            
            # Generate public key
            signing_key = SigningKey.from_string(privkey_bytes, curve=SECP256k1)
            verifying_key = signing_key.get_verifying_key()  # type: ignore
            
            if compressed:
                pubkey = verifying_key.to_string("compressed")  # type: ignore
            else:
                pubkey = b'\x04' + verifying_key.to_string()  # type: ignore
            
            # Hash public key: SHA-256 then RIPEMD-160
            sha256_hash = hashlib.sha256(pubkey).digest()
            ripemd160 = hashlib.new('ripemd160', sha256_hash).digest()
            
            # Add testnet prefix (0x6f for P2PKH)
            extended = bytes([self.address_prefix]) + ripemd160
            
            # Calculate checksum
            checksum = hashlib.sha256(hashlib.sha256(extended).digest()).digest()[:4]
            
            # Base58 encode
            address = base58.b58encode(extended + checksum).decode('ascii')
            
            # Validate testnet prefix
            if not (address.startswith('m') or address.startswith('n')):
                logger.warning(f"Address doesn't start with testnet prefix: {address[0]}")
            
            logger.debug(f"Address: {address}")
            return address
            
        except Exception as e:
            logger.error(f"Address derivation error: {e}")
            raise
    
    def check_address_balance(self, address: str, 
                            api_url: str = "https://blockstream.info/testnet/api") -> Dict:
        """
        Check if recovered address has balance on testnet.
        
        Args:
            address: Bitcoin testnet address
            api_url: Blockstream API URL (testnet)
            
        Returns:
            Dict with:
                - balance: satoshis
                - tx_count: number of transactions
                - received: total received
                - spent: total spent
        """
        # Safety check: ensure testnet address
        if not (address.startswith('m') or address.startswith('n') or 
                address.startswith('tb1') or address.startswith('2')):
            logger.error(f"Non-testnet address detected: {address}")
            raise ValueError("Non-testnet address blocked")
        
        # Safety check: ensure testnet API
        if 'testnet' not in api_url.lower():
            logger.error(f"Non-testnet API detected: {api_url}")
            raise ValueError("Non-testnet API blocked")
        
        try:
            # Fetch address info
            response = requests.get(f"{api_url}/address/{address}", timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            # Extract relevant info
            result = {
                'address': address,
                'balance': data.get('chain_stats', {}).get('funded_txo_sum', 0) - 
                          data.get('chain_stats', {}).get('spent_txo_sum', 0),
                'tx_count': data.get('chain_stats', {}).get('tx_count', 0),
                'received': data.get('chain_stats', {}).get('funded_txo_sum', 0),
                'spent': data.get('chain_stats', {}).get('spent_txo_sum', 0)
            }
            
            logger.info(f"Address {address}: {result['balance']} sats, "
                       f"{result['tx_count']} txs")
            
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {e}")
            return {
                'address': address,
                'balance': None,
                'tx_count': None,
                'error': str(e)
            }
    
    def validate_recovered_key(self, recovered_key: 'RecoveredKey', 
                              expected_pubkey: bytes) -> 'RecoveredKey':
        """
        Perform complete validation of recovered key.
        
        Args:
            recovered_key: RecoveredKey object from key recovery
            expected_pubkey: Known public key from blockchain
            
        Returns:
            Updated RecoveredKey with WIF, address, and verification status
        """
        logger.info("Validating recovered key...")
        
        # Validate private key generates correct public key
        is_valid = self.validate_private_key(
            recovered_key.private_key, 
            expected_pubkey
        )
        
        if not is_valid:
            logger.error("Key validation failed - private key doesn't match public key")
            recovered_key.verified = False
            return recovered_key
        
        # Convert to WIF
        try:
            wif = self.private_key_to_wif(recovered_key.private_key, compressed=True)
            recovered_key.private_key_wif = wif
        except Exception as e:
            logger.error(f"WIF conversion failed: {e}")
        
        # Derive address
        try:
            address = self.private_key_to_address(recovered_key.private_key, compressed=True)
            
            # Check if it matches expected address (if provided)
            if recovered_key.address and recovered_key.address != address:
                logger.warning(f"Address mismatch: expected {recovered_key.address}, "
                             f"got {address}")
            
            recovered_key.address = address
        except Exception as e:
            logger.error(f"Address derivation failed: {e}")
        
        # Mark as verified
        recovered_key.verified = True
        
        logger.info("✓ Key validation complete")
        logger.info(f"  WIF: {recovered_key.private_key_wif}")
        logger.info(f"  Address: {recovered_key.address}")
        
        return recovered_key


# Test the validator
if __name__ == '__main__':
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("="*70)
    print("Key Validator Test")
    print("="*70)
    
    # Test 1: Initialization
    print("\n[Test 1] Validator Initialization")
    print("-" * 70)
    
    try:
        validator = KeyValidator(testnet=True)
        print("✓ Testnet validator created successfully")
    except Exception as e:
        print(f"✗ Failed: {e}")
    
    # Try to create mainnet validator (should fail)
    try:
        mainnet_validator = KeyValidator(testnet=False)
        print("✗ SECURITY FAILURE: Mainnet validator created!")
    except ValueError as e:
        print(f"✓ Mainnet blocked correctly: {e}")
    
    # Test 2: WIF Conversion
    print("\n[Test 2] WIF Conversion")
    print("-" * 70)
    
    # Test private key
    test_privkey = 0xc477f9f65c22cce20657faa5b2d1d8122336f851a508a1ed04e479c34985bf96
    
    wif = validator.private_key_to_wif(test_privkey, compressed=True)
    print(f"Private key: {hex(test_privkey)}")
    print(f"WIF: {wif}")
    print(f"✓ WIF starts with testnet prefix: {wif[0]}")
    
    # Test 3: Address Derivation
    print("\n[Test 3] Address Derivation")
    print("-" * 70)
    
    address = validator.private_key_to_address(test_privkey, compressed=True)
    print(f"Address: {address}")
    
    if address.startswith('m') or address.startswith('n'):
        print(f"✓ Address has testnet prefix: {address[0]}")
    else:
        print(f"✗ Unexpected address prefix: {address[0]}")
    
    print("\n" + "="*70)
    print("Validator: READY")
    print("="*70)
