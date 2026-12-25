#!/usr/bin/env python3
"""Which agents are marked as verified when they talk with Diego's agent. Everyone else can talk too. Needs the aws command, signed in to the site's account.

  python3 tools/invite.py allow example.com         agents that sign as this domain (Web Bot Auth)
  python3 tools/invite.py deny example.com
  python3 tools/invite.py new "Karumi" [days, 30]   for agents that cannot sign: prints a code once, only its fingerprint is stored
  python3 tools/invite.py list
  python3 tools/invite.py revoke "Karumi"           works from the next message on
"""
import hashlib
import json
import re
import secrets
import subprocess
import sys
import time


def aws(*args):
    out = subprocess.run(["aws", *args, "--region", "eu-west-1", "--output", "json"], check=True, capture_output=True, text=True).stdout
    return json.loads(out) if out.strip() else {}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("new", "list", "revoke", "allow", "deny") or (sys.argv[1] != "list" and len(sys.argv) < 3):
        sys.exit(__doc__)
    resources = aws("cloudformation", "describe-stack-resources", "--stack-name", "ask-site")["StackResources"]
    table = next(r["PhysicalResourceId"] for r in resources if r["ResourceType"] == "AWS::DynamoDB::Table")
    if sys.argv[1] == "new":
        who, days = " ".join(sys.argv[2].split())[:80], int(sys.argv[3]) if len(sys.argv) > 3 else 30
        code = "diego_" + secrets.token_urlsafe(24)
        until = int(time.time()) + days * 86400
        item = {"id": {"S": "invite#" + hashlib.sha256(code.encode()).hexdigest()}, "who": {"S": who}, "ttl": {"N": str(until)}}
        aws("dynamodb", "put-item", "--table-name", table, "--item", json.dumps(item))
        print(f"{code}\n\nFor {who}, until {time.strftime('%d %b %Y', time.localtime(until))}. Send it only to them.")
        return
    if sys.argv[1] in ("allow", "deny"):
        host = sys.argv[2].lower().strip()
        if not re.fullmatch(r"([a-z0-9-]+\.)+[a-z][a-z0-9-]*[a-z0-9]", host):
            sys.exit("give a bare domain, for example example.com")
        if sys.argv[1] == "allow":
            aws("dynamodb", "put-item", "--table-name", table, "--item", json.dumps({"id": {"S": "domain#" + host}}))
        else:
            aws("dynamodb", "delete-item", "--table-name", table, "--key", json.dumps({"id": {"S": "domain#" + host}}))
        print(f"{sys.argv[1]}: {host}")
        return
    if sys.argv[1] == "list":
        for i in aws("dynamodb", "scan", "--table-name", table, "--filter-expression", "begins_with(id, :d)",
                     "--expression-attribute-values", '{":d": {"S": "domain#"}}')["Items"]:
            print("domain ", i["id"]["S"][7:])
    items = aws("dynamodb", "scan", "--table-name", table, "--filter-expression", "begins_with(id, :i)",
                "--expression-attribute-values", '{":i": {"S": "invite#"}}')["Items"]
    if sys.argv[1] == "revoke":
        items = [i for i in items if i["who"]["S"] == sys.argv[2]]
        for i in items:
            aws("dynamodb", "delete-item", "--table-name", table, "--key", json.dumps({"id": i["id"]}))
        print(f"revoked: {len(items)}")
        return
    for i in items:
        print(f"{ascii(i['who']['S'])}  until {time.strftime('%d %b %Y', time.localtime(int(i['ttl']['N'])))}")
    print(f"{len(items)} codes")


main()
