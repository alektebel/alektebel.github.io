#!/usr/bin/env python3
"""Stores the Turnstile secret key for the CV download. It asks for it without showing it. Needs the aws command, signed in.
Usage: python3 tools/turnstile.py"""
import getpass
import json
import subprocess

NAME, REGION = "/ask-site/config", ["--region", "eu-west-1"]
value = subprocess.run(["aws", "ssm", "get-parameter", "--name", NAME, "--with-decryption", "--query", "Parameter.Value", "--output", "text", *REGION],
                       check=True, capture_output=True, text=True).stdout
config = json.loads(value)
secret = getpass.getpass("Turnstile secret key (not shown): ").strip()
if not secret:
    raise SystemExit("nothing changed")
config["turnstile"] = secret
# Through standard input, so the secret is never in the list of running programs.
subprocess.run(["aws", "ssm", "put-parameter", "--cli-input-json", "file:///dev/stdin", *REGION], check=True, text=True, stdout=subprocess.DEVNULL,
               input=json.dumps({"Name": NAME, "Value": json.dumps(config), "Type": "SecureString", "Overwrite": True}))
print("saved")
