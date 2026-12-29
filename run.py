"""Runs broots without installing it: python3 run.py start ~/family-history/gavrilov"""
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from broots.__main__ import main  # noqa: E402

sys.exit(main())
