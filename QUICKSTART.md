# ECDSA Nonce Reuse Detector - Quick Start Guide

## What is This?

This tool detects when Bitcoin ECDSA signatures reuse nonces (random values) and instantly recovers private keys through mathematical attack.

**Attack Type:** Deterministic (not probabilistic)  
**Speed:** Instant (<1ms per recovery)  
**Success Rate:** 100% when nonce reused  
**Safety:** Testnet only (mainnet blocked)

---

## Mathematical Foundation

When two ECDSA signatures share the same r-value, they used the same nonce `k`.

**Recovery Formulas:**
```
1. Recover nonce:      k = (z₁ - z₂) × (s₁ - s₂)⁻¹ mod n
2. Recover privkey:    d = (s × k - z) × r⁻¹ mod n
```

**Why This Works:**
- ECDSA signature: `s = k⁻¹(z + r·d) mod n`
- Two signatures with same `k` create linear equations
- Linear algebra solves for private key `d`

---

## Installation

```powershell
# Windows
cd ecdsa-nonce-reuse-detector
.\install.bat
venv\Scripts\activate

# Linux/Mac
chmod +x install.sh
./install.sh
source venv/bin/activate
```

---

## Usage

### 1. Run Tests First
```powershell
# Test mathematical core
python src/key_recovery.py

# Test collision detection
python src/collision_detector.py

# Test validation
python src/validator.py

# Integration test
python tests/test_integration.py

# Unit tests
python -m pytest tests/test_key_recovery.py -v
```

### 2. Scan Blockchain

```powershell
# Small range (recommended for testing)
python src/main.py --start-block 2500000 --end-block 2500100

# Larger range
python src/main.py --start-block 2500000 --end-block 2510000

# With verbose logging
python src/main.py --start-block 2500000 --end-block 2500100 --verbose
```

---

## What to Expect

### Nonce Reuse is Rare
- ~0.01% of transactions (historically)
- May need to scan 10,000+ transactions
- Modern wallets use deterministic nonces (RFC 6979)

### When Found
- **Instant recovery** (< 1ms)
- **100% success rate**
- Blockchain-provable evidence

### Output
```
Found 5 nonce reuse cases
Recovered 5 private keys (100% success rate)

Reports generated:
  JSON: results/report_20251020_055117.json
  TXT:  results/report_20251020_055117.txt
  CSV:  results/report_20251020_055117.csv
```

---

## Understanding Results

### Recovered Key Information
- **Private Key (hex):** Raw 256-bit number
- **WIF:** Wallet Import Format (starts with 'c' for testnet)
- **Address:** Bitcoin testnet address (starts with 'm' or 'n')
- **TXIDs:** The two transactions with nonce reuse

### Example
```
Private Key: 0x2edf6cf21e6aceddef717148057ac63018a5ba55c1c018d0b231bb9ac3ce49f1
WIF: cP9pHnxFCvCWSgw8iVriSksYgXiDNo27gjSGggY8DKFLgAoViu4d
Address: mw1csf3m4F3q9h3qvsizfcmACKiuxTC472
```

---

## Project Structure

```
ecdsa-nonce-reuse-detector/
├── src/
│   ├── key_recovery.py         # Core mathematical attack
│   ├── collision_detector.py   # R-value collision detection
│   ├── validator.py            # Key validation
│   ├── signature_extractor.py  # Parse ECDSA signatures
│   ├── blockchain_scanner.py   # Fetch transactions
│   ├── logger.py               # Evidence generation
│   └── main.py                 # Orchestrator
├── tests/
│   ├── test_key_recovery.py    # Unit tests
│   └── test_integration.py     # Integration test
├── config/
│   └── config.yaml             # Configuration
├── data/signatures/            # Signature database
├── logs/                       # Scan logs
└── results/                    # Evidence reports
```

---

## Configuration

Edit `config/config.yaml`:

```yaml
api:
  url: "https://blockstream.info/testnet/api"
  
database:
  path: "data/signatures/signatures.db"
  
scanning:
  default_start_block: 2500000
  default_end_block: 2510000
  
logging:
  log_dir: "./logs"
  results_dir: "./results"
```

---

## Troubleshooting

### "No nonce reuse detected"
- Normal! Nonce reuse is rare
- Try scanning more blocks
- Modern wallets use deterministic nonces (no reuse)

### "API request failed"
- Rate limiting - add delays
- Network issues - check connectivity
- Try different block range

### "Signature extraction failed"
- Complex script type not supported
- Try different blocks
- Check transaction format

### "Private key validation failed"
- Try both k and -k candidates (already implemented)
- Check signature parsing
- Verify test vectors

---

## Performance Tips

1. **Start Small**
   - Scan 100-1000 blocks initially
   - Verify extraction accuracy
   - Then scale up

2. **Database Management**
   - Clear database between large scans
   - Index on r-values for performance
   - Use batch inserts

3. **API Considerations**
   - Respect rate limits (default: 1 req/sec)
   - Implement caching
   - Use retry logic

---

## Security Notes

⚠️ **TESTNET ONLY**
- Mainnet operations are blocked in code
- Address prefix validation enforced
- API URL validation enforced

✅ **Safety Controls**
- Configuration validation
- Network parameter hardcoding
- Multi-layer enforcement

---

## Success Criteria

**Technical:**
- ✅ All 10 unit tests pass
- ✅ Integration test passes
- ✅ Mathematical formulas verified

**Research:**
- ⏳ Find ≥5 nonce reuse cases
- ⏳ Recover all detected private keys (100%)
- ⏳ Generate blockchain-provable evidence

---

## Key Commands Reference

```powershell
# Activate environment
venv\Scripts\activate

# Run tests
python -m pytest tests/ -v

# Scan blockchain
python src/main.py --start-block <START> --end-block <END>

# Test individual components
python src/key_recovery.py
python src/collision_detector.py
python src/validator.py

# Check database
sqlite3 data/signatures/signatures.db "SELECT COUNT(*) FROM signatures;"
```

---

## Mathematical Verification

To verify the recovery formulas are correct:

```python
from src.key_recovery import KeyRecoveryEngine

engine = KeyRecoveryEngine()

# Known test case (PlayStation 3)
r  = 0xd47ce4c025c35ec440bc81d99834a624875161a26bf56ef7fdc0f5d52f843ad1
s1 = 0x44e1ff2dfd8102cf7a47c21d5c9fd5701610d04953c6836596b4fe9dd2f53e3e
z1 = 0xc0e2d0a89a348de88fda08211c70d1d7e52ccef2eb9459911bf977d587784c6e
s2 = 0x9a5f1c75e461d7ceb1cf3cab9013eb2dc85b8d3196b9f8ca8e1e9e6dd75cf58c
z2 = 0x17b0f41c8c337ac1e18c98759e83a8cccbc368dd9d89e5f03cb633c265fd0ddc

# Recover
privkey = engine.recover_private_key(r, s1, z1, s2, z2)
print(f"Recovered: {hex(privkey)}")
```

---

## Next Steps

1. ✅ Run all tests (complete)
2. ✅ Verify mathematical correctness (complete)
3. ⏳ Scan testnet for real cases
4. ⏳ Achieve ≥5 successful recoveries
5. ⏳ Generate evidence reports

---

## Support

For issues or questions:
1. Check `VALIDATION_REPORT.md` for test results
2. Review `Documentation/` for detailed specs
3. Check logs in `logs/scan.log`

---

**Status:** Ready for validation  
**Last Updated:** October 20, 2025  
**Version:** 1.0.0
