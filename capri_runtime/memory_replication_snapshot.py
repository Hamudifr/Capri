"""Provider -> replication planner snapshot adapter (#19). Read-only."""
from __future__ import annotations
import hashlib, json
from datetime import datetime
from .memory_replication_plan import ReplicationRecord, plan_replication
_PAYLOAD=("title","content","record_type","scope","sensitivity","source","confidence","retention","tags","expires_at","supersedes_id")
def _epoch(value):
    dt=datetime.fromisoformat(str(value).replace("Z","+00:00"))
    if dt.tzinfo is None: raise ValueError("naive updated_at rejected")
    return int(dt.timestamp())
def snapshot_provider(provider):
    rows=json.loads(provider.export_json()); out=[]
    for r in rows:
        payload={k:r.get(k) for k in _PAYLOAD}
        digest=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
        out.append(ReplicationRecord(record_id=r["memory_id"],updated_at=_epoch(r["updated_at"]),
            payload_sha256=digest,status=r.get("status","active"),supersedes_id=r.get("supersedes_id")))
    return tuple(out)
def plan_provider_replication(source,target):
    return plan_replication(snapshot_provider(source),snapshot_provider(target))
