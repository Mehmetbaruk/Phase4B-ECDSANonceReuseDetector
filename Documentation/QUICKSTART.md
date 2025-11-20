# QUICKSTART GUIDE

Get started with ECDSA Nonce Reuse Detector in 5 minutes.

---

## 🚀 Installation (2 minutes)

### Windows

```powershell
# 1. Download or clone the project
cd ecdsa-nonce-reuse-detector

# 2. Run installation
.\install.bat

# 3. Activate environment
venv\Scripts\activate
```

### Linux/macOS

```bash
# 1. Download or clone the project
cd ecdsa-nonce-reuse-detector

# 2. Run installation
chmod +x install.sh
./install.sh

# 3. Activate environment
source venv/bin/activate
```

---

## 🧪 Test Installation (1 minute)

```bash
# Run component tests
.\run_test.bat          # Windows
# OR
./run_test.sh           # Linux/macOS

# Expected output:
# ✓ Key Recovery Engine: READY
# ✓ Validator: READY
# ✓ Signature Extractor: READY
# ✓ Collision Detector: READY
# ✓ Blockchain Scanner: READY
```

---

## 🎯 First Scan (2 minutes)

### Small Test Scan (10 blocks, ~30 seconds)

```bash
cd src
python main.py --start-block 2500000 --end-block 2500010
```

**What happens:**
1. Fetches 10 blocks from Bitcoin testnet
2. Extracts ECDSA signatures
3. Searches for nonce reuse
4. Recovers any vulnerable private keys
5. Generates evidence report

**Expected output:**
```
==================================================================
ECDSA NONCE REUSE DETECTOR
==================================================================

PHASE 1: BLOCKCHAIN SCAN
Block range: 2500000 to 2500010
  Processed 50 txs, extracted 125 signatures

PHASE 2: COLLISION DETECTION
Found 0-1 nonce reuse case(s)

PHASE 3: PRIVATE KEY RECOVERY (if found)
✓ KEY RECOVERED!
  Address: n1...
  WIF: cT...

SCAN COMPLETE
Private keys recovered: 0-1
```

---

## 📊 Larger Scan (Recommended)

For research-grade results (3-4 hours):

```bash
python main.py --start-block 2500000 --end-block 2510000
```

**What to expect:**
- ~100,000 transactions scanned
- ~5-15 nonce reuse cases found
- 100% recovery rate on detected cases
- Detailed evidence report generated

---

## 📁 Check Results

After scan completes:

```
results/
├── report_20241020_143022.json    # Machine-readable
├── report_20241020_143022.txt     # Human-readable
└── recovered_keys_20241020_143022.csv  # Spreadsheet
```

**View text report:**
```bash
# Windows
type results\report_*.txt

# Linux/macOS
cat results/report_*.txt
```

---

## 🔍 Example Output

```
==================================================================
RECOVERED PRIVATE KEYS
==================================================================

[1] NONCE REUSE CASE
──────────────────────────────────────────────────────────────────
Address:           n1Ke8nPAhKfGxC3dS2Lr5B9wT4m...
Private Key (WIF): [REDACTED_PRIVATE_KEY]
Private Key (Hex): c477f9f65c22cce20657faa5b2...

R-Value (reused):  0x00d47ce4c025c35ec440bc...
Signature 1 (TX):  abc123def456...
Signature 2 (TX):  789xyz012...

Verified:          ✓ Yes
Recovery Time:     0.842 ms

Blockchain Proof:
  https://blockstream.info/testnet/tx/abc123def456...
  https://blockstream.info/testnet/tx/789xyz012...
```

---

## ⚙️ Configuration

Edit `config/config.yaml` to customize:

```yaml
scanning:
  default_start_block: 2500000
  default_end_block: 2510000

api:
  rate_limit_delay: 2.5  # Seconds between requests
  
logging:
  log_level: "INFO"      # DEBUG for verbose
```

---

## 🛠️ Troubleshooting

### "API rate limited"
**Solution:** Increase `rate_limit_delay` in config, or scan smaller ranges

### "No nonce reuse found"
**Solution:** Scan more blocks (larger range), nonce reuse is rare (~0.01%)

### "Python not found"
**Solution:** Install Python 3.8+ from python.org, add to PATH

---

## 📚 Next Steps

- **Full Documentation:** See `Documentation/INDEX.md`
- **Implementation Details:** See `IMPLEMENTATION_NOTES.md`
- **Run Tests:** `pytest tests/ -v`
- **Custom Config:** Copy `config/config.example.yaml` to `config.yaml`

---

## 🎯 Success Criteria

For research completion:
- ✅ Scan ≥100,000 transactions
- ✅ Find ≥5 nonce reuse cases
- ✅ 100% recovery rate
- ✅ Generate evidence reports

**Estimated time:** 3-4 hours for full scan (API rate limited)

---

**Ready? Start scanning! 🚀**

```bash
python src/main.py --start-block 2500000 --end-block 2510000
```
