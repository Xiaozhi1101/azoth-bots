"""Put the program's folder on the path. Tests never touch the keyboard or real settings."""
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / 'src'
sys.path.insert(0, str(SOURCE))
