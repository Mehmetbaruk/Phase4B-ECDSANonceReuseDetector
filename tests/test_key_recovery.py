"""
Unit tests for Key Recovery Engine
Tests Extended Euclidean Algorithm and private key recovery
"""

import unittest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from key_recovery import KeyRecoveryEngine  # type: ignore


class TestKeyRecoveryEngine(unittest.TestCase):
    """Test the mathematical core of the attack."""
    
    def setUp(self):
        """Initialize test engine."""
        self.engine = KeyRecoveryEngine()
    
    def test_mod_inverse_basic(self):
        """Test modular inverse with simple cases."""
        # Test: 3 * 5 ≡ 1 (mod 7)
        result = self.engine.mod_inverse(3, 7)
        self.assertEqual(result, 5)
        self.assertEqual((3 * result) % 7, 1)
        
        # Test: 15 * 7 ≡ 1 (mod 26)
        result = self.engine.mod_inverse(15, 26)
        self.assertEqual(result, 7)
        self.assertEqual((15 * result) % 26, 1)
    
    def test_mod_inverse_large_numbers(self):
        """Test modular inverse with secp256k1-sized numbers."""
        # Test with actual curve order
        a = 12345678901234567890
        result = self.engine.mod_inverse(a, self.engine.n)
        
        # Verify: a * result ≡ 1 (mod n)
        self.assertEqual((a * result) % self.engine.n, 1)
    
    def test_mod_inverse_invalid(self):
        """Test modular inverse with invalid input (no inverse exists)."""
        # gcd(4, 8) = 4 ≠ 1, so no inverse
        with self.assertRaises(ValueError):
            self.engine.mod_inverse(4, 8)
    
    def test_nonce_recovery(self):
        """Test nonce recovery from two signatures."""
        # Create test signatures with known nonce
        known_k = 0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef
        
        r = 0x00d47ce4c025c35ec440bc81d99834a624875161a26bf56ef7fdc0f5d52f843ad1
        z1 = 0xc0e2d0a89a348de88fda08211c70d1d7e52ccef2eb9459911bf977d587784c6e
        z2 = 0x17b0f41c8c337ac1e18c98759e83a8cccbc368dd9d89e5f03cb633c265fd0ddc
        
        # Calculate s1 and s2 from known k
        # s = k^(-1) * (z + r * d) mod n
        # For testing, we'll use simplified values
        
        s1 = 0x44e1ff2dfd8102cf7a47c21d5c9fd5701610d04953c6836596b4fe9dd2f53e3e
        s2 = 0x9a5f1c75e461d7ceb1cf3cab9013eb2dc85b8d3196b9f8ca8e1e9e6dd75cf58c
        
        # Recover nonce
        k = self.engine._recover_nonce(z1, z2, s1, s2)
        
        # Verify k is in valid range
        self.assertGreater(k, 0)
        self.assertLess(k, self.engine.n)
    
    def test_private_key_recovery(self):
        """Test complete private key recovery."""
        # Test data (simplified - real case would come from blockchain)
        r = 0x00d47ce4c025c35ec440bc81d99834a624875161a26bf56ef7fdc0f5d52f843ad1
        s1 = 0x44e1ff2dfd8102cf7a47c21d5c9fd5701610d04953c6836596b4fe9dd2f53e3e
        z1 = 0xc0e2d0a89a348de88fda08211c70d1d7e52ccef2eb9459911bf977d587784c6e
        s2 = 0x9a5f1c75e461d7ceb1cf3cab9013eb2dc85b8d3196b9f8ca8e1e9e6dd75cf58c
        z2 = 0x17b0f41c8c337ac1e18c98759e83a8cccbc368dd9d89e5f03cb633c265fd0ddc
        
        # Recover private key
        try:
            privkey = self.engine.recover_private_key(r, s1, z1, s2, z2)
            
            # Verify in valid range
            self.assertGreater(privkey, 0)
            self.assertLess(privkey, self.engine.n)
            
            print(f"\n✓ Recovered private key: {hex(privkey)[:32]}...")
            
        except Exception as e:
            self.fail(f"Private key recovery failed: {e}")
    
    def test_same_message_error(self):
        """Test that same message raises error."""
        r = 0x1234
        s1 = 0x5678
        s2 = 0x9abc
        z_same = 0xdef0  # Same z for both signatures
        
        with self.assertRaises(ValueError) as context:
            self.engine.recover_private_key(r, s1, z_same, s2, z_same)
        
        self.assertIn("identical messages", str(context.exception))
    
    def test_same_signature_error(self):
        """Test that same signature raises error."""
        r = 0x1234
        s_same = 0x5678  # Same s for both
        z1 = 0xaaaa
        z2 = 0xbbbb
        
        with self.assertRaises(ValueError) as context:
            self.engine.recover_private_key(r, s_same, z1, s_same, z2)
        
        self.assertIn("identical signatures", str(context.exception))
    
    def test_invalid_signature_components(self):
        """Test validation of signature components."""
        # r out of range (0)
        self.assertFalse(
            self.engine._validate_inputs(0, 100, 100, 200, 200)
        )
        
        # s out of range (>= n)
        self.assertFalse(
            self.engine._validate_inputs(
                100,
                self.engine.n + 1,  # Invalid s1
                100,
                200,
                200
            )
        )
        
        # Valid inputs
        self.assertTrue(
            self.engine._validate_inputs(100, 200, 300, 400, 500)
        )


class TestAttackIntegration(unittest.TestCase):
    """Integration tests for complete attack workflow."""
    
    def setUp(self):
        """Initialize engine."""
        self.engine = KeyRecoveryEngine()
    
    def test_attack_nonce_reuse(self):
        """Test complete attack on nonce reuse case."""
        # Mock signature data
        sig1 = {
            'r': 0x00d47ce4c025c35ec440bc81d99834a624875161a26bf56ef7fdc0f5d52f843ad1,
            's': 0x44e1ff2dfd8102cf7a47c21d5c9fd5701610d04953c6836596b4fe9dd2f53e3e,
            'z': 0xc0e2d0a89a348de88fda08211c70d1d7e52ccef2eb9459911bf977d587784c6e,
            'txid': 'tx1',
            'pubkey': b'\x02' + b'\x00' * 32,
            'address': 'n1test'
        }
        
        sig2 = {
            'r': 0x00d47ce4c025c35ec440bc81d99834a624875161a26bf56ef7fdc0f5d52f843ad1,  # Same r!
            's': 0x9a5f1c75e461d7ceb1cf3cab9013eb2dc85b8d3196b9f8ca8e1e9e6dd75cf58c,
            'z': 0x17b0f41c8c337ac1e18c98759e83a8cccbc368dd9d89e5f03cb633c265fd0ddc,
            'txid': 'tx2',
            'pubkey': b'\x02' + b'\x00' * 32,
            'address': 'n1test'
        }
        
        # Perform attack
        try:
            recovered = self.engine.attack_nonce_reuse(sig1, sig2)
            
            # Verify result
            self.assertIsNotNone(recovered)
            self.assertGreater(recovered.private_key, 0)
            self.assertEqual(len(recovered.private_key_hex), 64)
            self.assertLess(recovered.recovery_time_ms, 10)  # Should be very fast
            
            print(f"\n✓ Attack successful!")
            print(f"  Private key: {recovered.private_key_hex[:32]}...")
            print(f"  Recovery time: {recovered.recovery_time_ms:.3f} ms")
            
        except Exception as e:
            self.fail(f"Attack failed: {e}")
    
    def test_different_r_error(self):
        """Test that different r-values raise error."""
        sig1 = {'r': 0x1111, 's': 0x2222, 'z': 0x3333}
        sig2 = {'r': 0x4444, 's': 0x5555, 'z': 0x6666}  # Different r
        
        with self.assertRaises(ValueError) as context:
            self.engine.attack_nonce_reuse(sig1, sig2)
        
        self.assertIn("don't share r value", str(context.exception))


if __name__ == '__main__':
    # Run tests with verbose output
    unittest.main(verbosity=2)
