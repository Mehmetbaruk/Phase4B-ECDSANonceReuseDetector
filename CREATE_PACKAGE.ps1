# Quick Package Creation Commands
# Copy and paste these commands into PowerShell to create your research package

# ============================================
# OPTION 1: MINIMAL PACKAGE (Recommended)
# ============================================
# Creates a focused 8MB package with essential files only

# Create package folder
New-Item -Path "Research_Package" -ItemType Directory -Force

# Copy essential documentation (created today)
Copy-Item "RESEARCH_EXECUTIVE_SUMMARY.md" "Research_Package\"
Copy-Item "FOR_RESEARCH_WRITER.md" "Research_Package\"
Copy-Item "SECTION_7_TEMPLATE.md" "Research_Package\"
Copy-Item "PACKAGE_CHECKLIST.md" "Research_Package\"

# Copy validation evidence
Copy-Item "results\validation_report_20251020_073616.txt" "Research_Package\"

# Copy scan logs
Copy-Item "aws_results\scan_2025_1500blocks.log" "Research_Package\"
Copy-Item "aws_results\scan_2020_historical_5000blocks.log" "Research_Package\"

# Copy technical documentation
Copy-Item "COMPLETE_PROJECT_DOCUMENTATION.md" "Research_Package\"

# Create ZIP file
Compress-Archive -Path "Research_Package\*" -DestinationPath "Research_Package.zip" -Force

# Show result
Write-Host "`n✅ Package created: Research_Package.zip" -ForegroundColor Green
Write-Host "Size: ~8 MB" -ForegroundColor Cyan
Write-Host "Location: $(Get-Location)\Research_Package.zip" -ForegroundColor Cyan
Write-Host "`n📧 Email this file to your research writer!" -ForegroundColor Yellow

# ============================================
# OPTION 2: COMPLETE PACKAGE
# ============================================
# Creates a comprehensive 40MB package with all files

# Go up one directory to zip the entire project
# cd ..
# Compress-Archive -Path "ecdsa-nonce-reuse-detector" -DestinationPath "Phase4B_Complete_Research.zip" -Force
# Write-Host "`n✅ Complete package created: Phase4B_Complete_Research.zip" -ForegroundColor Green

# ============================================
# OPTION 3: VIEW WHAT YOU HAVE
# ============================================
# List all key files to verify everything is ready

# Write-Host "`n📋 DOCUMENTATION FILES:" -ForegroundColor Cyan
# Get-Item "RESEARCH_EXECUTIVE_SUMMARY.md", "FOR_RESEARCH_WRITER.md", "SECTION_7_TEMPLATE.md", "PACKAGE_CHECKLIST.md" | Format-Table Name, Length, LastWriteTime

# Write-Host "`n📊 EVIDENCE FILES:" -ForegroundColor Cyan
# Get-Item "results\validation_report_20251020_073616.txt", "aws_results\scan_2025_1500blocks.log", "aws_results\scan_2020_historical_5000blocks.log" | Format-Table Name, Length, LastWriteTime

# ============================================
# CLEANUP (Optional)
# ============================================
# Remove temporary package folder after creating ZIP

# Remove-Item "Research_Package" -Recurse -Force
# Write-Host "`n🗑️ Cleaned up temporary folder" -ForegroundColor Gray
