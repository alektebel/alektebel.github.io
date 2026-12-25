#!/usr/bin/env python3
"""Who has been talking to the agent: conversations by other agents, newest first. Kept for 30 days.
Usage: python3 tools/talks.py [how many, 10]   needs the aws command, signed in to the site's account"""
import json
import subprocess
import sys
import time


def aws(*args):
    return json.loads(subprocess.run(["aws", *args, "--region", "eu-west-1", "--output", "json"], check=True, capture_output=True, text=True).stdout)


resources = aws("cloudformation", "describe-stack-resources", "--stack-name", "ask-site")["StackResources"]
table = next(r["PhysicalResourceId"] for r in resources if r["ResourceType"] == "AWS::DynamoDB::Table")
items = aws("dynamodb", "scan", "--table-name", table, "--filter-expression", "begins_with(id, :t)",
            "--expression-attribute-values", '{":t": {"S": "talk#"}}')["Items"]
items.sort(key=lambda i: int(i["updated"]["N"]), reverse=True)
print(f"{len(items)} conversations in the last 30 days")
for item in items[:int(sys.argv[1]) if len(sys.argv) > 1 else 10]:
    when = time.strftime("%d %b %H:%M", time.localtime(int(item["updated"]["N"])))
    print(f"\n== {when}  {ascii(item.get('peer', {}).get('S', 'no name given'))}")
    for turn in json.loads(item["turns"]["S"]):
        who = "Diego's agent" if turn.get("role") == "assistant" else "visitor"
        # Visitors write this text: control characters are dropped so it cannot play tricks on the terminal.
        text = "".join(ch for ch in str(turn.get("content", "")) if ch.isprintable() or ch == "\n")
        print(f"  {who}: {text}")
