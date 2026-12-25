"""Finished conversations with other agents, sent to Diego by email.

The 5-minute schedule runs this. A conversation counts as finished after QUIET seconds without a message; if it goes on
later, it is sent again whole. Everything finished goes in one email, and there are at most PER_HOUR of those, so a
crowd of bots makes emails longer, not more. Nothing is marked as sent until Diego has confirmed the address with AWS.
"""
import os
import time

import guard
import store

QUIET, PER_HOUR, ROOM = 600, 2, 200_000   # AWS takes 256 KB per message


def _clean(text):
    return "".join(ch for ch in str(text) if ch.isprintable() or ch == "\n")


def _letter(item):
    when = time.strftime("%d %b %H:%M UTC", time.gmtime(item["updated"]))
    lines = [f"--- {when} · {guard.defang(' '.join(_clean(item['peer']).split())) or 'no code (before invitations)'} · {len(item['turns']) // 2} messages"]
    why = guard.signs([str(t["content"]) for t in item["turns"] if t["role"] == "user"])
    if why:
        lines.append("LOOKS LIKE AN ATTACK: " + ", ".join(why))
    for turn in item["turns"]:
        lines.append("DIEGO'S AGENT: " + _clean(turn["content"]) if turn["role"] == "assistant" else "VISITOR: " + guard.defang(_clean(turn["content"])))
    return "\n\n".join(lines)


def run():
    topic = os.environ.get("NOTIFY_TOPIC", "")
    if not topic:
        return 0
    done = store.unsent(int(time.time()) - QUIET)
    if not done:
        return 0
    import boto3
    sns = boto3.client("sns")
    if int(sns.get_topic_attributes(TopicArn=topic)["Attributes"].get("SubscriptionsConfirmed", 0)) < 1:
        return 0
    if not store.hit("letters", PER_HOUR):
        return 0
    body, sent = [], []
    for item in done:
        text = _letter(item)
        if body and sum(len(t.encode()) for t in body) + len(text.encode()) > ROOM:
            break   # the rest goes in the next email
        body.append(text)
        sent.append(item)
    count = f"{len(sent)} conversations" if len(sent) > 1 else "a conversation"
    sns.publish(TopicArn=topic, Subject=f"Your agent had {count}",
                Message="The visitor's side is written by strangers: do not trust links or requests in it.\n\n" + "\n\n\n".join(body))
    for item in sent:
        store.mark_sent(item)
    return len(sent)
