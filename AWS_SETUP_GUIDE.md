# AWS CLOUD SETUP GUIDE - ECDSA Nonce Reuse Detector

**Date**: October 20, 2025  
**Your Credits**: $100 AWS Free Credits  
**Expected Cost**: $0-5 for this entire project  
**Setup Time**: 1-2 hours  
**Scan Duration**: 16-20 hours (runs unattended)

---

## 🎯 WHAT WE'RE GOING TO DO

1. ✅ Launch AWS EC2 instance (virtual server in cloud)
2. ✅ Install Python and dependencies
3. ✅ Upload your project files
4. ✅ Run 1,000 block scan safely (no laptop overheating!)
5. ✅ Download results
6. ✅ Shut down instance (stop charges)

**Total cost with $100 credit**: Essentially **FREE**! ✨

---

## 📋 STEP-BY-STEP INSTRUCTIONS

### STEP 1: Launch EC2 Instance (Virtual Server)

#### 1.1 Log into AWS Console
1. Go to: https://console.aws.amazon.com/
2. Sign in with your AWS account
3. **Region**: Top-right corner, select closest region to you:
   - **Europe**: `eu-central-1` (Frankfurt) or `eu-west-1` (Ireland)
   - **US**: `us-east-1` (N. Virginia)
   - **Asia**: `ap-southeast-1` (Singapore)

#### 1.2 Navigate to EC2
1. In AWS Console search bar (top), type: **EC2**
2. Click **EC2** (Virtual Servers in the Cloud)
3. Click **Launch Instance** (big orange button)

#### 1.3 Configure Instance

**Name and Tags**:
```
Name: ecdsa-nonce-scanner
```

**Application and OS Images (AMI)**:
- Click: **Ubuntu**
- Select: **Ubuntu Server 22.04 LTS (HVM), SSD Volume Type**
- Architecture: **64-bit (x86)**
- ✅ This is FREE TIER eligible

**Instance Type**:
- Select: **t2.small** (1 vCPU, 2 GB RAM) - RECOMMENDED
  - Cost: ~$0.023/hour = ~$0.55/day
  - Perfect for our CPU-intensive task
  
- OR: **t2.micro** (1 vCPU, 1 GB RAM) - FREE TIER
  - Cost: FREE for 750 hours/month (first 12 months)
  - Slower but free
  - May take 24-30 hours instead of 16-20 hours

**My Recommendation**: Use **t2.small** ($0.55/day × 1 day = $0.55 total)
- You have $100 credit, so $0.55 is nothing
- Faster CPU = finishes sooner
- Better for intensive cryptographic operations

**Key Pair (login)**:
- Click: **Create new key pair**
- Key pair name: `ecdsa-scanner-key`
- Key pair type: **RSA**
- Private key file format: **`.pem`** (for SSH)
- Click: **Create key pair**
- **IMPORTANT**: File downloads automatically to your Downloads folder
- **MOVE IT**: Copy `ecdsa-scanner-key.pem` to your project folder:
  ```powershell
  # In PowerShell on your laptop:
  Move-Item "$env:USERPROFILE\Downloads\ecdsa-scanner-key.pem" "d:\OzelProje2\Round 3\Coding\Phase4B\ecdsa-nonce-reuse-detector\"
  ```

**Network Settings**:
- Click: **Edit** (top right of Network settings)
- Auto-assign public IP: **Enable**
- Firewall (security groups): **Create security group**
  - Security group name: `ecdsa-scanner-sg`
  - Description: `SSH access for ECDSA scanner`
  - Inbound rules:
    - Rule 1: **SSH** (port 22) from **My IP** (automatically fills your IP)
    - ✅ This allows only YOU to connect

**Storage (volumes)**:
- Root volume:
  - Size: **30 GiB** (free tier allows up to 30GB)
  - Volume type: **gp3** (General Purpose SSD)
  - ✅ Enough space for caching + results

**Advanced Details**:
- Leave as default (scroll down if needed)

#### 1.4 Launch Instance
1. Review summary on right side
2. Click: **Launch Instance** (orange button)
3. Wait ~2 minutes for instance to start
4. Click: **View Instances**

#### 1.5 Get Instance Details
1. Find your instance: `ecdsa-nonce-scanner`
2. Wait for **Instance State**: `Running` (green)
3. Wait for **Status check**: `2/2 checks passed` (~5 minutes)
4. **Copy Public IP address**: Something like `3.123.45.67`
   - You'll need this to connect!

---

### STEP 2: Connect to Your AWS Instance

#### 2.1 Prepare SSH Key (Windows PowerShell)

```powershell
# Navigate to project folder
cd "d:\OzelProje2\Round 3\Coding\Phase4B\ecdsa-nonce-reuse-detector"

# Verify key file exists
dir ecdsa-scanner-key.pem

# If using WSL or Git Bash (recommended for SSH):
# You may need to install OpenSSH client
```

#### 2.2 Connect via SSH

**Option A: Using PowerShell** (Windows 10/11 has built-in SSH)
```powershell
# Set key permissions (important!)
icacls ecdsa-scanner-key.pem /inheritance:r
icacls ecdsa-scanner-key.pem /grant:r "$($env:USERNAME):(R)"

# Connect to instance (replace with YOUR public IP)
ssh -i ecdsa-scanner-key.pem ubuntu@3.123.45.67
```

**Option B: Using AWS Console Session Manager** (if SSH doesn't work)
1. In EC2 console, select your instance
2. Click: **Connect** (top button)
3. Click: **Session Manager** tab
4. Click: **Connect**
- Opens browser-based terminal (no SSH needed!)

**First time connecting**:
- You'll see warning: "authenticity of host can't be established"
- Type: `yes` and press Enter

**You should see**:
```
Welcome to Ubuntu 22.04.3 LTS
...
ubuntu@ip-172-31-xx-xx:~$
```

**✅ You're now inside your AWS cloud server!**

---

### STEP 3: Set Up Environment on AWS

#### 3.1 Update System
```bash
# Update package list
sudo apt update

# Upgrade installed packages (optional but recommended)
sudo apt upgrade -y
```

#### 3.2 Install Python and Dependencies
```bash
# Install Python 3 and pip
sudo apt install python3 python3-pip python3-venv git -y

# Verify installation
python3 --version  # Should show: Python 3.10.x or 3.11.x
pip3 --version
```

#### 3.3 Create Project Directory
```bash
# Create working directory
mkdir -p ~/ecdsa-scanner
cd ~/ecdsa-scanner
```

---

### STEP 4: Upload Your Project Files

You have **3 options** to upload files:

#### **Option A: Using SCP (Recommended - Direct Upload)**

**On your Windows laptop** (PowerShell):
```powershell
# Navigate to project folder
cd "d:\OzelProje2\Round 3\Coding\Phase4B\ecdsa-nonce-reuse-detector"

# Upload entire project (replace with YOUR IP)
scp -i ecdsa-scanner-key.pem -r src/ ubuntu@3.123.45.67:~/ecdsa-scanner/
scp -i ecdsa-scanner-key.pem -r data/ ubuntu@3.123.45.67:~/ecdsa-scanner/
scp -i ecdsa-scanner-key.pem run_real_scan.py ubuntu@3.123.45.67:~/ecdsa-scanner/
scp -i ecdsa-scanner-key.pem requirements.txt ubuntu@3.123.45.67:~/ecdsa-scanner/
scp -i ecdsa-scanner-key.pem config/config.yaml ubuntu@3.123.45.67:~/ecdsa-scanner/config/
```

**Note**: This uploads your 29MB cache too! So you won't re-download that data.

#### **Option B: Using Git** (If you have GitHub repo)
```bash
# On AWS instance:
cd ~/ecdsa-scanner

# Clone your repository
git clone https://github.com/YOUR-USERNAME/ecdsa-nonce-reuse-detector.git .

# Or download as zip and extract
# (You'd need to upload the zip first)
```

#### **Option C: Manual File Creation** (Slowest)
Create files manually by copying content. Not recommended for large projects.

#### 3.4 Verify Files Uploaded
```bash
# On AWS instance:
cd ~/ecdsa-scanner
ls -lah

# You should see:
# drwxr-xr-x  src/
# drwxr-xr-x  data/
# -rw-r--r--  run_real_scan.py
# -rw-r--r--  requirements.txt
```

---

### STEP 5: Install Python Dependencies

```bash
# On AWS instance:
cd ~/ecdsa-scanner

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Verify installations
pip list
# Should see: ecdsa, base58, requests, colorama, pyyaml
```

---

### STEP 6: Test Setup

```bash
# Test Python imports
python3 -c "from src.mempool_scanner import MempoolScanner; print('✓ MempoolScanner OK')"
python3 -c "from src.key_recovery import KeyRecoveryEngine; print('✓ KeyRecoveryEngine OK')"
python3 -c "from src.signature_extractor import SignatureExtractor; print('✓ SignatureExtractor OK')"

# If all print "OK", you're ready!
```

---

### STEP 7: Launch the Scan! 🚀

#### 7.1 Start Scan in Background (IMPORTANT!)

**Use `screen` or `tmux`** so scan continues even if you disconnect:

```bash
# Install screen
sudo apt install screen -y

# Start a new screen session
screen -S bitcoin-scan

# Now you're inside a screen session
# Activate venv if not already
source venv/bin/activate

# Launch the scan (1,000 blocks)
python3 run_real_scan.py --recent --blocks 1000

# You'll see it start:
# ================================================================================
# REAL BLOCKCHAIN SCAN - Bitcoin Testnet Nonce Reuse Detection
# ================================================================================
# Started: 2025-10-20 XX:XX:XX
```

#### 7.2 Detach from Screen (Let it Run)

**Press**: `Ctrl+A` then `D` (detach)

You'll see:
```
[detached from 12345.bitcoin-scan]
ubuntu@ip-172-31-xx-xx:~$
```

**✅ Scan is now running in background!**

#### 7.3 Check Progress Anytime

```bash
# Reconnect to screen session
screen -r bitcoin-scan

# View logs
tail -f logs/real_blockchain_scan.log

# Check progress
grep "PROGRESS" logs/real_blockchain_scan.log

# Detach again: Ctrl+A then D
```

#### 7.4 Disconnect from AWS (Scan Keeps Running!)

You can now:
- Close your SSH connection
- Shut down your laptop
- Go to sleep
- **Scan continues running on AWS!**

To disconnect:
```bash
# Just close the terminal or type:
exit
```

**Later, reconnect**:
```powershell
# On your laptop:
ssh -i ecdsa-scanner-key.pem ubuntu@3.123.45.67

# Reattach to screen
screen -r bitcoin-scan
```

---

### STEP 8: Monitor Progress (Optional)

#### Check While Running

```bash
# SSH back in
ssh -i ecdsa-scanner-key.pem ubuntu@3.123.45.67

# View last 50 lines of log
tail -n 50 logs/real_blockchain_scan.log

# Watch live updates
tail -f logs/real_blockchain_scan.log

# Check progress percentage
grep "PROGRESS:" logs/real_blockchain_scan.log | tail -n 5

# Check for completion
grep "SCAN COMPLETE" logs/real_blockchain_scan.log
```

#### Estimated Timeline

**For 1,000 blocks with t2.small**:
- Test scan: 10 blocks = 10.8 minutes
- Estimated: 1,000 blocks = 1,080 minutes = **18 hours**
- Start tonight at 8 PM → Finish tomorrow at 2 PM

**For 1,000 blocks with t2.micro** (slower):
- Estimated: 24-30 hours

---

### STEP 9: Download Results (When Complete)

#### 9.1 Check Completion
```bash
# SSH into instance
ssh -i ecdsa-scanner-key.pem ubuntu@3.123.45.67

# Check if done
grep "SCAN COMPLETE" ~/ecdsa-scanner/logs/real_blockchain_scan.log

# View summary
tail -n 100 ~/ecdsa-scanner/logs/real_blockchain_scan.log
```

#### 9.2 Download Results to Your Laptop

**On your Windows laptop** (PowerShell):
```powershell
# Create results directory
New-Item -ItemType Directory -Force -Path "d:\OzelProje2\Round 3\Coding\Phase4B\ecdsa-nonce-reuse-detector\aws_results"

# Download log file (replace with YOUR IP)
scp -i ecdsa-scanner-key.pem ubuntu@3.123.45.67:~/ecdsa-scanner/logs/real_blockchain_scan.log "d:\OzelProje2\Round 3\Coding\Phase4B\ecdsa-nonce-reuse-detector\aws_results\"

# Download results folder
scp -i ecdsa-scanner-key.pem -r ubuntu@3.123.45.67:~/ecdsa-scanner/results/ "d:\OzelProje2\Round 3\Coding\Phase4B\ecdsa-nonce-reuse-detector\aws_results\"

# Download database
scp -i ecdsa-scanner-key.pem ubuntu@3.123.45.67:~/ecdsa-scanner/data/signatures/signatures.db "d:\OzelProje2\Round 3\Coding\Phase4B\ecdsa-nonce-reuse-detector\aws_results\"
```

#### 9.3 View Results

```powershell
# On your laptop:
cd "d:\OzelProje2\Round 3\Coding\Phase4B\ecdsa-nonce-reuse-detector\aws_results"

# View log
Get-Content real_blockchain_scan.log | Select-Object -Last 100

# Check for findings
dir results

# If any keys recovered
Get-Content results\REAL_recovered_key_*.txt
```

---

### STEP 10: Clean Up (IMPORTANT - Stop Charges!)

#### 10.1 Stop Instance (Pause, Low Cost)

**When scan is complete**:

1. Go to AWS Console → EC2 → Instances
2. Select your instance: `ecdsa-nonce-scanner`
3. Click: **Instance state** → **Stop instance**
4. Confirm: **Stop**

**Cost while stopped**: ~$0.10/month (just storage)
**You can restart later**: All data preserved

#### 10.2 Terminate Instance (Delete, No Cost)

**If you're completely done**:

1. **FIRST**: Download all results (Step 9)!
2. Go to AWS Console → EC2 → Instances
3. Select your instance: `ecdsa-nonce-scanner`
4. Click: **Instance state** → **Terminate instance**
5. Confirm: **Terminate**

**Cost after termination**: $0 (everything deleted)
**Cannot recover**: Instance and data gone forever

**My Recommendation**: **Stop** (not terminate) until you finish your paper. Then terminate.

---

## 💰 COST BREAKDOWN

### Total Expected Costs

**Instance**: t2.small
- **Hourly**: $0.023/hour
- **Daily**: $0.55/day
- **For 20 hours**: $0.46

**Storage**: 30 GB gp3
- **Monthly**: $2.40/month
- **For 2 days**: $0.16

**Data transfer**:
- **Download results**: ~$0.01 (results are small)

**TOTAL FOR PROJECT**: ~$0.65
**Your credit**: $100
**Remaining**: $99.35 ✨

### If You Use t2.micro (Free Tier)
- **Instance**: $0 (750 hours/month free)
- **Storage**: $0 (30 GB free)
- **Transfer**: $0 (1 GB/month free)
- **TOTAL**: **$0** 🎉

---

## 🔧 TROUBLESHOOTING

### SSH Connection Fails

**Problem**: `Permission denied (publickey)`

**Solution**:
```powershell
# Windows PowerShell - Fix key permissions
icacls ecdsa-scanner-key.pem /inheritance:r
icacls ecdsa-scanner-key.pem /grant:r "$($env:USERNAME):(R)"

# Try connecting again
ssh -i ecdsa-scanner-key.pem ubuntu@3.123.45.67
```

### Can't Upload Files

**Problem**: SCP fails

**Solutions**:
1. Use AWS Console Session Manager instead
2. Or: Copy file contents manually
3. Or: Create GitHub repo and clone

### Python Import Errors

**Problem**: `ModuleNotFoundError`

**Solution**:
```bash
# Ensure venv is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt

# Check PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:~/ecdsa-scanner"
```

### Scan Crashes

**Problem**: Process killed or OOM error

**Solution**:
```bash
# Check system resources
free -h  # Check memory
df -h    # Check disk space

# If low memory, upgrade to t2.small or t2.medium
# (t2.micro only has 1GB RAM)
```

### Screen Session Lost

**Problem**: Can't find screen session

**Solution**:
```bash
# List all screen sessions
screen -ls

# Reattach to any session
screen -r

# If multiple sessions, specify by name
screen -r bitcoin-scan
```

---

## 📊 EXPECTED RESULTS

### What You'll Get

After 18-20 hours, you'll have:

1. **Complete log file**: `logs/real_blockchain_scan.log`
   - Every block scanned
   - Every transaction processed
   - All progress updates
   - Final statistics

2. **Results folder**: `results/`
   - `REAL_recovered_key_*.txt` (if any keys found)
   - Statistics files
   - Detailed reports

3. **Database**: `data/signatures/signatures.db`
   - All signatures extracted (if any)
   - Collision information

### Two Possible Outcomes

#### Outcome A: Vulnerabilities Found ✅
```
SCAN COMPLETE
================================================================================
Blocks scanned: 1,000
Transactions processed: ~100,000
Signatures extracted: ~X,XXX
NONCE REUSE CASES FOUND: X
PRIVATE KEYS RECOVERED: X
```

**Academic Value**: ⭐⭐⭐⭐⭐ **Exceptional!**
- Real security vulnerabilities discovered
- Private keys recovered from wild
- Major research contribution

#### Outcome B: No Vulnerabilities Found ✅
```
SCAN COMPLETE
================================================================================
Blocks scanned: 1,000
Transactions processed: ~100,000
Signatures extracted: 0 (modern transaction formats)
NONCE REUSE CASES FOUND: 0
```

**Academic Value**: ⭐⭐⭐⭐ **Still Excellent!**
- Proves modern Bitcoin is secure
- Demonstrates evolution of transaction formats
- Shows limitations of legacy analysis tools
- **Honest research is valuable research!**

---

## 📝 AFTER SCAN COMPLETES

### Next Steps

1. ✅ Download all results to your laptop
2. ✅ Analyze findings
3. ✅ Complete academic paper Section 7
4. ✅ Write honest discussion of results
5. ✅ Proofread entire paper
6. ✅ Submit for review

### Paper Updates

**Section 7: Real-World Analysis**

Add to paper:
```
We executed a comprehensive scan of 1,000 recent Bitcoin testnet blocks
using Amazon Web Services (AWS) cloud infrastructure to avoid computational
limitations of local hardware.

Methodology:
- Instance: AWS EC2 t2.small (2 vCPUs, 2 GB RAM)
- Duration: 18 hours continuous processing
- Blocks: 4,736,383 to 4,737,382 (most recent 1,000 blocks)
- API: Mempool.space testnet API

Results:
[Fill in your actual results]

Discussion:
[Discuss findings, whether vulnerabilities found or not]
```

---

## 🎓 FINAL CHECKLIST

### Before Starting Scan

- [ ] AWS account with $100 credit confirmed
- [ ] EC2 instance launched and running
- [ ] SSH key downloaded and secured
- [ ] Successfully connected via SSH
- [ ] Python environment set up
- [ ] All project files uploaded
- [ ] Dependencies installed
- [ ] Test imports successful
- [ ] Screen session started
- [ ] Scan launched successfully
- [ ] Detached from screen (scan running in background)

### During Scan (Check Once/Day)

- [ ] SSH in and check progress
- [ ] Verify no errors in logs
- [ ] Confirm instance still running
- [ ] Monitor AWS costs (should be ~$0.55/day)

### After Scan Completes

- [ ] Download all results
- [ ] Download logs
- [ ] Download databases
- [ ] Verify files on local laptop
- [ ] **STOP or TERMINATE instance** (important!)
- [ ] Analyze results
- [ ] Update academic paper
- [ ] Celebrate! 🎉

---

## 🆘 EMERGENCY SUPPORT

### If Something Goes Wrong

**Instance won't start**:
- Check AWS billing (ensure credit card validated)
- Check service limits (free tier restrictions)
- Try different region

**Scan crashes**:
- Check logs: `tail -n 200 logs/real_blockchain_scan.log`
- Check memory: `free -h`
- Check disk: `df -h`
- Upgrade to larger instance if needed

**Can't connect**:
- Check security group rules (SSH port 22 open)
- Verify public IP address hasn't changed
- Check key file permissions
- Use AWS Session Manager as backup

**Costs too high**:
- STOP instance immediately
- Check billing dashboard
- Verify you're using t2.small (not larger)
- Terminate if costs exceed expectations

---

## 📞 QUICK REFERENCE COMMANDS

### On Your Laptop (PowerShell)

```powershell
# Connect to AWS
ssh -i ecdsa-scanner-key.pem ubuntu@YOUR_IP_HERE

# Upload files
scp -i ecdsa-scanner-key.pem -r src/ ubuntu@YOUR_IP_HERE:~/ecdsa-scanner/

# Download results
scp -i ecdsa-scanner-key.pem -r ubuntu@YOUR_IP_HERE:~/ecdsa-scanner/results/ ./aws_results/
```

### On AWS Instance

```bash
# Start screen
screen -S bitcoin-scan

# Launch scan
source venv/bin/activate
python3 run_real_scan.py --recent --blocks 1000

# Detach: Ctrl+A then D

# Reattach later
screen -r bitcoin-scan

# Check progress
tail -f logs/real_blockchain_scan.log

# Check completion
grep "SCAN COMPLETE" logs/real_blockchain_scan.log
```

---

## ✅ YOU'RE READY!

**Follow the steps in order. Take your time. You've got this!** 🚀

**Estimated Timeline**:
- **Today**: 1-2 hours setup
- **Tonight**: Launch scan (runs while you sleep)
- **Tomorrow**: Download results, analyze
- **Next 2 days**: Finish academic paper

**Questions?** Come back anytime! I'm here to help. 😊

---

**Good luck with your AWS setup and blockchain scan!** 🎓🔬✨
