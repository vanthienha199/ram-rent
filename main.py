"""Start ram-rent from its folder: python3 main.py. Works with python3 -I, which ignores settings of your shell."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ramrent.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
