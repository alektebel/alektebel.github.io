"""Agent conversations, hourly counters and uptime. DynamoDB when TABLE is set, memory otherwise (local runs)."""
import hashlib
import json
import os
import time

TABLE = os.environ.get("TABLE", "")
KEEP_DAYS = 30
_local = {}
_table = None


def _db():
    global _table
    if _table is None:
        import boto3
        _table = boto3.resource("dynamodb").Table(TABLE)
    return _table


def load(conversation_id):
    if not TABLE:
        return _local.get(conversation_id)
    item = _db().get_item(Key={"id": "talk#" + conversation_id}).get("Item")
    return json.loads(item["turns"]) if item else None


def save(conversation_id, turns, peer_name):
    if not TABLE:
        _local[conversation_id] = turns
        _local["peer#" + conversation_id] = peer_name
        return
    now = int(time.time())
    item = {"id": "talk#" + conversation_id, "turns": json.dumps(turns, ensure_ascii=False), "updated": now, "ttl": now + KEEP_DAYS * 86400}
    _db().put_item(Item={**item, **({"peer": peer_name} if peer_name else {})})


def guest(code):
    """Who this access code was given to, or None. Codes are made with tools/invite.py and stored as fingerprints only."""
    key = "invite#" + hashlib.sha256(code.encode()).hexdigest()
    item = _db().get_item(Key={"id": key}, ConsistentRead=True).get("Item") if TABLE else _local.get(key)
    return item["who"] if item and int(item["ttl"]) > time.time() else None


STRIKES, BLOCKED, WATCH = 3, 86400, 30 * 86400


def _foe(address):
    key = "strike#" + hashlib.sha256(address.encode()).hexdigest()[:24]
    item = _db().get_item(Key={"id": key}).get("Item") if TABLE else _local.get(key)
    return key, item or {}


def blocked(address):
    return int(_foe(address)[1].get("until", 0)) > time.time()


def strike(address, text):
    """An attack from this address. The third within a day blocks it for a day. Kept 30 days, for Diego only (tools/attackers.py)."""
    now = int(time.time())
    key, item = _foe(address)
    recent = int(item.get("n", 0)) if now - int(item.get("last", 0)) < 86400 else 0
    item = {"id": key, "address": address, "n": recent + 1, "total": int(item.get("total", 0)) + 1, "last": now, "text": text[:300],
            "until": now + BLOCKED if recent + 1 >= STRIKES else int(item.get("until", 0)), "ttl": now + WATCH}
    if TABLE:
        _db().put_item(Item=item)
    else:
        _local[key] = item


def welcome(host):
    """Whether Diego lets agents of this domain in (tools/invite.py allow)."""
    key = "domain#" + host
    return bool(_db().get_item(Key={"id": key}, ConsistentRead=True).get("Item") if TABLE else _local.get(key))


def once(mark, until):
    """True the first time this mark is seen."""
    key = "seen#" + mark
    if not TABLE:
        return _local.setdefault(key, until) is until
    db = _db()
    try:
        db.put_item(Item={"id": key, "ttl": until}, ConditionExpression="attribute_not_exists(id)")
    except db.meta.client.exceptions.ConditionalCheckFailedException:
        return False
    return True


def owner(conversation_id):
    item = _db().get_item(Key={"id": "talk#" + conversation_id}).get("Item") if TABLE else {"peer": _local.get("peer#" + conversation_id)}
    return (item or {}).get("peer")


def unsent(before):
    """Agent conversations quiet since `before` that Diego has not been sent, oldest first. A new message clears the mark."""
    if not TABLE:
        return []
    found, more = [], {}
    while True:
        out = _db().scan(FilterExpression="begins_with(id, :talk) AND updated < :before AND attribute_not_exists(sent)",
                         ExpressionAttributeValues={":talk": "talk#", ":before": before}, **more)
        found += [{"id": i["id"], "updated": int(i["updated"]), "peer": i.get("peer", ""), "turns": json.loads(i["turns"])} for i in out["Items"]]
        if "LastEvaluatedKey" not in out:
            return sorted(found, key=lambda i: i["updated"])
        more = {"ExclusiveStartKey": out["LastEvaluatedKey"]}


def mark_sent(item):
    """Only if nothing was said since it was read; otherwise it will be sent again, whole."""
    db = _db()
    try:
        db.update_item(Key={"id": item["id"]}, UpdateExpression="SET sent = :yes", ConditionExpression="updated = :seen",
                       ExpressionAttributeValues={":yes": True, ":seen": item["updated"]})
    except db.meta.client.exceptions.ConditionalCheckFailedException:
        pass


def hit(who, limit):
    """Count one model call for this caller in this hour. False once over the limit. The address is stored hashed."""
    hour = int(time.time() // 3600)
    key = "rate#" + hashlib.sha256(f"{who}|{hour}".encode()).hexdigest()[:24]
    if not TABLE:
        _local[key] = _local.get(key, 0) + 1
        return _local[key] <= limit
    out = _db().update_item(Key={"id": key}, UpdateExpression="ADD n :one SET #t = :ttl",
                            ExpressionAttributeNames={"#t": "ttl"},
                            ExpressionAttributeValues={":one": 1, ":ttl": (hour + 2) * 3600},
                            ReturnValues="UPDATED_NEW")
    return int(out["Attributes"]["n"]) <= limit


def slots(starts):
    """The meeting requests holding any of these times. Expired ones do not count, even before DynamoDB removes them."""
    now, found = time.time(), {}
    if not TABLE:
        items = [_local.get("slot#" + s) for s in starts]
    else:
        items = []
        for i in range(0, len(starts), 100):
            out = _db().meta.client.batch_get_item(RequestItems={TABLE: {"Keys": [{"id": "slot#" + s} for s in starts[i:i + 100]], "ConsistentRead": True}})
            if out.get("UnprocessedKeys"):
                raise RuntimeError("could not read every held time")
            items += out["Responses"][TABLE]
    for item in items:
        if item and int(item["ttl"]) > now:
            found[item["id"][5:]] = json.loads(item["data"])
    return found


def _slot(start, data, until):
    return {"id": "slot#" + start, "data": json.dumps(data, ensure_ascii=False), "ttl": until}


def hold(start, data, until):
    """Take a time for a request. False if somebody holds it already."""
    if not TABLE:
        if slots([start]):
            return False
        _local["slot#" + start] = _slot(start, data, until)
        return True
    db = _db()
    try:
        db.put_item(Item=_slot(start, data, until), ConditionExpression="attribute_not_exists(id) OR #t < :now",
                    ExpressionAttributeNames={"#t": "ttl"}, ExpressionAttributeValues={":now": int(time.time())})
    except db.meta.client.exceptions.ConditionalCheckFailedException:
        return False
    return True


def settle(start, data, until):
    item = _slot(start, data, until)
    if TABLE:
        _db().put_item(Item=item)
    else:
        _local[item["id"]] = item


def release(start):
    """Free the time and forget who asked."""
    settle(start, {}, int(time.time()) - 5)


def get_status(name):
    if not TABLE:
        return _local.get("status#" + name)
    item = _db().get_item(Key={"id": "status#" + name}).get("Item")
    return json.loads(item["data"]) if item else None


def put_status(name, data):
    """Only the scheduled check writes these, so reading and then writing is safe."""
    if not TABLE:
        _local["status#" + name] = data
        return
    _db().put_item(Item={"id": "status#" + name, "data": json.dumps(data)})
