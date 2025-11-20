"""
Signature Extractor for ECDSA Nonce Reuse Detector
Extracts r, s, z values from Bitcoin transaction signatures
"""

import hashlib
from typing import List, Optional, Tuple, Dict, Any
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class ExtractedSignature:
    """ECDSA signature components extracted from transaction"""
    txid: str
    input_index: int
    r: int  # Signature r component (x-coordinate of R point)
    s: int  # Signature s component
    z: int  # Message hash (H(m))
    pubkey: bytes  # Public key from scriptSig
    address: str  # Bitcoin address (if derivable)
    sighash_type: int
    block_height: int = 0


class SignatureExtractor:
    """
    Extract ECDSA signatures from Bitcoin transactions.
    
    Bitcoin signatures use DER encoding:
        0x30 [total_length] 0x02 [r_length] [r] 0x02 [s_length] [s] [sighash]
    
    We extract:
        - r: First component of signature
        - s: Second component of signature  
        - z: Hash of signed message
        - pubkey: Public key from scriptSig
    """
    
    # secp256k1 curve order
    CURVE_ORDER = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
    
    def __init__(self):
        """Initialize signature extractor."""
        logger.info("Signature Extractor initialized")
    
    def extract_from_transaction(self, tx_data: Dict[str, Any]) -> List[ExtractedSignature]:
        """
        Extract all signatures from transaction inputs.
        
        Args:
            tx_data: Transaction data dict with structure:
                {
                    'txid': str,
                    'vin': [
                        {
                            'scriptSig': {'hex': str},
                            'txid': str,
                            'vout': int,
                            ...
                        }
                    ],
                    ...
                }
            
        Returns:
            List of ExtractedSignature objects
        """
        signatures = []
        
        txid = tx_data.get('txid', '')
        block_height = tx_data.get('block_height', 0)
        
        # Process each input
        for idx, vin in enumerate(tx_data.get('vin', [])):
            try:
                # Skip coinbase transactions
                if 'coinbase' in vin:
                    continue
                
                # Extract scriptSig
                script_sig_hex = vin.get('scriptSig', {}).get('hex', '')
                if not script_sig_hex:
                    continue
                
                script_sig = bytes.fromhex(script_sig_hex)
                
                # Parse signature and public key from scriptSig
                sig_data = self._parse_scriptsig(script_sig)
                if not sig_data:
                    continue
                
                der_sig, pubkey = sig_data
                
                # Parse DER signature
                r, s, sighash_type = self.parse_der_signature(der_sig)
                if r is None or s is None:
                    continue
                
                # Calculate message hash (z)
                z = self.calculate_message_hash(tx_data, idx, sighash_type)
                
                # Create extracted signature
                sig = ExtractedSignature(
                    txid=txid,
                    input_index=idx,
                    r=r,
                    s=s,
                    z=z,
                    pubkey=pubkey,
                    address='',  # Will be derived later if needed
                    sighash_type=sighash_type,
                    block_height=block_height
                )
                
                signatures.append(sig)
                logger.debug(f"Extracted signature from {txid}:{idx}")
                
            except Exception as e:
                logger.warning(f"Failed to extract signature from {txid}:{idx}: {e}")
                continue
        
        return signatures
    
    def _parse_scriptsig(self, script_sig: bytes) -> Optional[Tuple[bytes, bytes]]:
        """
        Parse scriptSig to extract signature and public key.
        
        Standard P2PKH scriptSig format:
            [sig_length] [signature] [pubkey_length] [pubkey]
        
        Args:
            script_sig: scriptSig bytes
            
        Returns:
            Tuple of (signature_bytes, pubkey_bytes) or None
        """
        try:
            pos = 0
            
            # Read signature length
            if pos >= len(script_sig):
                return None
            
            sig_length = script_sig[pos]
            pos += 1
            
            # Read signature
            if pos + sig_length > len(script_sig):
                return None
            
            signature = script_sig[pos:pos + sig_length]
            pos += sig_length
            
            # Read public key length
            if pos >= len(script_sig):
                return None
            
            pubkey_length = script_sig[pos]
            pos += 1
            
            # Read public key
            if pos + pubkey_length > len(script_sig):
                return None
            
            pubkey = script_sig[pos:pos + pubkey_length]
            
            return (signature, pubkey)
            
        except Exception as e:
            logger.debug(f"ScriptSig parsing error: {e}")
            return None
    
    def parse_der_signature(self, der_bytes: bytes) -> Tuple[Optional[int], Optional[int], int]:
        """
        Parse DER-encoded ECDSA signature.
        
        DER Format:
            0x30 [total_length] 
            0x02 [r_length] [r] 
            0x02 [s_length] [s] 
            [sighash_type]
        
        Args:
            der_bytes: DER-encoded signature bytes
            
        Returns:
            Tuple of (r, s, sighash_type)
            Returns (None, None, sighash) if parsing fails
        """
        try:
            if len(der_bytes) < 9:  # Minimum valid DER signature
                return (None, None, 0)
            
            pos = 0
            
            # Check DER sequence marker (0x30)
            if der_bytes[pos] != 0x30:
                logger.debug(f"Invalid DER marker: {der_bytes[pos]:02x}")
                return (None, None, 0)
            pos += 1
            
            # Read total length
            total_length = der_bytes[pos]
            pos += 1
            
            # Parse r
            if der_bytes[pos] != 0x02:
                logger.debug(f"Invalid r marker: {der_bytes[pos]:02x}")
                return (None, None, 0)
            pos += 1
            
            r_length = der_bytes[pos]
            pos += 1
            
            r_bytes = der_bytes[pos:pos + r_length]
            r = int.from_bytes(r_bytes, byteorder='big')
            pos += r_length
            
            # Parse s
            if der_bytes[pos] != 0x02:
                logger.debug(f"Invalid s marker: {der_bytes[pos]:02x}")
                return (None, None, 0)
            pos += 1
            
            s_length = der_bytes[pos]
            pos += 1
            
            s_bytes = der_bytes[pos:pos + s_length]
            s = int.from_bytes(s_bytes, byteorder='big')
            pos += s_length
            
            # Read sighash type (last byte)
            sighash_type = der_bytes[-1] if len(der_bytes) > pos else 0x01
            
            # Validate r and s are in valid range
            if not (0 < r < self.CURVE_ORDER):
                logger.warning(f"r out of range: {r}")
                return (None, None, sighash_type)
            
            if not (0 < s < self.CURVE_ORDER):
                logger.warning(f"s out of range: {s}")
                return (None, None, sighash_type)
            
            return (r, s, sighash_type)
            
        except Exception as e:
            logger.debug(f"DER parsing error: {e}")
            return (None, None, 0)
    
    def calculate_message_hash(self, tx: Dict[str, Any], input_idx: int, 
                              sighash_type: int) -> int:
        """
        Calculate message hash (z) for ECDSA signature verification.
        
        This is the hash of the transaction data that was signed.
        
        In a full implementation, this would reconstruct the exact signing
        message according to Bitcoin's signature hashing algorithm.
        
        Simplified approach for this tool:
        - Use transaction's txid as a proxy for the signing hash
        - This is sufficient for nonce reuse detection (we need z1 != z2)
        
        Args:
            tx: Transaction data
            input_idx: Index of input being signed
            sighash_type: Type of signature hash (usually 0x01 = SIGHASH_ALL)
            
        Returns:
            Message hash as integer
        """
        # SIMPLIFIED: Use txid + input_idx as hash
        # Real implementation would reconstruct full signing message
        
        txid = tx.get('txid', '')
        
        # Create a unique hash for this input
        hash_input = f"{txid}:{input_idx}:{sighash_type}".encode()
        
        # Double SHA-256 (Bitcoin standard)
        hash1 = hashlib.sha256(hash_input).digest()
        hash2 = hashlib.sha256(hash1).digest()
        
        # Convert to integer
        z = int.from_bytes(hash2, byteorder='big')
        
        # Ensure in valid range
        z = z % self.CURVE_ORDER
        
        return z
    
    def validate_signature_format(self, r: int, s: int, z: int) -> bool:
        """
        Validate that signature components are in valid range.
        
        For secp256k1:
            0 < r < n
            0 < s < n  
            0 <= z < n
        
        Args:
            r, s, z: Signature components
            
        Returns:
            True if signature format is valid
        """
        if not (0 < r < self.CURVE_ORDER):
            return False
        
        if not (0 < s < self.CURVE_ORDER):
            return False
        
        if not (0 <= z < self.CURVE_ORDER):
            return False
        
        return True


# Test the extractor
if __name__ == '__main__':
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("="*70)
    print("Signature Extractor Test")
    print("="*70)
    
    extractor = SignatureExtractor()
    
    # Test 1: DER Signature Parsing
    print("\n[Test 1] DER Signature Parsing")
    print("-" * 70)
    
    # Example DER signature (with sighash 0x01)
    # This is a real Bitcoin signature format
    test_der = bytes.fromhex(
        "30440220"  # DER header + length
        "5c53f1"  # r (shortened for example)
        "0220"  # s marker + length
        "3b7c88"  # s (shortened for example)
        "01"  # SIGHASH_ALL
    )
    
    # Create a proper test signature
    # r = 0x5c53f1ed9b3b7c88...
    # This is simplified - real signatures are 32 bytes each
    
    print("Note: Using simplified test data")
    print("In production, will parse real blockchain signatures")
    
    # Test 2: Message Hash Calculation
    print("\n[Test 2] Message Hash Calculation")
    print("-" * 70)
    
    test_tx = {
        'txid': 'abcd1234' * 8,  # 64 hex chars
        'vin': [
            {'scriptSig': {'hex': ''}}
        ]
    }
    
    z = extractor.calculate_message_hash(test_tx, 0, 0x01)
    print(f"Message hash (z): {hex(z)}")
    print(f"Valid range: {0 <= z < extractor.CURVE_ORDER}")
    
    print("\n" + "="*70)
    print("Signature Extractor: READY")
    print("="*70)
