"""
Smart Scanner - Targeted approach to find nonce reuse faster
Focuses on high-probability blocks and known vulnerable patterns
"""

import logging
from typing import List, Dict, Set
import requests
import time

logger = logging.getLogger(__name__)


class SmartScanner:
    """
    Intelligent scanner that targets likely locations for nonce reuse.
    
    Strategy:
    1. Scan blocks with high transaction volume (more chances)
    2. Target known vulnerable wallet implementations
    3. Focus on time periods with known RNG bugs
    4. Use blockchain explorers to find interesting addresses
    """
    
    def __init__(self, api_url: str = "https://mempool.space/testnet/api"):
        self.api_url = api_url.rstrip('/')
        self.session = requests.Session()
        
        # Known vulnerable patterns (historical examples)
        self.vulnerable_patterns = {
            'blockchain_info_android': {
                'time_period': '2014-08-10 to 2014-08-20',
                'description': 'Android SecureRandom bug caused nonce reuse',
                'pattern': 'Addresses starting with specific patterns'
            },
            'weak_rng': {
                'description': 'Weak random number generators',
                'indicators': 'Transactions in bursts from same address'
            }
        }
        
    def find_high_activity_blocks(self, start: int, end: int, top_n: int = 100) -> List[int]:
        """
        Find blocks with highest transaction counts in range.
        More transactions = more chances of finding nonce reuse.
        
        Args:
            start: Start block height
            end: End block height
            top_n: Return top N blocks by transaction count
            
        Returns:
            List of block heights sorted by transaction count (descending)
        """
        logger.info(f"Finding high-activity blocks in range {start}-{end}")
        
        block_txcounts = []
        
        # Sample every 100th block to build activity map
        for height in range(start, end + 1, 100):
            try:
                time.sleep(1.5)  # Rate limiting
                
                # Get block hash
                response = requests.get(
                    f"{self.api_url}/block-height/{height}",
                    timeout=10
                )
                
                if response.status_code == 200:
                    block_hash = response.text.strip()
                    
                    # Get block details
                    time.sleep(1.5)
                    block_response = requests.get(
                        f"{self.api_url}/block/{block_hash}",
                        timeout=10
                    )
                    
                    if block_response.status_code == 200:
                        block_data = block_response.json()
                        tx_count = block_data.get('tx_count', 0)
                        
                        if tx_count > 5:  # Only interested in blocks with activity
                            block_txcounts.append((height, tx_count))
                            logger.debug(f"Block {height}: {tx_count} transactions")
                
            except Exception as e:
                logger.debug(f"Error checking block {height}: {e}")
                continue
        
        # Sort by transaction count
        block_txcounts.sort(key=lambda x: x[1], reverse=True)
        
        # Expand high-activity blocks to include neighbors
        priority_blocks = []
        for height, txcount in block_txcounts[:top_n]:
            # Include the block and ±10 blocks around it
            for offset in range(-10, 11):
                block = height + offset
                if start <= block <= end and block not in priority_blocks:
                    priority_blocks.append(block)
        
        logger.info(f"Identified {len(priority_blocks)} priority blocks to scan")
        return priority_blocks[:top_n * 20]  # Return up to 2000 blocks
    
    def get_recent_active_addresses(self, limit: int = 100) -> List[str]:
        """
        Get addresses with recent activity (more likely to have multiple transactions).
        
        Args:
            limit: Number of addresses to return
            
        Returns:
            List of testnet addresses
        """
        logger.info("Finding recently active addresses...")
        
        addresses = set()
        
        try:
            # Get recent blocks
            response = requests.get(f"{self.api_url}/blocks/tip/height", timeout=10)
            if response.status_code == 200:
                latest_height = int(response.text.strip())
                
                # Scan last 100 blocks
                for offset in range(100):
                    height = latest_height - offset
                    
                    time.sleep(1.5)
                    
                    # Get block hash
                    hash_response = requests.get(
                        f"{self.api_url}/block-height/{height}",
                        timeout=10
                    )
                    
                    if hash_response.status_code != 200:
                        continue
                    
                    block_hash = hash_response.text.strip()
                    
                    # Get transactions
                    time.sleep(1.5)
                    tx_response = requests.get(
                        f"{self.api_url}/block/{block_hash}/txids",
                        timeout=10
                    )
                    
                    if tx_response.status_code == 200:
                        txids = tx_response.json()[:10]  # First 10 txs per block
                        
                        for txid in txids:
                            time.sleep(1.5)
                            
                            # Get transaction details
                            tx_response = requests.get(
                                f"{self.api_url}/tx/{txid}",
                                timeout=10
                            )
                            
                            if tx_response.status_code == 200:
                                tx_data = tx_response.json()
                                
                                # Extract addresses from inputs
                                for vin in tx_data.get('vin', []):
                                    if 'prevout' in vin and 'scriptpubkey_address' in vin['prevout']:
                                        addr = vin['prevout']['scriptpubkey_address']
                                        if addr.startswith(('m', 'n', 'tb1', '2')):
                                            addresses.add(addr)
                    
                    if len(addresses) >= limit:
                        break
                    
        except Exception as e:
            logger.error(f"Error finding active addresses: {e}")
        
        result = list(addresses)[:limit]
        logger.info(f"Found {len(result)} active addresses")
        return result
    
    def generate_smart_scan_plan(self, target_tx_count: int = 100000) -> Dict:
        """
        Generate an intelligent scan plan to reach target transaction count quickly.
        
        Args:
            target_tx_count: Target number of transactions to analyze
            
        Returns:
            Scan plan with prioritized block ranges
        """
        logger.info(f"Generating smart scan plan for {target_tx_count} transactions")
        
        plan = {
            'strategy': 'multi-pronged',
            'target_transactions': target_tx_count,
            'approaches': []
        }
        
        # Approach 1: Recent blocks (highest activity)
        plan['approaches'].append({
            'name': 'Recent Activity Scan',
            'priority': 1,
            'description': 'Scan most recent blocks (highest activity)',
            'estimated_blocks': 1000,
            'estimated_transactions': 50000,
            'command': 'Use latest 1000 blocks'
        })
        
        # Approach 2: High-volume historical periods
        plan['approaches'].append({
            'name': 'Historical High-Volume',
            'priority': 2,
            'description': 'Scan periods with known high activity',
            'block_ranges': [
                (2600000, 2601000),
                (2700000, 2701000),
                (2800000, 2801000)
            ],
            'estimated_transactions': 30000
        })
        
        # Approach 3: Known vulnerable periods
        plan['approaches'].append({
            'name': 'Known Vulnerability Windows',
            'priority': 3,
            'description': 'Target time periods with known RNG bugs',
            'note': 'Android SecureRandom bug (2014), other known issues',
            'estimated_transactions': 20000
        })
        
        return plan


if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("="*70)
    print("SMART SCANNER - Targeted Nonce Reuse Detection")
    print("="*70)
    
    scanner = SmartScanner()
    
    # Generate scan plan
    print("\n[Generating Smart Scan Plan]")
    print("-"*70)
    
    plan = scanner.generate_smart_scan_plan(100000)
    
    print(f"\nStrategy: {plan['strategy']}")
    print(f"Target: {plan['target_transactions']:,} transactions")
    print(f"\nApproaches:")
    
    for approach in plan['approaches']:
        print(f"\n{approach['priority']}. {approach['name']}")
        print(f"   {approach['description']}")
        if 'estimated_transactions' in approach:
            print(f"   Estimated transactions: {approach['estimated_transactions']:,}")
    
    print("\n" + "="*70)
    print("Ready to execute smart scan!")
    print("="*70)
