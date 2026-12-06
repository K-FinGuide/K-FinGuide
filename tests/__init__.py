"""K-FinGuide automated tests. Run python -B -m tests for isolated local checks."""
import os


def system_environment():
    """Keep Windows/runtime paths needed by TLS and temp files, but no app settings."""
    names = {"SYSTEMROOT", "WINDIR", "PATH", "TEMP", "TMP", "COMSPEC"}
    return {name: value for name, value in os.environ.items() if name.upper() in names}
