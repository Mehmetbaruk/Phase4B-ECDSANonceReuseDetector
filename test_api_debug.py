#!/usr/bin/env python3
"""
Debug script to check Blockstream API structure
"""
import requests
import json

# Fetch a block
block_height = 2600000
print(f"Fetching block {block_height}...")

# Get block hash
r = requests.get(f'https://blockstream.info/testnet/api/block-height/{block_height}')
block_hash = r.text.strip()
print(f"Block hash: {block_hash}")

# Get block data
r2 = requests.get(f'https://blockstream.info/testnet/api/block/{block_hash}')
block = r2.json()

print(f"\nBlock structure:")
print(f"Keys: {list(block.keys())}")
print(f"TX count field: {block.get('tx_count', 'NOT FOUND')}")

# Check if there's a txids field
if 'tx' in block:
    print(f"TX field type: {type(block['tx'])}")
    print(f"TX field: {block['tx']}")

# Try getting transaction list from /txs endpoint
print(f"\nTrying /block/{block_hash}/txs endpoint...")
r3 = requests.get(f'https://blockstream.info/testnet/api/block/{block_hash}/txs')
if r3.status_code == 200:
    txs = r3.json()
    print(f"TX list type: {type(txs)}")
    print(f"Number of transactions: {len(txs) if isinstance(txs, list) else 'N/A'}")
    if isinstance(txs, list) and len(txs) > 0:
        print(f"First TX keys: {list(txs[0].keys())}")
else:
    print(f"Error: {r3.status_code}")

# Try getting just txids
print(f"\nTrying /block/{block_hash}/txids endpoint...")
r4 = requests.get(f'https://blockstream.info/testnet/api/block/{block_hash}/txids')
if r4.status_code == 200:
    txids = r4.json()
    print(f"TXIDs type: {type(txids)}")
    print(f"Number of txids: {len(txids) if isinstance(txids, list) else 'N/A'}")
    if isinstance(txids, list) and len(txids) > 0:
        print(f"First 3 txids: {txids[:3]}")
else:
    print(f"Error: {r4.status_code}")
