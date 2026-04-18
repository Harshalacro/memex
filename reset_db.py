import os
import shutil
from memex.config import DB_DIR

def reset_databases():
    print(f"Warning: This will delete ALL VectorDB and File Tracking data inside '{DB_DIR}'.")
    confirm = input("Are you sure you want to proceed so you can re-index PDFs with time data? (y/N): ")
    if confirm.lower() != 'y':
        print("Aborted.")
        return

    if os.path.exists(DB_DIR):
        try:
            shutil.rmtree(DB_DIR)
            print(f"✅ Successfully deleted {DB_DIR}")
        except Exception as e:
            print(f"❌ Error deleting database directory: {e}")
    else:
        print(f"Database directory {DB_DIR} does not exist.")

if __name__ == "__main__":
    reset_databases()
