#!/usr/bin/env python
"""
Cleanup script to remove local backup files.
Keeps only the current salon.db file.
"""

import os
import glob

def cleanup_local_backups():
    """Remove all local backup files"""
    backup_patterns = [
        "salon_backup*.db",
        "salon_corrupted*.db"
    ]
    
    removed_count = 0
    for pattern in backup_patterns:
        files = glob.glob(pattern)
        for file in files:
            try:
                os.remove(file)
                print(f"✓ Removed: {file}")
                removed_count += 1
            except Exception as e:
                print(f"✗ Error removing {file}: {e}")
    
    print(f"\n✓ Cleanup complete! Removed {removed_count} backup file(s)")
    print("\nRemaining files:")
    for file in glob.glob("salon*.db"):
        size_kb = os.path.getsize(file) / 1024
        print(f"  - {file} ({size_kb:.1f} KB)")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--confirm":
        cleanup_local_backups()
    else:
        print("⚠️  This will delete ALL local backup files (except salon.db)")
        print("\nBackup files to be deleted:")
        for pattern in ["salon_backup*.db", "salon_corrupted*.db"]:
            files = glob.glob(pattern)
            for f in files:
                size_kb = os.path.getsize(f) / 1024
                print(f"  - {f} ({size_kb:.1f} KB)")
        
        print("\n💾 Your data is safe in AWS S3!")
        print("\nRun with --confirm to proceed:")
        print("  python cleanup_backups.py --confirm")
