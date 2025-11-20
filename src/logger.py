"""
Evidence Logger for ECDSA Nonce Reuse Detector
Generates detailed reports with blockchain proofs
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime
import csv
from .signature_extractor import ExtractedSignature

logger = logging.getLogger(__name__)


class EvidenceLogger:
    """
    Generate evidence reports for nonce reuse detection and key recovery.
    
    Output formats:
        - JSON: Machine-readable results
        - CSV: Spreadsheet-compatible
        - TXT: Human-readable report
    """
    
    def __init__(self, log_dir: str = './logs', results_dir: str = './results'):
        """
        Initialize evidence logger.
        
        Args:
            log_dir: Directory for scan logs
            results_dir: Directory for evidence reports
        """
        self.log_dir = Path(log_dir)
        self.results_dir = Path(results_dir)
        
        # Create directories
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.results_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate timestamp for this scan
        self.scan_id = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        logger.info(f"Evidence Logger initialized (scan_id: {self.scan_id})")
    
    def log_signature_extracted(self, sig: 'ExtractedSignature'):
        """
        Log extracted signature to scan log.
        
        Args:
            sig: ExtractedSignature object
        """
        # Could write to a detailed log file if needed
        pass
    
    def generate_report(self, results: Dict[str, Any]) -> Dict[str, str]:
        """
        Generate comprehensive evidence report.
        
        Args:
            results: Dictionary with scan results:
                - scan_range: Block range scanned
                - signatures_extracted: Count
                - nonce_reuse_cases: Count
                - keys_recovered: Count
                - recovery_rate: Percentage
                - recovered_keys: List of RecoveredKey objects
                
        Returns:
            Dict with paths to generated reports
        """
        logger.info("Generating evidence report...")
        
        report_files = {}
        
        # Generate JSON report
        json_path = self._generate_json_report(results)
        report_files['json'] = str(json_path)
        
        # Generate CSV report
        csv_path = self._generate_csv_report(results)
        report_files['csv'] = str(csv_path)
        
        # Generate text report
        txt_path = self._generate_text_report(results)
        report_files['txt'] = str(txt_path)
        
        logger.info(f"Evidence report generated: {txt_path}")
        
        return report_files
    
    def _generate_json_report(self, results: Dict[str, Any]) -> Path:
        """Generate machine-readable JSON report."""
        json_path = self.results_dir / f'report_{self.scan_id}.json'
        
        # Prepare data
        report_data = {
            'scan_id': self.scan_id,
            'timestamp': datetime.now().isoformat(),
            'scan_range': results.get('scan_range', ''),
            'statistics': {
                'signatures_extracted': results.get('signatures_extracted', 0),
                'nonce_reuse_cases': results.get('nonce_reuse_cases', 0),
                'keys_recovered': results.get('keys_recovered', 0),
                'recovery_rate': results.get('recovery_rate', '0/0')
            },
            'recovered_keys': []
        }
        
        # Add recovered keys
        for key in results.get('recovered_keys', []):
            key_data = {
                'private_key_hex': key.private_key_hex,
                'private_key_wif': key.private_key_wif,
                'address': key.address,
                'r_value': hex(key.r_value),
                'signature1_txid': key.sig1_txid,
                'signature2_txid': key.sig2_txid,
                'verified': key.verified,
                'recovery_time_ms': key.recovery_time_ms
            }
            report_data['recovered_keys'].append(key_data)
        
        # Write JSON
        with open(json_path, 'w') as f:
            json.dump(report_data, f, indent=2)
        
        logger.debug(f"JSON report: {json_path}")
        return json_path
    
    def _generate_csv_report(self, results: Dict[str, Any]) -> Path:
        """Generate spreadsheet-compatible CSV report."""
        csv_path = self.results_dir / f'recovered_keys_{self.scan_id}.csv'
        
        # CSV headers
        headers = [
            'Address',
            'Private Key (WIF)',
            'Private Key (Hex)',
            'R-Value',
            'TX1 (with r)',
            'TX2 (with r)',
            'Verified',
            'Recovery Time (ms)'
        ]
        
        # Write CSV
        with open(csv_path, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            
            for key in results.get('recovered_keys', []):
                row = [
                    key.address,
                    key.private_key_wif,
                    key.private_key_hex,
                    hex(key.r_value),
                    key.sig1_txid,
                    key.sig2_txid,
                    'Yes' if key.verified else 'No',
                    f"{key.recovery_time_ms:.3f}"
                ]
                writer.writerow(row)
        
        logger.debug(f"CSV report: {csv_path}")
        return csv_path
    
    def _generate_text_report(self, results: Dict[str, Any]) -> Path:
        """Generate human-readable text report."""
        txt_path = self.results_dir / f"report_{self.scan_id}.txt"
        
        with open(txt_path, 'w', encoding='utf-8') as f:
            # Header
            f.write("="*70 + "\n")
            f.write("ECDSA NONCE REUSE DETECTION REPORT\n")
            f.write("="*70 + "\n\n")
            
            # Scan info
            f.write(f"Scan ID: {self.scan_id}\n")
            f.write(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Block Range: {results.get('scan_range', 'N/A')}\n")
            f.write("\n")
            
            # Statistics
            f.write("-"*70 + "\n")
            f.write("STATISTICS\n")
            f.write("-"*70 + "\n")
            f.write(f"Signatures Extracted:  {results.get('signatures_extracted', 0):,}\n")
            f.write(f"Nonce Reuse Detected:  {results.get('nonce_reuse_cases', 0)}\n")
            f.write(f"Private Keys Recovered: {results.get('keys_recovered', 0)}\n")
            f.write(f"Recovery Rate:         {results.get('recovery_rate', '0/0')} "
                   f"(100% when nonce reused)\n")
            f.write("\n")
            
            # Recovered keys
            recovered_keys = results.get('recovered_keys', [])
            
            if recovered_keys:
                f.write("-"*70 + "\n")
                f.write("RECOVERED PRIVATE KEYS\n")
                f.write("-"*70 + "\n\n")
                
                for idx, key in enumerate(recovered_keys, 1):
                    f.write(f"[{idx}] NONCE REUSE CASE\n")
                    f.write(f"{'─'*70}\n")
                    f.write(f"Address:           {key.address}\n")
                    f.write(f"Private Key (WIF): [REDACTED_PRIVATE_KEY]
                    f.write(f"Private Key (Hex): {key.private_key_hex}\n")
                    f.write(f"\n")
                    f.write(f"R-Value (reused):  {hex(key.r_value)}\n")
                    f.write(f"Signature 1 (TX):  {key.sig1_txid}\n")
                    f.write(f"Signature 2 (TX):  {key.sig2_txid}\n")
                    f.write(f"\n")
                    f.write(f"Verified:          {'✓ Yes' if key.verified else '✗ No'}\n")
                    f.write(f"Recovery Time:     {key.recovery_time_ms:.3f} ms\n")
                    f.write(f"\n")
                    f.write(f"Blockchain Proof:\n")
                    f.write(f"  https://blockstream.info/testnet/tx/{key.sig1_txid}\n")
                    f.write(f"  https://blockstream.info/testnet/tx/{key.sig2_txid}\n")
                    f.write("\n" + "="*70 + "\n\n")
            else:
                f.write("-"*70 + "\n")
                f.write("No nonce reuse cases detected in this scan.\n")
                f.write("-"*70 + "\n\n")
            
            # Footer
            f.write("\n")
            f.write("MATHEMATICAL BASIS\n")
            f.write("-"*70 + "\n")
            f.write("When ECDSA signatures share the same r-value, they used the same\n")
            f.write("nonce k. This allows instant private key recovery via linear algebra:\n")
            f.write("\n")
            f.write("  1. Recover nonce:      k = (z₁ - z₂) × (s₁ - s₂)⁻¹ mod n\n")
            f.write("  2. Recover private key: d = (s × k - z) × r⁻¹ mod n\n")
            f.write("\n")
            f.write("Success rate: 100% (mathematical certainty when nonce reused)\n")
            f.write("="*70 + "\n")
        
        logger.debug(f"Text report: {txt_path}")
        return txt_path


# Test the evidence logger
if __name__ == '__main__':
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("="*70)
    print("Evidence Logger Test")
    print("="*70)
    
    # Test: Generate Sample Report
    print("\n[Test] Generate Sample Report")
    print("-" * 70)
    
    evidence_logger = EvidenceLogger('./logs', './results')
    
    # Mock recovered key for testing
    from dataclasses import dataclass
    
    @dataclass
    class MockRecoveredKey:
        private_key: int
        private_key_hex: str
        private_key_wif: str
        address: str
        r_value: int
        sig1_txid: str
        sig2_txid: str
        verified: bool
        recovery_time_ms: float
    
    mock_key = MockRecoveredKey(
        private_key=0xc477f9f65c22cce20657faa5b2d1d8122336f851a508a1ed04e479c34985bf96,
        private_key_hex="c477f9f65c22cce20657faa5b2d1d8122336f851a508a1ed04e479c34985bf96",
        private_key_wif="cVexampleWIF123456789",
        address="n1exampleAddress",
        r_value=0x1234567890abcdef,
        sig1_txid="abc123" * 10,
        sig2_txid="def456" * 10,
        verified=True,
        recovery_time_ms=0.842
    )
    
    test_results = {
        'scan_range': '2500000-2510000',
        'signatures_extracted': 50000,
        'nonce_reuse_cases': 5,
        'keys_recovered': 5,
        'recovery_rate': '5/5',
        'recovered_keys': [mock_key]
    }
    
    report_files = evidence_logger.generate_report(test_results)
    
    print(f"✓ JSON report: {report_files['json']}")
    print(f"✓ CSV report:  {report_files['csv']}")
    print(f"✓ Text report: {report_files['txt']}")
    
    print("\n" + "="*70)
    print("Evidence Logger: READY")
    print("="*70)
