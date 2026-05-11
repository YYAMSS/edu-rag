import sys
import os as _os
from unittest.mock import MagicMock

# Ensure the project root is on sys.path
sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

# Mock heavy third-party packages BEFORE any app code imports them
# These packages may not be installed in test environments
_MOCK_MODULES = [
    "FlagEmbedding",
    "FlagEmbedding.BGEM3FlagModel",
    "transformers",
    "torch",
    "torch.nn",
]
for _mod in _MOCK_MODULES:
    if _mod not in sys.modules:
        sys.modules[_mod] = MagicMock()
