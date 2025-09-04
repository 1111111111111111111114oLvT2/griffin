#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Griffin TUI - Runner Script

This script provides an easy way to run the Griffin TUI application
without installing it as a package.

Just run:
    python3 run.py [OPTIONS]
"""

import sys
from pathlib import Path

current_dir = Path(__file__).parent
sys.path.append(str(current_dir))

from src.main import main

if __name__ == "__main__":
    main()
