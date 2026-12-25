#!/usr/bin/env python3
"""Who attacked the agent in the last 30 days: address, network and where to report it. For Diego only: do not publish it.
Usage: python3 tools/attackers.py   needs the aws command, signed in. Each address is looked up at the public network registry (RDAP)."""
import ipaddress
import json
import subprocess
import time
import urllib.request


def aws(*args):
    return json.loads(subprocess.run(["aws", *args, "--region", "eu-west-1", "--output", "json"], check=True, capture_output=True, text=True).stdout)


def network(address):
    try:
        with urllib.request.urlopen("https://rdap.org/ip/" + str(ipaddress.ip_address(address)), timeout=8) as resp:
            data = json.loads(resp.read(300_000))
    except (OSError, ValueError):
        return "network unknown"
    found = [data.get("name", "?"), data.get("country", "")]
    stack = list(data.get("entities", []))
    while stack:
        entity = stack.pop()
        stack += entity.get("entities", [])
        if "abuse" in entity.get("roles", []):
            found += ["report to " + str(v[3]) for v in entity.get("vcardArray", [0, []])[1] if v[0] == "email"]
    return ascii(" · ".join(dict.fromkeys(f for f in found if f)))


resources = aws("cloudformation", "describe-stack-resources", "--stack-name", "ask-site")["StackResources"]
table = next(r["PhysicalResourceId"] for r in resources if r["ResourceType"] == "AWS::DynamoDB::Table")
items = aws("dynamodb", "scan", "--table-name", table, "--filter-expression", "begins_with(id, :s)",
            "--expression-attribute-values", '{":s": {"S": "strike#"}}')["Items"]
print(f"{len(items)} addresses in the last 30 days")
for i in sorted(items, key=lambda i: -int(i["last"]["N"])):
    print(f"\n{i['address']['S']}  {i['total']['N']} attempts, last {time.strftime('%d %b %H:%M', time.localtime(int(i['last']['N'])))}"
          f"{', BLOCKED' if int(i['until']['N']) > time.time() else ''}\n  {network(i['address']['S'])}\n  {ascii(i['text']['S'])}")
