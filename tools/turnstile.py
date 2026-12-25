#!/usr/bin/env python3
"""Stores a secret for the agent in /ask-site/config, keeping the others. It asks for it without showing it.
Usage: python3 tools/turnstile.py          the Turnstile secret key, for the CV download
       python3 tools/turnstile.py jev      the TypeSafe key, for the attack check
Needs the aws command, signed in to the site's account."""
import getpass
import json
import os
import subprocess
import sys
import tempfile

NAME, REGION = "/ask-site/config", ["--region", "eu-west-1"]


def read():
    return json.loads(subprocess.run(["aws", "ssm", "get-parameter", "--name", NAME, "--with-decryption", "--query", "Parameter.Value",
                                      "--output", "text", *REGION], check=True, capture_output=True, text=True).stdout)


def store(field, secret):
    config = {**read(), field: secret}
    # A file only this user can read, gone right after: on the command line the secret would show in the list of programs.
    with tempfile.NamedTemporaryFile("w", suffix=".json") as fh:
        json.dump({"Name": NAME, "Value": json.dumps(config), "Type": "SecureString", "Overwrite": True}, fh)
        fh.flush()
        subprocess.run(["aws", "ssm", "put-parameter", "--cli-input-json", "file://" + fh.name, *REGION], check=True, stdout=subprocess.DEVNULL)
    if read() != config:
        sys.exit("the stored value is not what was sent: check " + NAME)
    print("saved. Fields:", ", ".join(config))


if __name__ == "__main__":
    field = sys.argv[1] if len(sys.argv) > 1 else "turnstile"
    if field not in ("turnstile", "jev"):
        sys.exit(__doc__)
    secret = (os.environ.get("JEV_TOKEN", "") if field == "jev" else "") or getpass.getpass(field + " secret key (not shown): ")
    if not secret.strip():
        sys.exit("nothing changed")
    store(field, secret.strip())
