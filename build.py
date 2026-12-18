import os
import subprocess
import sys


manage_py = [sys.executable, "myproject/manage.py"]

if os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL"):
    subprocess.run([*manage_py, "migrate", "--noinput"], check=True)

subprocess.run([*manage_py, "collectstatic", "--noinput"], check=True)
