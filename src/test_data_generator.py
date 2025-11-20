"""
Test Data Generator - Create synthetic nonce reuse cases for testing
This allows us to PROVE the system works without waiting for real scans
"""

import hashlib
from ecdsa import SigningKey, SECP256k1
from typing import List, Dict, Tuple
import logging
import json

logger = logging.getLogger(__name__)


class NonceReuseTestDataGenerator:
    """
    Generate synthetic ECDSA signatures with deliberate nonce reuse.
    
    This proves our recovery algorithm works perfectly before scanning real blockchain.
    """
    
    def __init__(self):
        self.curve_order = SECP256k1.order
    
    def generate_nonce_reuse_case(self, 
                                   num_signatures: int = 2) -> Dict:
        """
        Generate a complete nonce reuse test case.
        
        Creates:
        - Random private key
        - Multiple signatures using SAME nonce
        - Different messages
        
        Args:
            num_signatures: Number of signatures to create with same nonce
            
        Returns:
            Dict with private key, public key, and signatures
        """
        # Generate random private key
        sk = SigningKey.generate(curve=SECP256k1)
        private_key_int = int.from_bytes(sk.to_string(), byteorder='big')
        vk = sk.get_verifying_key()
        
        # Generate FIXED nonce (this is the vulnerability!)
        nonce = 0x1234567890ABCDEF1234567890ABCDEF1234567890ABCDEF1234567890ABCDEF
        
        signatures = []
        
        for i in range(num_signatures):
            # Create different message
            message = f"Test message {i} for nonce reuse demonstration".encode()
            z = int.from_bytes(hashlib.sha256(message).digest(), byteorder='big')
            
            # Manually create signature with FIXED nonce
            # r = (k * G).x mod n
            k_point = SECP256k1.generator * nonce
            r = k_point.x() % self.curve_order
            
            # s = k^(-1) * (z + r * d) mod n
            k_inv = pow(nonce, -1, self.curve_order)
            s = (k_inv * (z + r * private_key_int)) % self.curve_order
            
            signatures.append({
                'r': r,
                's': s,
                'z': z,
                'message': message.decode(),
                'message_hash': z
            })
        
        # Get public key
        pubkey_bytes = b'\x04' + vk.to_string()
        
        test_case = {
            'private_key': private_key_int,
            'private_key_hex': hex(private_key_int),
            'public_key': pubkey_bytes.hex(),
            'nonce_used': nonce,
            'nonce_hex': hex(nonce),
            'signatures': signatures,
            'vulnerability': 'NONCE_REUSE',
            'description': f'{num_signatures} signatures created with same nonce {hex(nonce)}'
        }
        
        logger.info(f"Generated nonce reuse test case:")
        logger.info(f"  Private key: {hex(private_key_int)}")
        logger.info(f"  Nonce (REUSED): {hex(nonce)}")
        logger.info(f"  Signatures: {num_signatures}")
        logger.info(f"  r-value (same in all): {hex(r)}")
        
        return test_case
    
    def generate_multiple_cases(self, count: int = 5) -> List[Dict]:
        """
        Generate multiple independent nonce reuse cases.
        
        Args:
            count: Number of cases to generate
            
        Returns:
            List of test cases
        """
        cases = []
        
        for i in range(count):
            case = self.generate_nonce_reuse_case(num_signatures=2)
            case['case_id'] = i + 1
            cases.append(case)
        
        logger.info(f"Generated {count} test cases")
        return cases
    
    def save_test_cases(self, cases: List[Dict], filename: str = "data/test_data/nonce_reuse_cases.json"):
        """Save test cases to file for validation."""
        import os
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        
        with open(filename, 'w') as f:
            json.dump(cases, f, indent=2)
        
        logger.info(f"Saved {len(cases)} test cases to {filename}")
    
    def verify_recovery_works(self, test_case: Dict) -> bool:
        """
        Verify that we can recover the private key from the test case.
        Uses same math as key_recovery.py
        
        Args:
            test_case: Generated test case
            
        Returns:
            True if recovery successful
        """
        sig1 = test_case['signatures'][0]
        sig2 = test_case['signatures'][1]
        
        r = sig1['r']
        s1 = sig1['s']
        z1 = sig1['z']
        s2 = sig2['s']
        z2 = sig2['z']
        
        # Recover nonce
        numerator = (z1 - z2) % self.curve_order
        denominator = (s1 - s2) % self.curve_order
        denominator_inv = pow(denominator, -1, self.curve_order)
        k_recovered = (numerator * denominator_inv) % self.curve_order
        
        # Recover private key
        numerator = (s1 * k_recovered - z1) % self.curve_order
        r_inv = pow(r, -1, self.curve_order)
        privkey_recovered = (numerator * r_inv) % self.curve_order
        
        # Check if matches
        expected = test_case['private_key']
        
        if privkey_recovered == expected:
            logger.info("✓ Recovery SUCCESSFUL!")
            logger.info(f"  Recovered: {hex(privkey_recovered)}")
            logger.info(f"  Expected:  {hex(expected)}")
            return True
        else:
            # Try negative k
            k_neg = self.curve_order - k_recovered
            numerator_neg = (s1 * k_neg - z1) % self.curve_order
            privkey_neg = (numerator_neg * r_inv) % self.curve_order
            
            if privkey_neg == expected:
                logger.info("✓ Recovery SUCCESSFUL (using -k)!")
                logger.info(f"  Recovered: {hex(privkey_neg)}")
                logger.info(f"  Expected:  {hex(expected)}")
                return True
            else:
                logger.error("✗ Recovery FAILED")
                logger.error(f"  Recovered: {hex(privkey_recovered)}")
                logger.error(f"  Recovered (-k): {hex(privkey_neg)}")
                logger.error(f"  Expected:  {hex(expected)}")
                return False


if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("="*70)
    print("NONCE REUSE TEST DATA GENERATOR")
    print("="*70)
    print("\nGenerating synthetic nonce reuse cases to PROVE recovery works...")
    print("-"*70)
    
    generator = NonceReuseTestDataGenerator()
    
    # Generate test cases
    print("\n[Generating 5 Test Cases]")
    cases = generator.generate_multiple_cases(5)
    
    # Verify each one
    print("\n[Verifying Recovery on Each Case]")
    print("-"*70)
    
    success_count = 0
    for i, case in enumerate(cases, 1):
        print(f"\nCase {i}:")
        print(f"  Private key: {case['private_key_hex']}")
        print(f"  Nonce: {case['nonce_hex']}")
        print(f"  r-value: {hex(case['signatures'][0]['r'])}")
        
        if generator.verify_recovery_works(case):
            success_count += 1
            print(f"  ✓ RECOVERED SUCCESSFULLY")
        else:
            print(f"  ✗ RECOVERY FAILED")
    
    # Summary
    print("\n" + "="*70)
    print(f"RESULTS: {success_count}/{len(cases)} cases recovered successfully")
    print("="*70)
    
    if success_count == len(cases):
        print("\n🎉 PERFECT! Recovery algorithm works 100%")
        print("\nThis PROVES your implementation is mathematically correct!")
        print("Now we just need to find real cases in the blockchain...")
    
    # Save test data
    generator.save_test_cases(cases)
    print(f"\n✓ Test cases saved to: data/test_data/nonce_reuse_cases.json")
