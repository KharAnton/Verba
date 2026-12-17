"""PyInstaller runtime hook used exclusively by the Microsoft Store build."""
import sys

sys._verba_store_build = True
