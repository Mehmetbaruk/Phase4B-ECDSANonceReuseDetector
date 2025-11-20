"""
Quick Test - Mempool.space Scanner
Verify API connection and basic functionality
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.mempool_scanner import MempoolSpaceScanner
import logging

logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')

print("="*70)
print("Testing Mempool.space API Connection")
print("="*70)
print()

scanner = MempoolSpaceScanner()

# Test 1: Current height
print("[1/4] Getting current testnet height...")
height = scanner.get_current_height()
if height:
    print(f"  ✅ Current height: {height:,}")
else:
    print(f"  ❌ Failed to get height")
    sys.exit(1)

# Test 2: Block hash
print("\n[2/4] Getting block hash...")
test_height = height - 10  # Use recent block
block_hash = scanner.get_block_hash(test_height)
if block_hash:
    print(f"  ✅ Block {test_height}: {block_hash[:16]}...")
else:
    print(f"  ❌ Failed to get block hash")
    sys.exit(1)

# Test 3: Transaction list
print("\n[3/4] Getting transactions...")
txids = scanner.get_block_txids(block_hash)
if txids:
    print(f"  ✅ Found {len(txids)} transactions")
    print(f"  First txid: {txids[0][:16]}...")
else:
    print(f"  ❌ Failed to get transactions")
    sys.exit(1)

# Test 4: Transaction details
print("\n[4/4] Getting transaction details...")
tx_hex = scanner.get_transaction_hex(txids[0])
if tx_hex:
    print(f"  ✅ Got transaction hex ({len(tx_hex)} chars)")
    print(f"  First bytes: {tx_hex[:32]}...")
else:
    print(f"  ❌ Failed to get transaction hex")
    sys.exit(1)

print()
print("="*70)
print("✅ ALL TESTS PASSED - Scanner Ready for Real Blockchain Scan!")
print("="*70)
print()
print("Next step: Run real scan with:")
print("  python run_real_scan.py --recent --blocks 10")
