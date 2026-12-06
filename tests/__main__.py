"""Run automated tests without local secrets or outbound service connections."""
import os
from pathlib import Path
import socket
import sys
import unittest
from unittest.mock import patch

from tests import system_environment

def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    connect = socket.socket.connect
    connect_ex = socket.socket.connect_ex

    def local_only(original):
        def guarded(sock, address):
            if not isinstance(address, tuple) or address[0] not in ("127.0.0.1", "::1"):
                raise AssertionError("External connections are disabled during automated tests")
            return original(sock, address)
        return guarded

    # Windows temp paths are resolved before isolating configuration.
    import tempfile
    tempfile.gettempdir()
    with patch.dict(os.environ, system_environment(), clear=True), patch("dotenv.load_dotenv", return_value=False), \
            patch("socket.socket.connect", new=local_only(connect)), \
            patch("socket.socket.connect_ex", new=local_only(connect_ex)):
        suite = unittest.defaultTestLoader.discover(str(Path(__file__).parent), pattern="test_*.py")
        result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
