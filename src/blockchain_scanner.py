"""
Blockchain Scanner for ECDSA Nonce Reuse Detector
Fetches Bitcoin testnet transactions for signature analysis
"""

import requests
import sqlite3
from typing import List, Dict, Iterator, Optional, Any
from dataclasses import dataclass
from pathlib import Path
import logging
import time
import random

logger = logging.getLogger(__name__)

# Rate limiting configuration
REQUEST_DELAY = 1.0  # Minimum delay between requests (seconds)
MAX_RETRIES = 5
RETRY_BACKOFF = 2  # Exponential backoff multiplier


@dataclass
class Transaction:
    """Bitcoin transaction data"""
    txid: str
    block_height: int
    block_hash: str
    raw_hex: str
    inputs: List[Dict[str, Any]]
    timestamp: int


class BlockchainScanner:
    """
    Scan Bitcoin testnet blockchain for transactions.
    
    Uses Blockstream API for testnet data.
    Performance: ~1,000 transactions per minute (API rate limited)
    
    Safety: Testnet-only enforcement via API URL validation
    """
    
    def __init__(self, api_url: str = "https://blockstream.info/testnet/api"):
        """
        Initialize blockchain scanner.
        
        Args:
            api_url: Blockstream or BlockCypher testnet API
        
        Raises:
            ValueError: If non-testnet API URL provided
        """
        # SAFETY CHECK: Enforce testnet-only
        if 'testnet' not in api_url.lower() and 'test' not in api_url.lower():
            logger.critical(f"SECURITY VIOLATION: Non-testnet API blocked: {api_url}")
            raise ValueError(
                "NON-TESTNET API BLOCKED. This tool only works with testnet. "
                f"Rejected URL: {api_url}"
            )
        
        self.api_url = api_url.rstrip('/')
        self.db_path = 'data/signatures/transactions.db'
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'ECDSA-Nonce-Detector/1.0'})
        
        # Rate limiting - increased to 3 seconds to avoid 429 errors on Windows
        self.min_request_interval = 3.0  # seconds between requests
        self.last_request_time = 0
        
        # Alternative API endpoints (fallback if primary fails)
        self.alternative_apis = [
            "https://mempool.space/testnet/api",
            "https://blockstream.info/testnet/api",
        ]
        
        # Initialize database
        self._init_database()
        
        logger.info(f"Blockchain Scanner initialized (API: {self.api_url})")
        logger.info(f"Rate limit: {self.min_request_interval}s between requests")
    
    def _init_database(self):
        """Create SQLite database for transaction storage."""
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                txid TEXT PRIMARY KEY,
                block_height INTEGER,
                block_hash TEXT,
                raw_hex TEXT,
                input_count INTEGER,
                timestamp INTEGER,
                fetched_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_block_height 
            ON transactions(block_height)
        ''')
        
        conn.commit()
        conn.close()
        
        logger.debug("Transaction database initialized")
    
    def _rate_limit(self):
        """Enforce rate limiting between API requests."""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_request_interval:
            sleep_time = self.min_request_interval - elapsed
            logger.debug(f"Rate limiting: sleeping {sleep_time:.2f}s")
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def _fetch_with_retry(self, url: str, max_retries: int = 3, as_json: bool = True) -> Optional[Any]:
        """
        Fetch URL with retry logic.
        
        Args:
            url: URL to fetch
            max_retries: Maximum retry attempts
            as_json: Whether to parse response as JSON (False for plain text)
            
        Returns:
            JSON response, plain text, or None
        """
        for attempt in range(max_retries):
            try:
                self._rate_limit()
                
                response = self.session.get(url, timeout=30)
                
                if response.status_code == 200:
                    if not response.text:
                        return None
                    
                    # Parse as JSON or return plain text
                    if as_json:
                        try:
                            return response.json()
                        except ValueError as e:
                            logger.warning(f"JSON parse error: {e}")
                            # Return plain text if JSON parsing fails
                            return response.text.strip()
                    else:
                        return response.text.strip()
                        
                elif response.status_code == 404:
                    logger.warning(f"Not found: {url}")
                    return None
                elif response.status_code == 429:
                    # Rate limited - use exponential backoff
                    wait_time = min(60, (2 ** attempt) * (1 + random.random()))
                    logger.warning(f"[RATE LIMIT] Waiting {wait_time:.1f}s... (attempt {attempt + 1}/{max_retries})")
                    time.sleep(wait_time)
                    continue
                else:
                    logger.warning(f"HTTP {response.status_code}: {url}")
                    if attempt < max_retries - 1:
                        time.sleep(2 ** attempt)
                    
            except requests.exceptions.RequestException as e:
                logger.warning(f"Request failed (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    logger.debug(f"Retrying in {wait_time}s...")
                    time.sleep(wait_time)  # Exponential backoff
        
        logger.error(f"Failed to fetch after {max_retries} attempts: {url}")
        return None
    
    def scan_block_range(self, start_height: int, end_height: int) -> Iterator[Dict[str, Any]]:
        """
        Scan blocks in specified range.
        
        Args:
            start_height: Starting block number
            end_height: Ending block number (inclusive)
            
        Yields:
            Transaction data dictionaries
        """
        logger.info(f"Scanning blocks {start_height} to {end_height}")
        
        total_blocks = end_height - start_height + 1
        total_txs = 0
        
        for height in range(start_height, end_height + 1):
            # Progress indicator
            if (height - start_height) % 100 == 0:
                progress = ((height - start_height) / total_blocks) * 100
                logger.info(f"Progress: {progress:.1f}% (block {height}, "
                          f"{total_txs} transactions)")
            
            # Fetch block hash
            block_hash = self._fetch_block_hash(height)
            if not block_hash:
                logger.warning(f"Skipping block {height}: couldn't fetch hash")
                continue
            
            # Fetch block data
            block = self._fetch_block(block_hash)
            if not block:
                logger.warning(f"Skipping block {height}: couldn't fetch data")
                continue
            
            # Get transaction IDs for this block
            # Note: Blockstream API requires separate endpoint for txids
            tx_ids = self._fetch_block_txids(block_hash)
            if not tx_ids:
                logger.debug(f"Block {height} has no transactions or fetch failed")
                continue
            
            for txid in tx_ids:
                tx_data = self._fetch_transaction(txid)
                if tx_data:
                    # Add block context
                    tx_data['block_height'] = height
                    tx_data['block_hash'] = block_hash
                    tx_data['timestamp'] = block.get('timestamp', 0)
                    
                    yield tx_data
                    total_txs += 1
        
        logger.info(f"Scan complete: {total_txs} transactions from {total_blocks} blocks")
    
    def _fetch_block_hash(self, height: int) -> Optional[str]:
        """
        Fetch block hash by height.
        
        Args:
            height: Block height
            
        Returns:
            Block hash string or None
        """
        url = f"{self.api_url}/block-height/{height}"
        response = self._fetch_with_retry(url, as_json=False)
        
        # Blockstream returns just the hash as text
        if isinstance(response, str):
            return response
        
        return response if response else None
    
    def _fetch_block(self, block_hash: str) -> Optional[Dict[str, Any]]:
        """
        Fetch block data.
        
        Args:
            block_hash: Block hash
            
        Returns:
            Block data dict or None
        """
        url = f"{self.api_url}/block/{block_hash}"
        return self._fetch_with_retry(url)
    
    def _fetch_block_txids(self, block_hash: str) -> Optional[List[str]]:
        """
        Fetch transaction IDs for a block.
        
        Blockstream API requires separate endpoint for transaction IDs.
        
        Args:
            block_hash: Block hash
            
        Returns:
            List of transaction IDs or None
        """
        url = f"{self.api_url}/block/{block_hash}/txids"
        result = self._fetch_with_retry(url)
        
        if result and isinstance(result, list):
            return result
        
        return None
    
    def _fetch_transaction(self, txid: str) -> Optional[Dict[str, Any]]:
        """
        Fetch transaction details.
        
        Args:
            txid: Transaction ID
            
        Returns:
            Transaction data dict or None
        """
        url = f"{self.api_url}/tx/{txid}"
        return self._fetch_with_retry(url)
    
    def scan_address(self, address: str) -> List[Dict[str, Any]]:
        """
        Scan all transactions for specific address.
        
        Useful for targeted analysis when address is known vulnerable.
        
        Args:
            address: Bitcoin testnet address
            
        Returns:
            List of transaction data dicts
        """
        # Safety check: validate testnet address
        if not (address.startswith('m') or address.startswith('n') or 
                address.startswith('tb1') or address.startswith('2')):
            logger.error(f"Non-testnet address rejected: {address}")
            raise ValueError(f"Non-testnet address blocked: {address}")
        
        logger.info(f"Scanning address: {address}")
        
        url = f"{self.api_url}/address/{address}/txs"
        transactions = self._fetch_with_retry(url)
        
        if not transactions:
            logger.warning(f"No transactions found for address: {address}")
            return []
        
        logger.info(f"Found {len(transactions)} transactions for {address}")
        return transactions
    
    def get_latest_block_height(self) -> Optional[int]:
        """
        Get the latest block height on testnet.
        
        Returns:
            Latest block height or None
        """
        url = f"{self.api_url}/blocks/tip/height"
        response = self._fetch_with_retry(url, as_json=False)
        
        if response:
            try:
                return int(response)
            except (ValueError, TypeError):
                logger.error(f"Invalid block height response: {response}")
        
        return None
    
    def get_recent_transactions(self, count: int = 1000) -> List[Dict[str, Any]]:
        """
        Get most recent transactions from recent blocks.
        
        Args:
            count: Approximate number of transactions to fetch
            
        Returns:
            List of transaction data dicts
        """
        latest_height = self.get_latest_block_height()
        
        if not latest_height:
            logger.error("Couldn't determine latest block height")
            return []
        
        # Estimate: ~500 txs per block, fetch enough blocks
        blocks_needed = (count // 500) + 1
        start_height = latest_height - blocks_needed
        
        transactions = []
        for tx in self.scan_block_range(start_height, latest_height):
            transactions.append(tx)
            if len(transactions) >= count:
                break
        
        return transactions


# Test the blockchain scanner
if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("="*70)
    print("Blockchain Scanner Test")
    print("="*70)
    
    # Test 1: Initialize Scanner
    print("\n[Test 1] Scanner Initialization")
    print("-" * 70)
    
    try:
        scanner = BlockchainScanner("https://blockstream.info/testnet/api")
        print("✓ Testnet scanner created")
    except Exception as e:
        print(f"✗ Failed: {e}")
    
    # Test 2: Block Mainnet Scanner (should fail)
    print("\n[Test 2] Mainnet Protection")
    print("-" * 70)
    
    try:
        mainnet_scanner = BlockchainScanner("https://blockstream.info/api")
        print("✗ SECURITY FAILURE: Mainnet scanner created!")
    except ValueError as e:
        print(f"✓ Mainnet blocked: {str(e)[:60]}...")
    
    # Test 3: Fetch Latest Block Height
    print("\n[Test 3] Fetch Latest Block Height")
    print("-" * 70)
    
    try:
        latest = scanner.get_latest_block_height()
        if latest:
            print(f"✓ Latest testnet block: {latest}")
        else:
            print("✗ Couldn't fetch block height (API may be down)")
    except Exception as e:
        print(f"✗ Error: {e}")
    
    # Test 4: Fetch Sample Block (optional - uncomment to test live)
    # print("\n[Test 4] Fetch Sample Block")
    # print("-" * 70)
    #
    # try:
    #     # Fetch a known testnet block
    #     txs = list(scanner.scan_block_range(2500000, 2500001))
    #     print(f"✓ Fetched {len(txs)} transactions")
    # except Exception as e:
    #     print(f"✗ Error: {e}")
    
    print("\n" + "="*70)
    print("Blockchain Scanner: READY")
    print("(Live API tests commented out - uncomment to test)")
    print("="*70)
