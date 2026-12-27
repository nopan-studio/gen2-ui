"""Entry point of the frozen helper (desktop/helper.spec): the same command line as `python -m gen2ui`."""
import sys

from gen2ui.__main__ import main

for stream in (sys.stdout, sys.stderr):                     # PYTHON* variables and -u do not reach a frozen program
    stream.reconfigure(encoding='utf-8', line_buffering=True)
sys.exit(main())
