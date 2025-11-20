# Documentation Index

Complete documentation for ECDSA Nonce Reuse Detector.

---

## 📚 Documentation Files

### Getting Started
- **[README.md](../README.md)** - Project overview, features, installation
- **[QUICKSTART.md](QUICKSTART.md)** - Get started in 5 minutes
- **[IMPLEMENTATION_NOTES.md](IMPLEMENTATION_NOTES.md)** - Technical implementation details

---

## 🎯 Quick Links

### For First-Time Users
1. [Installation Guide](QUICKSTART.md#-installation-2-minutes)
2. [First Scan](QUICKSTART.md#-first-scan-2-minutes)
3. [Expected Results](../README.md#-expected-results)

### For Developers
1. [Project Structure](../README.md#-project-structure)
2. [Implementation Notes](IMPLEMENTATION_NOTES.md)
3. [Testing Guide](#testing)
4. [API Reference](#api-reference)

### For Researchers
1. [Mathematical Foundation](../README.md#-mathematical-foundation)
2. [Success Criteria](../README.md#-success-criteria)
3. [Performance Benchmarks](../README.md#-performance)

---

## 📖 Component Documentation

### Core Components

#### 1. Key Recovery Engine (`src/key_recovery.py`)
**Purpose:** Mathematical core - recovers private keys from nonce reuse

**Key Classes:**
- `KeyRecoveryEngine` - Main recovery engine
- `RecoveredKey` - Data class for recovered keys

**Key Methods:**
```python
recover_private_key(r, s1, z1, s2, z2) -> int
mod_inverse(a, m) -> int
attack_nonce_reuse(sig1, sig2) -> RecoveredKey
```

**Mathematical Basis:**
- Extended Euclidean Algorithm for modular inverse
- Linear algebra for nonce recovery
- Private key derivation from known nonce

**Performance:** <1ms per recovery

---

#### 2. Signature Extractor (`src/signature_extractor.py`)
**Purpose:** Extract ECDSA signatures from Bitcoin transactions

**Key Classes:**
- `SignatureExtractor` - Main extractor
- `ExtractedSignature` - Signature components

**Key Methods:**
```python
extract_from_transaction(tx_data) -> List[ExtractedSignature]
parse_der_signature(der_bytes) -> (r, s, sighash)
calculate_message_hash(tx, input_idx, sighash) -> int
```

**Output:** r, s, z values + public key

---

#### 3. Collision Detector (`src/collision_detector.py`)
**Purpose:** Find duplicate r-values (nonce reuse indicators)

**Key Classes:**
- `CollisionDetector` - SQLite-backed detector
- `NonceReuseCase` - Collision data

**Key Methods:**
```python
add_signature(sig)
find_collisions() -> List[NonceReuseCase]
get_statistics() -> Dict
```

**Database Schema:**
```sql
CREATE TABLE signatures (
    r TEXT PRIMARY KEY,
    s TEXT,
    z TEXT,
    ...
)
CREATE INDEX idx_r ON signatures(r)
```

---

#### 4. Blockchain Scanner (`src/blockchain_scanner.py`)
**Purpose:** Fetch Bitcoin testnet transactions

**Key Classes:**
- `BlockchainScanner` - API client
- `Transaction` - Transaction data

**Key Methods:**
```python
scan_block_range(start, end) -> Iterator[Transaction]
scan_address(address) -> List[Transaction]
get_latest_block_height() -> int
```

**API:** Blockstream testnet API
**Rate Limit:** ~25 requests/minute

---

#### 5. Validator (`src/validator.py`)
**Purpose:** Validate recovered keys, enforce testnet-only

**Key Classes:**
- `KeyValidator` - Validation engine

**Key Methods:**
```python
validate_private_key(privkey, pubkey) -> bool
private_key_to_wif(privkey) -> str
private_key_to_address(privkey) -> str
```

**Safety:** Multiple testnet enforcement layers

---

#### 6. Evidence Logger (`src/logger.py`)
**Purpose:** Generate evidence reports

**Output Formats:**
- JSON (machine-readable)
- CSV (spreadsheet)
- TXT (human-readable)

---

## 🧪 Testing

### Run All Tests
```bash
pytest tests/ -v
```

### Run Specific Component
```bash
pytest tests/test_key_recovery.py -v
```

### Test Coverage
```bash
pytest --cov=src tests/
```

### Component Self-Tests
```bash
python src/key_recovery.py
python src/validator.py
python src/signature_extractor.py
python src/collision_detector.py
python src/blockchain_scanner.py
python src/logger.py
```

---

## 🔧 Configuration

### Config File: `config/config.yaml`

```yaml
# API Configuration
api:
  url: "https://blockstream.info/testnet/api"
  timeout: 30
  rate_limit_delay: 2.5

# Database
database:
  path: "data/signatures/signatures.db"

# Scanning
scanning:
  default_start_block: 2500000
  default_end_block: 2510000

# Safety (DO NOT MODIFY)
safety:
  testnet_only: true
```

---

## 📊 Usage Examples

### Basic Scan
```bash
python src/main.py --start-block 2500000 --end-block 2510000
```

### Custom Config
```bash
python src/main.py --start-block 2500000 --end-block 2500100 --config custom.yaml
```

### Verbose Mode
```bash
python src/main.py --start-block 2500000 --end-block 2500050 --verbose
```

---

## 🎯 Success Metrics

### Technical Metrics
- Signature extraction: >500/sec
- Collision detection: <100ms for 10K signatures
- Key recovery: <1ms per case
- Memory usage: <4GB

### Research Metrics
- Minimum cases: ≥5 nonce reuse detections
- Recovery rate: 100% (when nonce reused)
- Evidence: Blockchain-provable reports

---

## 🛡️ Safety Features

### Testnet-Only Enforcement

**Layer 1: API Validation**
```python
if 'testnet' not in api_url:
    raise ValueError("Non-testnet API blocked")
```

**Layer 2: Address Validation**
```python
if not address.startswith(('m', 'n', 'tb1', '2')):
    raise ValueError("Non-testnet address blocked")
```

**Layer 3: Configuration**
```yaml
safety:
  testnet_only: true  # Hardcoded
  blocked_networks: ["mainnet"]
```

---

## 📈 Performance Optimization

### Database Indexing
```sql
CREATE INDEX idx_r ON signatures(r);  -- Critical for collision detection
```

### Batch Processing
```python
detector.add_signatures_batch(signatures)  # Faster than individual inserts
```

### Rate Limiting
```python
# Avoid API throttling
rate_limit_delay: 2.5  # seconds between requests
```

---

## 🐛 Troubleshooting Guide

### Common Issues

**"API rate limited"**
- Increase `rate_limit_delay` in config
- Scan smaller block ranges
- Space out scans over time

**"No nonce reuse found"**
- Nonce reuse is rare (~0.01% of transactions)
- Scan larger block ranges
- Try different block ranges (2000000-2500000 has more activity)

**"Database locked"**
- Close other processes using the database
- Delete database and rescan

**"Import errors"**
- Activate virtual environment
- Reinstall dependencies: `pip install -r requirements.txt`

---

## 📚 Additional Resources

### External Documentation
- [ECDSA Specification](https://www.secg.org/sec1-v2.pdf)
- [Bitcoin Developer Guide](https://developer.bitcoin.org/)
- [secp256k1 Curve](https://en.bitcoin.it/wiki/Secp256k1)
- [Blockstream API](https://github.com/Blockstream/esplora/blob/master/API.md)

### Academic Papers
- "Nonce Reuse in ECDSA Signatures" - Cryptography research
- "Bitcoin Security Model" - Analysis of cryptographic vulnerabilities

---

## 🤝 Contributing

### Code Style
- Follow PEP 8
- Type hints for function signatures
- Docstrings for all public methods

### Testing
- Write unit tests for new features
- Maintain >80% code coverage
- Test with real testnet data

### Documentation
- Update relevant .md files
- Include usage examples
- Document edge cases

---

## 📄 License & Ethics

### License
Research use only. See LICENSE file.

### Ethical Guidelines
- ✅ Educational research
- ✅ Security auditing (testnet)
- ✅ Academic study
- ❌ Mainnet exploitation
- ❌ Unauthorized access
- ❌ Malicious use

---

## 📞 Support

### Getting Help
1. Check this documentation
2. Review troubleshooting section
3. Check test cases for examples
4. Review source code comments

### Reporting Issues
- Describe expected vs actual behavior
- Include configuration and logs
- Provide reproduction steps

---

**Documentation Version:** 1.0  
**Last Updated:** October 2024  
**Project:** ECDSA Nonce Reuse Detector
