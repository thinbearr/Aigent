import os
import tempfile
from pathlib import Path

# the range keeps its state in a throw-away database during tests
os.environ["CYBERARENA_RANGE_DB"] = str(Path(tempfile.mkdtemp()) / "t.db")
os.environ["NOISE_MIN"] = os.environ["NOISE_MAX"] = "99999"

# the audit log and its signing keys go to a throw-away directory, never the user's ~/.cyberarena
os.environ["CYBERARENA_HOME"] = str(Path(tempfile.mkdtemp()) / "home")
