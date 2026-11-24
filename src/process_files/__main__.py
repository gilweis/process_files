"""Allow running the package with ``python -m process_files``."""

import sys

from process_files.cli import main

if __name__ == "__main__":
    sys.exit(main())
