"""
ECDSA Nonce Reuse Detector - Main Orchestrator
Coordinates blockchain scanning, collision detection, and key recovery
"""

import argparse
import logging
import sys
from pathlib import Path
import yaml
from typing import Dict, Any

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from .blockchain_scanner import BlockchainScanner
from .signature_extractor import SignatureExtractor
from .collision_detector import CollisionDetector
from .key_recovery import KeyRecoveryEngine
from .validator import KeyValidator
from .logger import EvidenceLogger

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('logs/scan.log', encoding='utf-8')
    ]
)

# Ensure console output uses UTF-8
import io
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

logger = logging.getLogger(__name__)


class NonceReuseDetector:
    """
    Main orchestrator for ECDSA nonce reuse detection.
    
    Workflow:
        1. Scan blockchain for transactions
        2. Extract ECDSA signatures (r, s, z values)
        3. Detect r-value collisions (duplicate r = nonce reuse)
        4. Recover private keys (instant, deterministic)
        5. Validate and generate evidence
    
    Success Criteria:
        - Find ≥5 nonce reuse cases
        - Recover all detected private keys (100% rate)
        - Generate blockchain-provable evidence
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize detector with configuration.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        
        # Initialize components
        api_url = config.get('api', {}).get('url', 'https://blockstream.info/testnet/api')
        db_path = config.get('database', {}).get('path', 'data/signatures/signatures.db')
        log_dir = config.get('logging', {}).get('log_dir', './logs')
        results_dir = config.get('logging', {}).get('results_dir', './results')
        
        self.scanner = BlockchainScanner(api_url)
        self.extractor = SignatureExtractor()
        self.detector = CollisionDetector(db_path)
        self.recovery = KeyRecoveryEngine()
        self.validator = KeyValidator(testnet=True)
        self.logger = EvidenceLogger(log_dir=log_dir, results_dir=results_dir)
        
        # Stats
        self.stats = {
            'blocks_scanned': 0,
            'transactions_processed': 0,
            'signatures_extracted': 0,
            'nonce_reuse_detected': 0,
            'keys_recovered': 0
        }
        
        logger.info("="*70)
        logger.info("ECDSA NONCE REUSE DETECTOR - Bitcoin Testnet")
        logger.info("="*70)
        logger.info("This tool detects nonce reuse in ECDSA signatures and")
        logger.info("recovers private keys through mathematical attack.")
        logger.info("")
        logger.info("WARNING: TESTNET ONLY - Mainnet operations blocked")
        logger.info("="*70)
    
    def scan(self, start_block: int, end_block: int) -> Dict[str, Any]:
        """
        Execute complete nonce reuse detection scan.
        
        Args:
            start_block: Starting block height
            end_block: Ending block height
            
        Returns:
            Results dictionary with scan statistics and recovered keys
        """
        logger.info("")
        logger.info("="*70)
        logger.info(f"PHASE 1: BLOCKCHAIN SCAN")
        logger.info("="*70)
        logger.info(f"Block range: {start_block} to {end_block}")
        logger.info("")
        
        # Phase 1: Scan blockchain and extract signatures
        try:
            for tx in self.scanner.scan_block_range(start_block, end_block):
                self.stats['transactions_processed'] += 1
                
                # Extract signatures from transaction
                signatures = self.extractor.extract_from_transaction(tx)
                
                # Store signatures in database
                if signatures:
                    self.detector.add_signatures_batch(signatures)
                    self.stats['signatures_extracted'] += len(signatures)
                
                # Progress update every 100 transactions
                if self.stats['transactions_processed'] % 100 == 0:
                    logger.info(f"  Processed {self.stats['transactions_processed']} txs, "
                              f"extracted {self.stats['signatures_extracted']} signatures")
        
        except KeyboardInterrupt:
            logger.warning("\nScan interrupted by user")
        except Exception as e:
            logger.error(f"Scan error: {e}", exc_info=True)
        
        # Get statistics
        db_stats = self.detector.get_statistics()
        logger.info("")
        logger.info("Scan complete:")
        logger.info(f"  Transactions: {self.stats['transactions_processed']}")
        logger.info(f"  Signatures:   {db_stats['total_signatures']}")
        logger.info(f"  Unique r-values: {db_stats['unique_r_values']}")
        
        # Phase 2: Detect collisions
        logger.info("")
        logger.info("="*70)
        logger.info("PHASE 2: COLLISION DETECTION")
        logger.info("="*70)
        logger.info("Searching for duplicate r-values (nonce reuse)...")
        logger.info("")
        
        collisions = self.detector.find_collisions()
        self.stats['nonce_reuse_detected'] = len(collisions)
        
        logger.info(f"Found {len(collisions)} nonce reuse case(s)")
        
        if len(collisions) == 0:
            logger.warning("")
            logger.warning("No nonce reuse detected in this block range.")
            logger.warning("Try scanning more blocks or a different range.")
            logger.warning("")
            
            # Generate empty report
            results = {
                'scan_range': f"{start_block}-{end_block}",
                'signatures_extracted': db_stats['total_signatures'],
                'nonce_reuse_cases': 0,
                'keys_recovered': 0,
                'recovery_rate': '0/0',
                'recovered_keys': []
            }
            
            self.logger.generate_report(results)
            return results
        
        # Phase 3: Recover private keys
        logger.info("")
        logger.info("="*70)
        logger.info("PHASE 3: PRIVATE KEY RECOVERY")
        logger.info("="*70)
        logger.info("Applying mathematical attack to recover private keys...")
        logger.info("")
        
        recovered_keys = []
        
        for idx, case in enumerate(collisions, 1):
            logger.info(f"[{idx}/{len(collisions)}] Processing nonce reuse case...")
            logger.info(f"  r-value: {case.r_value_hex[:16]}...")
            logger.info(f"  TX1: {case.signature1['txid']}")
            logger.info(f"  TX2: {case.signature2['txid']}")
            
            try:
                # Recover private key
                recovered = self.recovery.attack_nonce_reuse(
                    case.signature1,
                    case.signature2
                )
                
                # Validate recovered key
                recovered = self.validator.validate_recovered_key(
                    recovered,
                    case.signature1['pubkey']
                )
                
                if recovered.verified:
                    recovered_keys.append(recovered)
                    self.stats['keys_recovered'] += 1
                    
                    logger.info("  ✓ KEY RECOVERED!")
                    logger.info(f"    Address: {recovered.address}")
                    logger.info(f"    WIF: {recovered.private_key_wif}")
                    logger.info("")
                else:
                    logger.error("  ✗ Validation failed")
            
            except Exception as e:
                logger.error(f"  ✗ Recovery failed: {e}")
                continue
        
        # Phase 4: Generate evidence
        logger.info("="*70)
        logger.info("PHASE 4: EVIDENCE GENERATION")
        logger.info("="*70)
        
        results = {
            'scan_range': f"{start_block}-{end_block}",
            'signatures_extracted': db_stats['total_signatures'],
            'nonce_reuse_cases': len(collisions),
            'keys_recovered': len(recovered_keys),
            'recovery_rate': f"{len(recovered_keys)}/{len(collisions)}",
            'recovered_keys': recovered_keys
        }
        
        report_files = self.logger.generate_report(results)
        
        logger.info(f"Evidence report generated:")
        for format_type, path in report_files.items():
            logger.info(f"  {format_type.upper()}: {path}")
        
        # Phase 5: Final summary
        logger.info("")
        logger.info("="*70)
        logger.info("SCAN COMPLETE")
        logger.info("="*70)
        logger.info(f"Transactions scanned:   {self.stats['transactions_processed']}")
        logger.info(f"Signatures analyzed:    {db_stats['total_signatures']}")
        logger.info(f"Nonce reuse detected:   {len(collisions)}")
        logger.info(f"Private keys recovered: {len(recovered_keys)}")
        
        if len(collisions) > 0:
            recovery_percent = (len(recovered_keys) / len(collisions)) * 100
            logger.info(f"Recovery success rate:  {recovery_percent:.0f}%")
        
        logger.info("="*70)
        
        # Success criteria check
        success_criteria_met = len(recovered_keys) >= 5
        
        if success_criteria_met:
            logger.info("")
            logger.info("✓ SUCCESS CRITERIA MET: ≥5 nonce reuse cases found and resolved")
            logger.info("")
        elif len(collisions) > 0:
            logger.warning("")
            logger.warning(f"Partial success: {len(recovered_keys)} cases found "
                         f"(target: ≥5)")
            logger.warning("")
        
        return results


def load_config(config_path: str) -> Dict[str, Any]:
    """Load configuration from YAML file."""
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    return config


def main():
    """Command-line interface."""
    parser = argparse.ArgumentParser(
        description='ECDSA Nonce Reuse Detector - Bitcoin Testnet',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scan specific block range
  python main.py --start-block 2500000 --end-block 2510000
  
  # Use custom config
  python main.py --start-block 2500000 --end-block 2500100 --config custom.yaml
  
  # Verbose logging
  python main.py --start-block 2500000 --end-block 2500050 --verbose

WARNING: This tool is for testnet security research only.
        """
    )
    
    parser.add_argument(
        '--start-block',
        type=int,
        help='Starting block height'
    )
    parser.add_argument(
        '--end-block',
        type=int,
        help='Ending block height'
    )
    parser.add_argument(
        '--config',
        default='config/config.yaml',
        help='Path to configuration file (default: config/config.yaml)'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    # Set log level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Load config
    try:
        config = load_config(args.config)
    except FileNotFoundError:
        logger.error(f"Config file not found: {args.config}")
        logger.info("Using default configuration...")
        config = {
            'api': {'url': 'https://blockstream.info/testnet/api'},
            'database': {'path': 'data/signatures/signatures.db'},
            'logging': {'log_dir': './logs', 'results_dir': './results'}
        }
    except Exception as e:
        logger.error(f"Failed to load config: {e}")
        return 1
    
    # Get block range
    if args.start_block and args.end_block:
        start_block: int = args.start_block
        end_block: int = args.end_block
    else:
        # Use defaults from config
        start_block = int(config.get('scanning', {}).get('default_start_block', 2500000))
        end_block = int(config.get('scanning', {}).get('default_end_block', 2510000))
        
        logger.info(f"Using default block range from config: "
                   f"{start_block} to {end_block}")
    
    # Validate block range
    if start_block >= end_block:
        logger.error("Invalid block range: start_block must be < end_block")
        return 1
    
    if end_block - start_block > 10000:
        logger.warning(f"Large block range: {end_block - start_block} blocks")
        logger.warning("This may take a long time due to API rate limits.")
    
    # Create detector
    try:
        detector = NonceReuseDetector(config)
    except Exception as e:
        logger.error(f"Failed to initialize detector: {e}")
        return 1
    
    # Run scan
    try:
        results = detector.scan(start_block, end_block)
    except Exception as e:
        logger.error(f"Scan failed: {e}", exc_info=True)
        return 1
    
    # Exit with status
    if results['keys_recovered'] >= 5:
        logger.info("")
        logger.info("✓ Mission accomplished: ≥5 nonce reuse cases identified and resolved")
        return 0
    else:
        logger.info("")
        logger.info(f"Scan complete: {results['keys_recovered']} cases found")
        logger.info("Consider scanning more blocks to find additional cases.")
        return 0


if __name__ == '__main__':
    sys.exit(main())
