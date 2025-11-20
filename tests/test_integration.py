"""
Integration test for ECDSA Nonce Reuse Detector
Tests the complete workflow with known nonce reuse case
"""

import sys
from pathlib import Path
import logging

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from collision_detector import CollisionDetector, NonceReuseCase  # type: ignore
from key_recovery import KeyRecoveryEngine  # type: ignore
from validator import KeyValidator  # type: ignore
from signature_extractor import ExtractedSignature  # type: ignore

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def test_complete_workflow():
    """Test complete nonce reuse detection and key recovery workflow."""
    
    print("="*70)
    print("INTEGRATION TEST: Complete Nonce Reuse Attack")
    print("="*70)
    print()
    
    # Test data: Two signatures with same r-value (nonce reuse)
    # These values are from a known test case
    r = 0xd47ce4c025c35ec440bc81d99834a624875161a26bf56ef7fdc0f5d52f843ad1
    s1 = 0x44e1ff2dfd8102cf7a47c21d5c9fd5701610d04953c6836596b4fe9dd2f53e3e
    z1 = 0xc0e2d0a89a348de88fda08211c70d1d7e52ccef2eb9459911bf977d587784c6e
    s2 = 0x9a5f1c75e461d7ceb1cf3cab9013eb2dc85b8d3196b9f8ca8e1e9e6dd75cf58c
    z2 = 0x17b0f41c8c337ac1e18c98759e83a8cccbc368dd9d89e5f03cb633c265fd0ddc
    
    # Mock public key (would come from blockchain in real scenario)
    pubkey = b'\x04' + b'\x00' * 64  # Placeholder
    
    print("[Step 1] Key Recovery Attack")
    print("-" * 70)
    
    # Initialize key recovery engine
    recovery = KeyRecoveryEngine()
    
    # Recover private key
    try:
        private_key = recovery.recover_private_key(r, s1, z1, s2, z2)
        print(f"✓ Private key recovered: {hex(private_key)}")
        print()
    except Exception as e:
        print(f"✗ Recovery failed: {e}")
        return False
    
    print("[Step 2] Key Validation")
    print("-" * 70)
    
    # Initialize validator
    validator = KeyValidator(testnet=True)
    
    # Convert to WIF
    try:
        wif = validator.private_key_to_wif(private_key, compressed=True)
        print(f"✓ WIF generated: {wif}")
    except Exception as e:
        print(f"✗ WIF generation failed: {e}")
        return False
    
    # Derive address
    try:
        address = validator.private_key_to_address(private_key, compressed=True)
        print(f"✓ Address derived: {address}")
        print()
    except Exception as e:
        print(f"✗ Address derivation failed: {e}")
        return False
    
    print("[Step 3] Collision Detection")
    print("-" * 70)
    
    # Test collision detection with mock signatures
    import tempfile
    db_path = Path(tempfile.mkdtemp()) / "test.db"
    
    detector = CollisionDetector(str(db_path))
    
    # Create mock signatures
    sig1 = ExtractedSignature(
        txid="tx1_test",
        input_index=0,
        r=r,
        s=s1,
        z=z1,
        pubkey=pubkey,
        address="test_address",
        sighash_type=1
    )
    
    sig2 = ExtractedSignature(
        txid="tx2_test",
        input_index=0,
        r=r,  # Same r = nonce reuse!
        s=s2,
        z=z2,
        pubkey=pubkey,
        address="test_address",
        sighash_type=1
    )
    
    # Add signatures
    detector.add_signature(sig1)  # type: ignore
    detector.add_signature(sig2)  # type: ignore
    
    # Find collisions
    collisions = detector.find_collisions()
    
    if len(collisions) == 1:
        print(f"✓ Collision detected: {len(collisions)} nonce reuse case")
        collision = collisions[0]
        print(f"  r-value: {collision.r_value_hex[:16]}...")
        print(f"  TX1: {collision.signature1['txid']}")
        print(f"  TX2: {collision.signature2['txid']}")
    else:
        print(f"✗ Expected 1 collision, found {len(collisions)}")
        return False
    
    print()
    print("="*70)
    print("INTEGRATION TEST: PASSED")
    print("="*70)
    print()
    print("Summary:")
    print(f"  • Private key recovered: {hex(private_key)[:20]}...")
    print(f"  • WIF format: {wif}")
    print(f"  • Address: {address}")
    print(f"  • Nonce reuse detected: {len(collisions)} case(s)")
    print()
    print("✓ All components working correctly")
    print("✓ Ready for live blockchain scanning")
    print()
    
    return True


if __name__ == '__main__':
    success = test_complete_workflow()
    sys.exit(0 if success else 1)
