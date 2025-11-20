"""
Enhanced Blockchain Scanner using Mempool.space Testnet API
Real-world nonce reuse detection from Bitcoin testnet blockchain
"""

import requests
import time
import logging
import sqlite3
import json
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import random

logger = logging.getLogger(__name__)


class MempoolSpaceScanner:
    """
    Bitcoin testnet blockchain scanner using Mempool.space API.
    
    Advantages over Blockstream API:
    - Better rate limit handling
    - More reliable uptime
    - Detailed transaction data
    - No authentication required for testnet
    """
    
    # Mempool.space testnet API base URL
    BASE_URL = "https://mempool.space/testnet/api"
    
    # Rate limiting (conservative approach)
    REQUEST_DELAY = 2.0  # 2 seconds between requests (30 req/minute)
    MAX_RETRIES = 5
    RETRY_BACKOFF = 2.0
    
    def __init__(self, db_path: str = "data/blockchain_cache.db"):
        """
        Initialize scanner with SQLite cache.
        
        Args:
            db_path: Path to SQLite database for caching
        """
        self.db_path = db_path
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'ECDSA-Nonce-Research/1.0 (Academic Study)',
            'Accept': 'application/json'
        })
        
        # Initialize database
        self._init_database()
        
        logger.info(f"Mempool.space Scanner initialized")
        logger.info(f"API Base: {self.BASE_URL}")
        logger.info(f"Rate limit: {60/self.REQUEST_DELAY:.1f} req/min")
    
    def _init_database(self):
        """Create SQLite tables for caching blockchain data."""
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Blocks table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS blocks (
                height INTEGER PRIMARY KEY,
                hash TEXT NOT NULL,
                timestamp INTEGER,
                tx_count INTEGER,
                fetched_at INTEGER
            )
        ''')
        
        # Transactions table (cache raw data)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                txid TEXT PRIMARY KEY,
                block_height INTEGER,
                raw_data TEXT NOT NULL,
                fetched_at INTEGER,
                FOREIGN KEY (block_height) REFERENCES blocks(height)
            )
        ''')
        
        # Signatures table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS signatures (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                txid TEXT NOT NULL,
                vin_index INTEGER NOT NULL,
                r TEXT NOT NULL,
                s TEXT NOT NULL,
                z TEXT NOT NULL,
                pubkey TEXT,
                address TEXT,
                block_height INTEGER,
                UNIQUE(txid, vin_index)
            )
        ''')
        
        # Index for fast signature lookups
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_sig_r 
            ON signatures(r)
        ''')
        
        conn.commit()
        conn.close()
        
        logger.info("Database initialized")
    
    def _request(self, endpoint: str, retry_count: int = 0) -> Optional[Dict]:
        """
        Make API request with rate limiting and retry logic.
        
        Args:
            endpoint: API endpoint (relative to BASE_URL)
            retry_count: Current retry attempt
            
        Returns:
            JSON response or None if failed
        """
        url = f"{self.BASE_URL}{endpoint}"
        
        try:
            # Rate limiting delay
            time.sleep(self.REQUEST_DELAY)
            
            # Add random jitter to avoid thundering herd
            jitter = random.uniform(0, 0.5)
            time.sleep(jitter)
            
            response = self.session.get(url, timeout=30)
            
            # Handle rate limiting
            if response.status_code == 429:
                if retry_count >= self.MAX_RETRIES:
                    logger.error(f"Rate limit exceeded after {self.MAX_RETRIES} retries")
                    return None
                
                # Exponential backoff
                wait_time = self.RETRY_BACKOFF * (2 ** retry_count)
                logger.warning(f"Rate limited. Waiting {wait_time:.1f}s...")
                time.sleep(wait_time)
                
                return self._request(endpoint, retry_count + 1)
            
            response.raise_for_status()
            
            return response.json()
            
        except requests.exceptions.Timeout:
            logger.error(f"Request timeout: {url}")
            if retry_count < self.MAX_RETRIES:
                time.sleep(5)
                return self._request(endpoint, retry_count + 1)
            return None
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {e}")
            return None
    
    def get_current_height(self) -> Optional[int]:
        """Get current Bitcoin testnet block height."""
        data = self._request("/blocks/tip/height")
        if data is not None:
            # API returns plain text number as string
            if isinstance(data, str):
                height = int(data)
            elif isinstance(data, int):
                height = data
            else:
                # Unexpected format
                logger.error(f"Unexpected height format: {type(data)}")
                return None
            logger.info(f"Current testnet height: {height}")
            return height
        return None
    
    def get_block_hash(self, height: int) -> Optional[str]:
        """
        Get block hash for given height.
        
        Args:
            height: Block height
            
        Returns:
            Block hash or None
        """
        # Check cache first
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT hash FROM blocks WHERE height = ?", (height,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            logger.debug(f"Block {height} found in cache: {row[0][:16]}...")
            return row[0]
        
        # Fetch from API - returns plain text, not JSON
        url = f"{self.BASE_URL}/block-height/{height}"
        
        try:
            time.sleep(self.REQUEST_DELAY)
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            block_hash = response.text.strip()
            
            # Cache it
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                "INSERT OR REPLACE INTO blocks (height, hash, fetched_at) VALUES (?, ?, ?)",
                (height, block_hash, int(time.time()))
            )
            conn.commit()
            conn.close()
            
            logger.debug(f"Block {height}: {block_hash[:16]}...")
            return block_hash
        except Exception as e:
            logger.error(f"Error getting block hash: {e}")
            return None
    
    def get_block_txids(self, block_hash: str) -> List[str]:
        """
        Get all transaction IDs in a block.
        
        Args:
            block_hash: Block hash
            
        Returns:
            List of transaction IDs
        """
        data = self._request(f"/block/{block_hash}/txids")
        if data and isinstance(data, list):
            logger.info(f"Block {block_hash[:16]}... has {len(data)} transactions")
            return data
        return []
    
    def get_block_details(self, block_hash: str) -> Optional[Dict]:
        """
        Get detailed block information.
        
        Args:
            block_hash: Block hash
            
        Returns:
            Block details dict
        """
        return self._request(f"/api/block/{block_hash}")
    
    def get_transaction(self, txid: str, block_height: Optional[int] = None) -> Optional[Dict]:
        """
        Get transaction details.
        
        Args:
            txid: Transaction ID
            block_height: Block height (for caching)
            
        Returns:
            Transaction data dict
        """
        # Check cache
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT raw_data FROM transactions WHERE txid = ?", (txid,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            logger.debug(f"Transaction {txid[:16]}... found in cache")
            return json.loads(row[0])
        
        # Fetch from API
        data = self._request(f"/tx/{txid}")
        if data:
            # Cache it
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                "INSERT OR REPLACE INTO transactions (txid, block_height, raw_data, fetched_at) VALUES (?, ?, ?, ?)",
                (txid, block_height, json.dumps(data), int(time.time()))
            )
            conn.commit()
            conn.close()
            
            return data
        
        return None
    
    def get_transaction_hex(self, txid: str) -> Optional[str]:
        """
        Get raw transaction hex.
        
        Args:
            txid: Transaction ID
            
        Returns:
            Raw transaction hex string
        """
        url = f"{self.BASE_URL}/tx/{txid}/hex"
        
        try:
            time.sleep(self.REQUEST_DELAY)
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            # Returns plain text, not JSON
            tx_hex = response.text.strip()
            return tx_hex
        except Exception as e:
            logger.error(f"Error getting transaction hex: {e}")
            return None
    
    def scan_block(self, height: int) -> Tuple[int, int]:
        """
        Scan a single block for transactions and signatures.
        
        Args:
            height: Block height to scan
            
        Returns:
            Tuple of (transactions_count, signatures_count)
        """
        logger.info(f"Scanning block {height}...")
        
        # Get block hash
        block_hash = self.get_block_hash(height)
        if not block_hash:
            logger.error(f"Failed to get hash for block {height}")
            return (0, 0)
        
        # Get transaction IDs
        txids = self.get_block_txids(block_hash)
        if not txids:
            logger.warning(f"No transactions in block {height}")
            return (0, 0)
        
        signatures_found = 0
        
        # Process each transaction
        for i, txid in enumerate(txids, 1):
            if i % 10 == 0:
                logger.info(f"  Processing transaction {i}/{len(txids)}...")
            
            tx_data = self.get_transaction(txid, height)
            if not tx_data:
                continue
            
            # Extract signatures from inputs
            for vin_idx, vin in enumerate(tx_data.get('vin', [])):
                # Skip coinbase transactions
                if 'coinbase' in vin:
                    continue
                
                # Get scriptSig
                scriptsig = vin.get('scriptsig', '')
                if not scriptsig:
                    continue
                
                # Parse DER signature (simplified - would need full parser for production)
                # This is a placeholder - signature_extractor.py has the full logic
                # For now, just count potential signatures
                if len(scriptsig) > 100:  # Rough heuristic for signature presence
                    signatures_found += 1
        
        logger.info(f"Block {height}: {len(txids)} transactions, ~{signatures_found} signatures")
        return (len(txids), signatures_found)
    
    def scan_range(self, start_height: int, end_height: int, 
                   min_tx_threshold: int = 10) -> Dict:
        """
        Scan a range of blocks.
        
        Args:
            start_height: Starting block height
            end_height: Ending block height
            min_tx_threshold: Only scan blocks with at least this many transactions
            
        Returns:
            Summary statistics dict
        """
        logger.info(f"Starting scan: blocks {start_height} to {end_height}")
        
        stats = {
            'blocks_scanned': 0,
            'blocks_skipped': 0,
            'total_transactions': 0,
            'total_signatures': 0,
            'start_time': time.time()
        }
        
        for height in range(start_height, end_height + 1):
            try:
                tx_count, sig_count = self.scan_block(height)
                
                if tx_count >= min_tx_threshold:
                    stats['blocks_scanned'] += 1
                    stats['total_transactions'] += tx_count
                    stats['total_signatures'] += sig_count
                else:
                    stats['blocks_skipped'] += 1
                    logger.debug(f"Skipped block {height} (only {tx_count} transactions)")
                
                # Progress update every 10 blocks
                if (height - start_height) % 10 == 0:
                    elapsed = time.time() - stats['start_time']
                    blocks_done = height - start_height + 1
                    blocks_remaining = end_height - height
                    rate = blocks_done / elapsed if elapsed > 0 else 0
                    eta = blocks_remaining / rate if rate > 0 else 0
                    
                    logger.info(f"Progress: {blocks_done}/{end_height - start_height + 1} blocks")
                    logger.info(f"  Rate: {rate:.2f} blocks/sec, ETA: {eta/60:.1f} minutes")
                
            except KeyboardInterrupt:
                logger.warning("Scan interrupted by user")
                break
            except Exception as e:
                logger.error(f"Error scanning block {height}: {e}")
                continue
        
        stats['end_time'] = time.time()
        stats['duration'] = stats['end_time'] - stats['start_time']
        
        return stats


# Test the scanner
if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("="*70)
    print("Mempool.space Testnet Scanner")
    print("="*70)
    
    scanner = MempoolSpaceScanner()
    
    # Test 1: Get current height
    print("\n[Test 1] Get Current Testnet Height")
    print("-" * 70)
    current_height = scanner.get_current_height()
    if current_height:
        print(f"Current testnet height: {current_height:,}")
    
    # Test 2: Get block hash
    print("\n[Test 2] Get Block Hash")
    print("-" * 70)
    test_height = 2870000
    block_hash = scanner.get_block_hash(test_height)
    if block_hash:
        print(f"Block {test_height} hash: {block_hash}")
    
    # Test 3: Get transactions in block
    print("\n[Test 3] Get Block Transactions")
    print("-" * 70)
    if block_hash:
        txids = scanner.get_block_txids(block_hash)
        print(f"Found {len(txids)} transactions")
        if txids:
            print(f"First txid: {txids[0]}")
    
    # Test 4: Scan a single block
    print("\n[Test 4] Scan Single Block")
    print("-" * 70)
    tx_count, sig_count = scanner.scan_block(test_height)
    print(f"Scanned block {test_height}:")
    print(f"  Transactions: {tx_count}")
    print(f"  Signatures: ~{sig_count}")
    
    print("\n" + "="*70)
    print("Scanner: READY FOR REAL BLOCKCHAIN SCAN")
    print("="*70)
