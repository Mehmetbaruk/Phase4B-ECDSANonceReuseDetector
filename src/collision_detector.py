"""
Collision Detector for ECDSA Nonce Reuse
Identifies duplicate r-values across signatures
"""

import sqlite3
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, asdict
from pathlib import Path
import logging
from .signature_extractor import ExtractedSignature

logger = logging.getLogger(__name__)


@dataclass
class NonceReuseCase:
    """Detected nonce reuse case with signature pair"""
    r_value: int
    r_value_hex: str
    signature1: Dict[str, Any]
    signature2: Dict[str, Any]
    collision_count: int


class CollisionDetector:
    """
    Detect ECDSA nonce reuse by finding duplicate r-values.
    
    Algorithm:
        1. Store all signatures in SQLite database
        2. Index by r-value for fast lookups
        3. Find r-values that appear multiple times
        4. Return signature pairs for key recovery
    
    Performance:
        - Indexed queries: O(log n) lookups
        - Collision detection: Single SQL query
        - Memory efficient: Database-backed
    """
    
    def __init__(self, db_path: str = 'data/signatures/signatures.db'):
        """
        Initialize collision detector.
        
        Args:
            db_path: Path to SQLite database for signatures
        """
        self.db_path = db_path
        
        # Ensure directory exists
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Connect to database
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row  # Enable column access by name
        
        # Initialize schema
        self._init_database()
        
        logger.info(f"Collision Detector initialized (DB: {db_path})")
    
    def _init_database(self):
        """Create signature database schema with indexes."""
        cursor = self.conn.cursor()
        
        # Create signatures table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS signatures (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                txid TEXT NOT NULL,
                input_index INTEGER NOT NULL,
                r TEXT NOT NULL,
                s TEXT NOT NULL,
                z TEXT NOT NULL,
                pubkey BLOB NOT NULL,
                address TEXT,
                sighash_type INTEGER,
                block_height INTEGER,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(txid, input_index)
            )
        ''')
        
        # Create index on r-value (CRITICAL for performance)
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_r ON signatures(r)
        ''')
        
        # Create index on block height (for range queries)
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_block_height ON signatures(block_height)
        ''')
        
        # Create statistics table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS statistics (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                total_signatures INTEGER DEFAULT 0,
                unique_r_values INTEGER DEFAULT 0,
                collisions_found INTEGER DEFAULT 0,
                last_updated DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Initialize statistics if not exists
        cursor.execute('''
            INSERT OR IGNORE INTO statistics (id) VALUES (1)
        ''')
        
        self.conn.commit()
        logger.debug("Database schema initialized")
    
    def add_signature(self, sig: 'ExtractedSignature'):
        """
        Add signature to database for collision detection.
        
        Args:
            sig: ExtractedSignature object from signature extractor
        """
        cursor = self.conn.cursor()
        
        try:
            cursor.execute('''
                INSERT OR IGNORE INTO signatures 
                (txid, input_index, r, s, z, pubkey, address, sighash_type, block_height)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                sig.txid,
                sig.input_index,
                hex(sig.r),  # Store as hex string for exact precision
                hex(sig.s),
                hex(sig.z),
                sig.pubkey,
                sig.address,
                sig.sighash_type,
                sig.block_height
            ))
            
            if cursor.rowcount > 0:
                logger.debug(f"Added signature: {sig.txid}:{sig.input_index}")
            
        except sqlite3.IntegrityError:
            logger.debug(f"Signature already exists: {sig.txid}:{sig.input_index}")
        except Exception as e:
            logger.error(f"Failed to add signature: {e}")
    
    def add_signatures_batch(self, signatures: List['ExtractedSignature']):
        """
        Add multiple signatures in a single transaction (faster).
        
        Args:
            signatures: List of ExtractedSignature objects
        """
        cursor = self.conn.cursor()
        
        data = [
            (
                sig.txid,
                sig.input_index,
                hex(sig.r),
                hex(sig.s),
                hex(sig.z),
                sig.pubkey,
                sig.address,
                sig.sighash_type,
                sig.block_height
            )
            for sig in signatures
        ]
        
        try:
            cursor.executemany('''
                INSERT OR IGNORE INTO signatures 
                (txid, input_index, r, s, z, pubkey, address, sighash_type, block_height)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', data)
            
            self.conn.commit()
            logger.info(f"Added {cursor.rowcount} signatures (batch)")
            
        except Exception as e:
            logger.error(f"Batch insert failed: {e}")
            self.conn.rollback()
    
    def find_collisions(self) -> List[NonceReuseCase]:
        """
        Find all r-value collisions indicating nonce reuse.
        
        Uses SQL GROUP BY to efficiently find duplicate r-values.
        
        Returns:
            List of NonceReuseCase objects with signature pairs
        """
        cursor = self.conn.cursor()
        
        # Find r-values that appear more than once
        cursor.execute('''
            SELECT r, COUNT(*) as count
            FROM signatures
            GROUP BY r
            HAVING count > 1
            ORDER BY count DESC
        ''')
        
        collision_r_values = cursor.fetchall()
        
        logger.info(f"Found {len(collision_r_values)} r-value collisions")
        
        # Create NonceReuseCase objects
        nonce_reuse_cases = []
        
        for row in collision_r_values:
            r_hex = row['r']
            count = row['count']
            
            # Get all signatures with this r-value
            signatures = self.get_signatures_by_r(r_hex)
            
            if len(signatures) < 2:
                continue
            
            # Create case with first two signatures
            # (In reality, could try all pairs for maximum recovery)
            sig1 = signatures[0]
            sig2 = signatures[1]
            
            case = NonceReuseCase(
                r_value=int(r_hex, 16),
                r_value_hex=r_hex,
                signature1=sig1,
                signature2=sig2,
                collision_count=count
            )
            
            nonce_reuse_cases.append(case)
            
            logger.warning(f"NONCE REUSE: r={r_hex[:16]}... "
                         f"(used {count} times)")
        
        # Update statistics
        self._update_statistics()
        
        return nonce_reuse_cases
    
    def get_signatures_by_r(self, r_value: str) -> List[Dict[str, Any]]:
        """
        Retrieve all signatures with given r-value.
        
        Args:
            r_value: The r component as hex string (with 0x prefix)
            
        Returns:
            List of signature dicts
        """
        cursor = self.conn.cursor()
        
        cursor.execute('''
            SELECT txid, input_index, r, s, z, pubkey, address, 
                   sighash_type, block_height
            FROM signatures
            WHERE r = ?
            ORDER BY id
        ''', (r_value,))
        
        rows = cursor.fetchall()
        
        signatures = []
        for row in rows:
            sig = {
                'txid': row['txid'],
                'input_index': row['input_index'],
                'r': int(row['r'], 16),
                's': int(row['s'], 16),
                'z': int(row['z'], 16),
                'pubkey': row['pubkey'],
                'address': row['address'],
                'sighash_type': row['sighash_type'],
                'block_height': row['block_height']
            }
            signatures.append(sig)
        
        return signatures
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get collision detection statistics.
        
        Returns:
            Dict with: total_signatures, unique_r_values, nonce_reuse_cases
        """
        cursor = self.conn.cursor()
        
        # Count total signatures
        cursor.execute('SELECT COUNT(*) as count FROM signatures')
        total_sigs = cursor.fetchone()['count']
        
        # Count unique r-values
        cursor.execute('SELECT COUNT(DISTINCT r) as count FROM signatures')
        unique_r = cursor.fetchone()['count']
        
        # Count collisions (r-values used more than once)
        cursor.execute('''
            SELECT COUNT(*) as count FROM (
                SELECT r
                FROM signatures
                GROUP BY r
                HAVING COUNT(*) > 1
            )
        ''')
        collisions = cursor.fetchone()['count']
        
        stats = {
            'total_signatures': total_sigs,
            'unique_r_values': unique_r,
            'nonce_reuse_cases': collisions,
            'collision_rate': (collisions / unique_r * 100) if unique_r > 0 else 0
        }
        
        return stats
    
    def _update_statistics(self):
        """Update statistics table."""
        stats = self.get_statistics()
        
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE statistics
            SET total_signatures = ?,
                unique_r_values = ?,
                collisions_found = ?,
                last_updated = CURRENT_TIMESTAMP
            WHERE id = 1
        ''', (
            stats['total_signatures'],
            stats['unique_r_values'],
            stats['nonce_reuse_cases']
        ))
        
        self.conn.commit()
    
    def clear_database(self):
        """Clear all signatures (for testing)."""
        cursor = self.conn.cursor()
        cursor.execute('DELETE FROM signatures')
        self.conn.commit()
        logger.warning("Database cleared")
    
    def close(self):
        """Close database connection."""
        self.conn.close()
        logger.debug("Database connection closed")


# Test the collision detector
if __name__ == '__main__':
    import os
    import tempfile
    
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("="*70)
    print("Collision Detector Test")
    print("="*70)
    
    # Create temporary database for testing
    temp_db = os.path.join(tempfile.gettempdir(), 'test_signatures.db')
    
    # Test 1: Database Initialization
    print("\n[Test 1] Database Initialization")
    print("-" * 70)
    
    detector = CollisionDetector(temp_db)
    print(f"✓ Database created: {temp_db}")
    
    # Test 2: Add Test Signatures
    print("\n[Test 2] Adding Test Signatures")
    print("-" * 70)
    
    # Create mock signature class for testing
    from dataclasses import dataclass
    
    @dataclass
    class MockSignature:
        txid: str
        input_index: int
        r: int
        s: int
        z: int
        pubkey: bytes
        address: str
        sighash_type: int
        block_height: int
    
    # Add some test signatures with nonce reuse
    test_r = 0x1234567890abcdef  # Shared r-value (nonce reuse!)
    
    sig1 = MockSignature(
        txid="tx1",
        input_index=0,
        r=test_r,
        s=0x1111,
        z=0xaaaa,
        pubkey=b'\x02' + b'\x00' * 32,
        address="n1test",
        sighash_type=1,
        block_height=100
    )
    
    sig2 = MockSignature(
        txid="tx2",
        input_index=0,
        r=test_r,  # Same r! Nonce reuse!
        s=0x2222,
        z=0xbbbb,
        pubkey=b'\x02' + b'\x00' * 32,
        address="n1test",
        sighash_type=1,
        block_height=101
    )
    
    sig3 = MockSignature(
        txid="tx3",
        input_index=0,
        r=0xfedcba9876543210,  # Different r
        s=0x3333,
        z=0xcccc,
        pubkey=b'\x02' + b'\x00' * 32,
        address="n2test",
        sighash_type=1,
        block_height=102
    )
    
    detector.add_signature(sig1)  # type: ignore
    detector.add_signature(sig2)  # type: ignore
    detector.add_signature(sig3)  # type: ignore
    
    print("✓ Added 3 test signatures (2 with same r)")
    
    # Test 3: Statistics
    print("\n[Test 3] Statistics")
    print("-" * 70)
    
    stats = detector.get_statistics()
    print(f"Total signatures: {stats['total_signatures']}")
    print(f"Unique r-values: {stats['unique_r_values']}")
    print(f"Nonce reuse cases: {stats['nonce_reuse_cases']}")
    
    assert stats['total_signatures'] == 3
    assert stats['unique_r_values'] == 2
    assert stats['nonce_reuse_cases'] == 1
    print("✓ Statistics correct")
    
    # Test 4: Find Collisions
    print("\n[Test 4] Find Collisions")
    print("-" * 70)
    
    collisions = detector.find_collisions()
    print(f"Found {len(collisions)} collision(s)")
    
    for case in collisions:
        print(f"\nNonce reuse detected:")
        print(f"  r-value: {case.r_value_hex}")
        print(f"  Used {case.collision_count} times")
        print(f"  TX1: {case.signature1['txid']}")
        print(f"  TX2: {case.signature2['txid']}")
    
    assert len(collisions) == 1
    print("✓ Collision detection working")
    
    # Cleanup
    detector.close()
    os.remove(temp_db)
    
    print("\n" + "="*70)
    print("Collision Detector: READY")
    print("="*70)
