"""
REAL BLOCKCHAIN SCAN - Bitcoin Testnet Nonce Reuse Detection
This script scans REAL Bitcoin testnet blocks looking for REAL nonce reuse cases.

This is the REAL research - finding actual vulnerabilities in the wild!
"""

import sys
import logging
import argparse
from datetime import datetime
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.mempool_scanner import MempoolSpaceScanner
from src.signature_extractor import SignatureExtractor
from src.collision_detector import CollisionDetector
from src.key_recovery import KeyRecoveryEngine
from src.validator import KeyValidator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/real_blockchain_scan.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(
        description='Scan Bitcoin testnet blockchain for REAL nonce reuse'
    )
    parser.add_argument(
        '--start',
        type=int,
        help='Starting block height'
    )
    parser.add_argument(
        '--end',
        type=int,
        help='Ending block height'
    )
    parser.add_argument(
        '--blocks',
        type=int,
        default=100,
        help='Number of blocks to scan (default: 100)'
    )
    parser.add_argument(
        '--recent',
        action='store_true',
        help='Scan most recent blocks'
    )
    
    args = parser.parse_args()
    
    print("="*80)
    print("REAL BLOCKCHAIN SCAN - Bitcoin Testnet Nonce Reuse Detection")
    print("="*80)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Initialize scanner
    logger.info("Initializing Mempool.space scanner...")
    scanner = MempoolSpaceScanner()
    
    # Determine scan range
    if args.start and args.end:
        start_height = args.start
        end_height = args.end
    elif args.recent:
        current_height = scanner.get_current_height()
        if not current_height:
            logger.error("Failed to get current block height")
            return 1
        
        end_height = current_height
        start_height = current_height - args.blocks + 1
        logger.info(f"Scanning {args.blocks} most recent blocks")
    else:
        # Default: scan recent blocks starting from a known good height
        current_height = scanner.get_current_height()
        if not current_height:
            logger.error("Failed to get current block height")
            return 1
        
        # Start from 100 blocks ago
        end_height = current_height - 10  # Leave some buffer
        start_height = end_height - args.blocks + 1
    
    print(f"Scan Range: Block {start_height:,} to {end_height:,}")
    print(f"Total Blocks: {end_height - start_height + 1:,}")
    print()
    
    # Initialize components
    logger.info("Initializing signature extractor...")
    extractor = SignatureExtractor()
    
    logger.info("Initializing collision detector...")
    detector = CollisionDetector()
    
    logger.info("Initializing key recovery...")
    recovery = KeyRecoveryEngine()
    
    logger.info("Initializing validator...")
    validator = KeyValidator(testnet=True)
    
    print("="*80)
    print("STARTING REAL BLOCKCHAIN SCAN")
    print("="*80)
    print()
    
    # Scan statistics
    stats = {
        'blocks_scanned': 0,
        'transactions_processed': 0,
        'signatures_extracted': 0,
        'nonce_reuse_found': 0,
        'keys_recovered': 0,
        'start_time': datetime.now()
    }
    
    try:
        # Scan each block
        for height in range(start_height, end_height + 1):
            logger.info(f"{'='*60}")
            logger.info(f"Scanning Block {height:,}")
            logger.info(f"{'='*60}")
            
            # Get block hash
            block_hash = scanner.get_block_hash(height)
            if not block_hash:
                logger.error(f"Failed to get hash for block {height}")
                continue
            
            # Get transactions
            txids = scanner.get_block_txids(block_hash)
            if not txids:
                logger.warning(f"No transactions in block {height}")
                continue
            
            logger.info(f"Found {len(txids)} transactions in block")
            stats['blocks_scanned'] += 1
            
            # Process each transaction
            for i, txid in enumerate(txids, 1):
                if i % 50 == 0:
                    logger.info(f"  Processing transaction {i}/{len(txids)}...")
                
                # Get transaction JSON data
                tx_data = scanner.get_transaction(txid, height)
                if not tx_data:
                    logger.debug(f"Failed to get transaction {txid[:16]}...")
                    continue
                
                stats['transactions_processed'] += 1
                
                # Extract signatures
                try:
                    signatures = extractor.extract_from_transaction(tx_data)
                    if signatures:
                        stats['signatures_extracted'] += len(signatures)
                        logger.debug(f"Extracted {len(signatures)} signatures from {txid[:16]}...")
                        
                        # Add to detector
                        for sig in signatures:
                            detector.add_signature(sig)
                
                except Exception as e:
                    logger.error(f"Error extracting signatures from {txid[:16]}...: {e}")
                    continue
            
            # Check for collisions after each block
            collisions = detector.find_collisions()
            if collisions:
                logger.info(f"🎯 FOUND {len(collisions)} NONCE REUSE CASES IN BLOCK {height}!")
                stats['nonce_reuse_found'] += len(collisions)
                
                # Attempt key recovery for each collision
                for collision in collisions:
                    logger.info(f"{'─'*60}")
                    logger.info(f"NONCE REUSE DETECTED:")
                    logger.info(f"  r value: {collision['r'][:16]}...")
                    logger.info(f"  Signature 1: {collision['sig1']['txid'][:16]}...")
                    logger.info(f"  Signature 2: {collision['sig2']['txid'][:16]}...")
                    
                    try:
                        # Recover private key
                        recovered = recovery.recover_from_nonce_reuse(
                            collision['sig1'],
                            collision['sig2']
                        )
                        
                        if recovered and recovered.private_key:
                            logger.info(f"✅ PRIVATE KEY RECOVERED!")
                            logger.info(f"  Private Key: {hex(recovered.private_key)}")
                            stats['keys_recovered'] += 1
                            
                            # Validate and derive address
                            pubkey = bytes.fromhex(collision['sig1']['pubkey'])
                            validated = validator.validate_recovered_key(recovered, pubkey)
                            
                            if validated.verified:
                                logger.info(f"✅ KEY VALIDATED!")
                                logger.info(f"  Address: {validated.address}")
                                logger.info(f"  WIF: {validated.private_key_wif}")
                                
                                # Save to results
                                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                                result_file = f"results/REAL_recovered_key_{timestamp}.txt"
                                
                                with open(result_file, 'w') as f:
                                    f.write("="*70 + "\n")
                                    f.write("REAL NONCE REUSE CASE FOUND ON BITCOIN TESTNET\n")
                                    f.write("="*70 + "\n\n")
                                    f.write(f"Block Height: {height}\n")
                                    f.write(f"Block Hash: {block_hash}\n\n")
                                    f.write(f"Transaction 1: {collision['sig1']['txid']}\n")
                                    f.write(f"Transaction 2: {collision['sig2']['txid']}\n\n")
                                    f.write(f"Shared r value: {collision['r']}\n\n")
                                    f.write(f"RECOVERED PRIVATE KEY:\n")
                                    f.write(f"  Hex: {hex(recovered.private_key)}\n")
                                    f.write(f"  WIF: {validated.private_key_wif}\n")
                                    f.write(f"  Address: {validated.address}\n\n")
                                    f.write(f"This is REAL vulnerability found in the wild!\n")
                                
                                logger.info(f"💾 Saved to: {result_file}")
                            else:
                                logger.warning("Key validation failed")
                        else:
                            logger.warning("Key recovery failed")
                    
                    except Exception as e:
                        logger.error(f"Error recovering key: {e}")
                        continue
            
            # Progress update
            progress = (height - start_height + 1) / (end_height - start_height + 1) * 100
            elapsed = (datetime.now() - stats['start_time']).total_seconds()
            
            logger.info(f"")
            logger.info(f"PROGRESS: {progress:.1f}% complete")
            logger.info(f"  Blocks scanned: {stats['blocks_scanned']}")
            logger.info(f"  Transactions: {stats['transactions_processed']}")
            logger.info(f"  Signatures: {stats['signatures_extracted']}")
            logger.info(f"  Nonce reuse: {stats['nonce_reuse_found']}")
            logger.info(f"  Keys recovered: {stats['keys_recovered']}")
            logger.info(f"  Time elapsed: {elapsed/60:.1f} minutes")
            logger.info(f"")
    
    except KeyboardInterrupt:
        logger.warning("")
        logger.warning("Scan interrupted by user")
    
    except Exception as e:
        logger.error(f"Scan error: {e}", exc_info=True)
    
    finally:
        # Final statistics
        stats['end_time'] = datetime.now()
        stats['duration'] = (stats['end_time'] - stats['start_time']).total_seconds()
        
        print()
        print("="*80)
        print("SCAN COMPLETE")
        print("="*80)
        print(f"Duration: {stats['duration']/60:.1f} minutes")
        print(f"Blocks scanned: {stats['blocks_scanned']:,}")
        print(f"Transactions processed: {stats['transactions_processed']:,}")
        print(f"Signatures extracted: {stats['signatures_extracted']:,}")
        print()
        print(f"🎯 NONCE REUSE CASES FOUND: {stats['nonce_reuse_found']}")
        print(f"🔑 PRIVATE KEYS RECOVERED: {stats['keys_recovered']}")
        print()
        
        if stats['keys_recovered'] > 0:
            print("✅ SUCCESS! Found REAL vulnerabilities on Bitcoin testnet!")
            print("📊 This is AUTHENTIC research data for your academic paper!")
        else:
            print("ℹ️  No nonce reuse found in this range")
            print("💡 Try scanning more blocks or different time periods")
        
        print("="*80)
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
