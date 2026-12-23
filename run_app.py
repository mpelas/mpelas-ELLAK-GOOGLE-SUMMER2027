"""Portable launcher for Greek RAG v2 - handles embedded Python path issues."""
import sys
from pathlib import Path

# Get the directory of this script
APP_DIR = Path(__file__).resolve().parent

# Add app directory and portable_lib to Python path
sys.path.insert(0, str(APP_DIR))
sys.path.insert(0, str(APP_DIR / "portable_lib"))

# Now import and run the app
from tkinter_app_v2 import main

if __name__ == "__main__":
    main()
