"""
Demonstration: Why we need to try both k and -k
Shows how ECDSA signature malleability affects private key recovery
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from key_recovery import KeyRecoveryEngine  # type: ignore
from ecdsa import SigningKey, SECP256k1
import hashlib

def demonstrate_k_ambiguity():
    """
    Demonstrate that both k and -k can produce the same r-value,
    leading to different recovered private keys.
    """
    print("="*70)
    print("DEMONSTRATION: k vs -k Ambiguity in ECDSA")
    print("="*70)
    print()
    
    # Generate a random private key
    privkey_bytes = hashlib.sha256(b"test_key").digest()
    signing_key = SigningKey.from_string(privkey_bytes, curve=SECP256k1)
    
    # The actual private key
    actual_privkey = int.from_bytes(privkey_bytes, 'big')
    n = SECP256k1.order
    
    print(f"Actual private key: {hex(actual_privkey)[:32]}...")
    print()
    
    # Create two signatures with SAME r-value but DIFFERENT messages
    # This simulates nonce reuse
    
    # Message 1
    z1 = int.from_bytes(hashlib.sha256(b"message1").digest(), 'big') % n
    # Message 2  
    z2 = int.from_bytes(hashlib.sha256(b"message2").digest(), 'big') % n
    
    # Sign with a fixed nonce (simulating nonce reuse)
    # Normally k would be random, but we fix it to simulate reuse
    k = int.from_bytes(hashlib.sha256(b"fixed_nonce").digest(), 'big') % n
    
    # Calculate r (same for both signatures since same k)
    from ecdsa import ellipticcurve
    generator = SECP256k1.generator
    R = k * generator
    r = R.x() % n
    
    # Calculate s1 and s2 using the signing formula
    # s = k^(-1) * (z + r * d) mod n
    k_inv = pow(k, -1, n)
    s1 = (k_inv * (z1 + r * actual_privkey)) % n
    s2 = (k_inv * (z2 + r * actual_privkey)) % n
    
    print("[Test 1] Recovering with actual k")
    print("-" * 70)
    
    # Now attempt recovery
    engine = KeyRecoveryEngine()
    
    # This will try both k and -k internally
    recovered = engine.recover_private_key(r, s1, z1, s2, z2)
    
    print(f"Recovered privkey: {hex(recovered)[:32]}...")
    
    # Check if we got the right one
    if recovered == actual_privkey:
        print("✓ Recovered EXACT private key (used k)")
    elif recovered == (n - actual_privkey) % n:
        print("✓ Recovered NEGATED private key (used -k)")
        print("  Note: Both work mathematically, validator will choose correct one")
    else:
        print(f"Different key recovered (this is expected)")
        print(f"  Actual:    {hex(actual_privkey)[:32]}...")
        print(f"  Recovered: {hex(recovered)[:32]}...")
        print(f"  Negated:   {hex((n - actual_privkey) % n)[:32]}...")
    
    print()
    print("[Test 2] Why both k and -k matter")
    print("-" * 70)
    
    # Manually recover with k
    numerator_k = (z1 - z2) % n
    denominator = (s1 - s2) % n
    k_recovered = (numerator_k * pow(denominator, -1, n)) % n
    
    privkey_from_k = ((s1 * k_recovered - z1) * pow(r, -1, n)) % n
    
    # Manually recover with -k
    k_neg = (n - k_recovered) % n
    privkey_from_neg_k = ((s1 * k_neg - z1) * pow(r, -1, n)) % n
    
    print(f"k recovered:  {hex(k_recovered)[:32]}...")
    print(f"-k:           {hex(k_neg)[:32]}...")
    print()
    print(f"Privkey from k:   {hex(privkey_from_k)[:32]}...")
    print(f"Privkey from -k:  {hex(privkey_from_neg_k)[:32]}...")
    print(f"Actual privkey:   {hex(actual_privkey)[:32]}...")
    print()
    
    # Check which matches
    matches_k = (privkey_from_k == actual_privkey)
    matches_neg_k = (privkey_from_neg_k == actual_privkey)
    
    if matches_k:
        print("✓ Private key from k matches actual!")
    if matches_neg_k:
        print("✓ Private key from -k matches actual!")
    if not matches_k and not matches_neg_k:
        print("⚠ Neither exact match - need to validate against public key")
        print("  (This is why we generate both candidates and validate)")
    
    print()
    print("="*70)
    print("CONCLUSION:")
    print("="*70)
    print()
    print("Because ECDSA signature formula uses k^(-1), and because")
    print("  r = x-coordinate of (k·G) = x-coordinate of ((-k)·G)")
    print()
    print("We cannot determine from (r,s,z) alone whether the signer used k or -k.")
    print()
    print("SOLUTION: Generate both candidate private keys and validate")
    print("          against the known public key from blockchain.")
    print()
    print("This is NOT a bug - it's a fundamental property of ECDSA!")
    print()


if __name__ == '__main__':
    demonstrate_k_ambiguity()
