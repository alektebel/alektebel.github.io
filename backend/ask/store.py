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
        return
    now = int(time.time())
    item = {"id": "talk#" + conversation_id, "turns": json.dumps(turns, ensure_ascii=False), "updated": now, "ttl": now + KEEP_DAYS * 86400}
    _db().put_item(Item={**item, **({"peer": peer_name} if peer_name else {})})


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
