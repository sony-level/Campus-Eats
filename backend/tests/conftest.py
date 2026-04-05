import sys
from pathlib import Path

# Add project root to Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def pytest_configure(config):
    """Use short tracebacks to prevent leaking secrets in error output"""
    config.option.tbstyle = "short"
