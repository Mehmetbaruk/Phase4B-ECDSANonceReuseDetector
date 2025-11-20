# 🚀 QUICK START GUIDE - Overnight Scan

**After test completes, run this:**

## 📋 **Single Command - Copy & Paste:**

```powershell
cd "d:\OzelProje2\Round 3\Coding\Phase4B\ecdsa-nonce-reuse-detector"; & "venv\Scripts\Activate.ps1"; python run_real_scan.py --recent --blocks 1000
```

---

## ⏰ **What Happens:**

- Scans 1,000 most recent Bitcoin testnet blocks
- Takes 8-10 hours (run overnight)
- Processes ~100,000 transactions
- Looks for nonce reuse in REAL data
- Saves all results to `results/` folder

---

## 📊 **Check Progress:**

```powershell
Get-Content logs\real_blockchain_scan.log -Wait
```

---

## 🛑 **Stop Scan (if needed):**

Press **Ctrl+C** in terminal

---

## ✅ **Tomorrow Morning:**

**Check results:**
```powershell
cd results
dir | Sort-Object LastWriteTime -Descending | Select-Object -First 5
```

**View log:**
```powershell
Get-Content logs\real_blockchain_scan.log | Select-Object -Last 50
```

---

**That's it! Simple as that.** 🎉

Let it run overnight, check results in the morning! 🌙→☀️
