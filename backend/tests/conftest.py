import tempfile, os

folder = tempfile.TemporaryDirectory()
os.environ.update(
    SITECLAUSE_DATA_DIR=folder.name,
    SITECLAUSE_DB=folder.name + "/tests.db",
    SITECLAUSE_VECTORS="0",
)
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
