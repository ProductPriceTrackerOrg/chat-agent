"""
Configuration file for pytest.
This file adds the root directory to the Python path.
"""
import os
import sys

# Add the root directory to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
