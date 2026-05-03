#!/usr/bin/env python3
"""
Secure Password Manager
Store and manage your sensitive information securely.
"""

import sys
from pathlib import Path

project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from password_manager.python.cli import main

if __name__ == "__main__":
    main()
