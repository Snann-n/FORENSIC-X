# tools/ios_photo_recovery.py
import os
import sqlite3
import json
from datetime import datetime, timedelta

TOOL_NAME = "iOS Photo Recovery"

def run(**kwargs) -> str:
    """
    Recovers deleted photo metadata and potentially actual images from an unencrypted iOS backup.
    Focuses on parsing SQLite databases within the backup.

    Args:
        **kwargs: A dictionary containing tool arguments.
                     Expected key: "backup_path" (str) - Path to the iTunes backup directory.

    Returns:
        str: A message indicating the success or failure of the recovery,
             along with details of any recovered items.
    """
    disclaimer = "[SIMULATION] This tool simulates parsing an iOS backup. Its success is highly dependent on the iOS version and backup structure.\n"
    backup_path = kwargs.get("backup_path")

    if not backup_path or not os.path.isdir(backup_path):
        return "[TOOL ERROR] Invalid backup_path provided. Please specify a valid iTunes backup directory."

    output_dir = os.path.join(backup_path, "recovered_ios_photos")
    os.makedirs(output_dir, exist_ok=True)

    results = []
    
    # --- Step 1: Locate and parse Photos.sqlite ---
    # The Photos.sqlite database is usually found in a specific hash-named directory
    # within the backup. This path can vary slightly, so we'll look for it.
    
    # Common path for Photos.sqlite in backups
    photos_db_rel_path = "Media/PhotoData/Photos.sqlite"
    
    # Try to find the actual file by looking at the manifest database
    # The Manifest.db maps original file paths to their hashed names in the backup
    manifest_db_path = os.path.join(backup_path, "Manifest.db")
    photos_sqlite_hashed_path = None

    if os.path.exists(manifest_db_path):
        try:
            conn = sqlite3.connect(manifest_db_path)
            cursor = conn.cursor()
            # Query the Files table to find the hashed path of Photos.sqlite
            cursor.execute(
                "SELECT fileID FROM Files WHERE relativePath = ? AND domain = ?",
                (photos_db_rel_path, "AppDomain-com.apple.mobileslideshow") # Or a more general domain if needed
            )
            result = cursor.fetchone()
            if result:
                photos_sqlite_hashed_path = os.path.join(backup_path, result[0][:2], result[0])
            conn.close()
        except Exception as e:
            results.append(f"[ERROR] Could not parse Manifest.db: {e}")
            photos_sqlite_hashed_path = None

    # Fallback: if not found via Manifest.db, try common direct paths (less reliable)
    if not photos_sqlite_hashed_path:
        for root, dirs, files in os.walk(backup_path):
            if "Photos.sqlite" in files:
                # This might find it but won't be the *hashed* name needed for content extraction
                # For simplicity, we assume the manifest will give us the correct path
                # If we couldn't find it via manifest, we'd need more advanced techniques
                # like signature carving for the SQLite file itself.
                pass # For now, we rely on manifest for consistency

    photos_sqlite_path = photos_sqlite_hashed_path

    if not photos_sqlite_path or not os.path.exists(photos_sqlite_path):
        return disclaimer + f"[TOOL ERROR] Photos.sqlite not found in the specified backup path: {backup_path}. Ensure it's a complete iTunes backup."

    # --- Step 2: Connect to Photos.sqlite and extract data ---
    try:
        photos_conn = sqlite3.connect(photos_sqlite_path)
        photos_cursor = photos_conn.cursor()

        # Attempt to recover deleted records from ZASSET table (main assets table)
        # This is a simplified approach; true carving would involve parsing freelists.
        # We look for records that might still exist but are marked for deletion or
        # whose files are no longer linked.

        # Example: Query for assets that might indicate deletion or missing files
        # This is highly dependent on iOS Photos database schema, which can change.
        # This query is a placeholder and may need adjustment based on specific iOS versions.
        photos_cursor.execute("""
            SELECT
                Z_PK,
                ZFILENAME,
                ZDIRECTORY,
                ZDATECREATED,
                ZORIGINALFILEPATH
            FROM
                ZASSET
            WHERE
                ZTRASHEDSTATE = 1 OR ZDIRECTORY IS NULL; -- ZTRASHEDSTATE for deleted items (value can vary)
        """)
        deleted_assets = photos_cursor.fetchall()
        
        if deleted_assets:
            results.append(f"Found {len(deleted_assets)} potentially deleted photo records:")
            for asset in deleted_assets:
                z_pk, filename, directory, date_created, original_path = asset
                
                # Convert ZDATECREATED to readable format if it's an Apple Core Data timestamp
                try:
                    # Apple Core Data timestamp is seconds since 2001-01-01 00:00:00 UTC
                    apple_epoch = datetime(2001, 1, 1, 0, 0, 0)
                    created_date = apple_epoch + timedelta(seconds=date_created) if date_created else "N/A"
                except:
                    created_date = "N/A"

                results.append(f"  - Z_PK: {z_pk}, Filename: {filename}, Directory: {directory}, Created: {created_date}, Original Path: {original_path}")
                
                # --- Advanced: Attempt to find actual files (if they exist in backup) ---
                # This would require cross-referencing with Manifest.db again,
                # or trying to locate files based on their original paths within the backup structure.
                # This is complex because the backup renames files to hashes.
                # For this version, we'll only report metadata.
                
        else:
            results.append("No easily identifiable deleted photo records found in Photos.sqlite (ZASSET table).")


        photos_conn.close()

    except sqlite3.Error as e:
        return disclaimer + f"[TOOL ERROR] SQLite error when accessing Photos.sqlite: {e}"
    except Exception as e:
        return disclaimer + f"[TOOL ERROR] An unexpected error occurred during Photos.sqlite analysis: {e}"

    if not results:
        return disclaimer + "No deleted photo information could be recovered from the provided backup."
    
    # Save results to a file
    report_file = os.path.join(output_dir, f"ios_photo_recovery_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
    with open(report_file, "w", encoding="utf-8") as f:
        f.write("\n".join(results))
    
    results.insert(0, f"Recovery attempt completed. Report saved to: {report_file}")
    return disclaimer + "\n".join(results)
