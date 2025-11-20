"""
Quick test of Blockstream API
"""
import requests
import json

print("Testing Blockstream Testnet API...")
print("="*70)

# Test 1: Get current tip height
print("\n[Test 1] Get current block height")
try:
    r = requests.get('https://blockstream.info/testnet/api/blocks/tip/height', timeout=10)
    print(f"Status: {r.status_code}")
    print(f"Content-Type: {r.headers.get('Content-Type')}")
    print(f"Response: {r.text[:200]}")
    if r.status_code == 200:
        height = int(r.text.strip())
        print(f"✓ Current testnet height: {height}")
except Exception as e:
    print(f"✗ Error: {e}")

# Test 2: Get block hash by height
print("\n[Test 2] Get block hash by height")
try:
    test_height = 2500000
    r = requests.get(f'https://blockstream.info/testnet/api/block-height/{test_height}', timeout=10)
    print(f"Status: {r.status_code}")
    print(f"Content-Type: {r.headers.get('Content-Type')}")
    print(f"Response: {r.text[:100]}")
    if r.status_code == 200:
        block_hash = r.text.strip()
        print(f"✓ Block hash: {block_hash}")
except Exception as e:
    print(f"✗ Error: {e}")

# Test 3: Get block data
print("\n[Test 3] Get block data")
try:
    # Use a known testnet block hash
    block_hash = "000000000000001f682b582f4531c7a4f34cdd41f95a6f44b6bb1eb93be6f248"
    r = requests.get(f'https://blockstream.info/testnet/api/block/{block_hash}', timeout=10)
    print(f"Status: {r.status_code}")
    print(f"Content-Type: {r.headers.get('Content-Type')}")
    if r.status_code == 200:
        try:
            data = r.json()
            print(f"✓ Block data received")
            print(f"  Height: {data.get('height')}")
            print(f"  TX count: {data.get('tx_count')}")
        except json.JSONDecodeError as e:
            print(f"✗ JSON decode error: {e}")
            print(f"  Raw response: {r.text[:200]}")
except Exception as e:
    print(f"✗ Error: {e}")

print("\n" + "="*70)
