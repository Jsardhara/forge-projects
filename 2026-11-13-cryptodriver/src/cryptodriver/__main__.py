"""``python3 -m cryptodriver`` -- exit code is the verdict."""
import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
