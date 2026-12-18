#!/usr/bin/env python3
"""cid-rescue: pack work into content shards, photograph one QR, restore at home.

Stdlib-first. No network, no login. Encryption: ChaCha20 (RFC 8439,
implemented here) + HMAC-SHA256 encrypt-then-MAC. Addressing: real CIDv1
(raw codec 0x55, sha2-256 multihash, base32 multibase 'b') over ciphertext
blocks. Honest limits: this is not a full IPFS dag-pb/dag-cbor graph and
does not pin anywhere; a CID here names a block you must transport or pin
with external tooling. Non-clonability is simulated by protocol (one-time
burn + hash-chained ledger), not physics: a photographed payload is
classical information and copyable until burned.
"""
import argparse
import base64
import hashlib
import hmac
import json
import os
import struct
import sys
import time
from pathlib import Path

CHUNK = 256 * 1024

# ---------- ChaCha20 (RFC 8439) ----------
def _rotl(v, c):
    return ((v << c) & 0xFFFFFFFF) | (v >> (32 - c))

def _qr(a, b, c, d, x):
    x[a] = (x[a] + x[b]) & 0xFFFFFFFF; x[d] ^= x[a]; x[d] = _rotl(x[d], 16)
    x[c] = (x[c] + x[d]) & 0xFFFFFFFF; x[b] ^= x[c]; x[b] = _rotl(x[b], 12)
    x[a] = (x[a] + x[b]) & 0xFFFFFFFF; x[d] ^= x[a]; x[d] = _rotl(x[d], 8)
    x[c] = (x[c] + x[d]) & 0xFFFFFFFF; x[b] ^= x[c]; x[b] = _rotl(x[b], 7)
    return x

def chacha20(key: bytes, nonce: bytes, data: bytes, counter: int = 0) -> bytes:
    consts = b"expand 32-byte k"
    state0 = list(struct.unpack("<4I", consts) + struct.unpack("<8I", key)
                  + (counter,) + struct.unpack("<3I", nonce))
    out = bytearray()
    for off in range(0, len(data), 64):
        x = state0[:]
        for _ in range(10):
            _qr(0, 4, 8, 12, x); _qr(1, 5, 9, 13, x)
            _qr(2, 6, 10, 14, x); _qr(3, 7, 11, 15, x)
            _qr(0, 5, 10, 15, x); _qr(1, 6, 11, 12, x)
            _qr(2, 7, 8, 13, x); _qr(3, 4, 9, 14, x)
        block = struct.pack("<16I", *[((x[i] + state0[i]) & 0xFFFFFFFF)
                                       for i in range(16)])
        chunk = data[off:off + 64]
        mixed = int.from_bytes(chunk, "little") ^ int.from_bytes(
            block[:len(chunk)], "little")
        out += mixed.to_bytes(len(chunk), "little")
        state0[12] += 1
    return bytes(out)

def _subkey(key: bytes, label: bytes) -> bytes:
    return hmac.new(key, label, hashlib.sha256).digest()

def encrypt(key: bytes, plaintext: bytes, aad: bytes) -> bytes:
    """nonce(12) || ciphertext || mac(32)."""
    nonce = os.urandom(12)
    ct = chacha20(_subkey(key, b"enc"), nonce, plaintext)
    mac = hmac.new(_subkey(key, b"mac"), aad + nonce + ct, hashlib.sha256).digest()
    return nonce + ct + mac

def decrypt(key: bytes, blob: bytes, aad: bytes) -> bytes:
    nonce, ct, mac = blob[:12], blob[12:-32], blob[-32:]
    expect = hmac.new(_subkey(key, b"mac"), aad + nonce + ct, hashlib.sha256).digest()
    if not hmac.compare_digest(mac, expect):
        raise ValueError("MAC verification failed: wrong key or tampered data")
    return chacha20(_subkey(key, b"enc"), nonce, ct)

# ---------- CIDv1 (raw, sha2-256, base32) ----------
def cid_of(data: bytes) -> str:
    digest = hashlib.sha256(data).digest()
    cid_bytes = bytes([0x01, 0x55, 0x12, 0x20]) + digest
    return "b" + base64.b32encode(cid_bytes).decode().lower().rstrip("=")

# ---------- Pack ----------
def pack(src: Path, out: Path, key: bytes | None = None) -> dict:
    key = key or os.urandom(32)
    shards_dir = out / "shards"
    shards_dir.mkdir(parents=True, exist_ok=True)
    files = []
    paths = sorted(p for p in src.rglob("*") if p.is_file()) if src.is_dir() else [src]
    for p in paths:
        rel = str(p.relative_to(src)) if src.is_dir() else p.name
        data = p.read_bytes()
        shard_cids = []
        for i in range(0, max(len(data), 1), CHUNK):
            chunk = data[i:i + CHUNK]
            blob = encrypt(key, chunk, aad=f"{rel}:{i}".encode())
            cid = cid_of(blob)
            (shards_dir / cid).write_bytes(blob)
            shard_cids.append(cid)
        files.append({"path": rel, "size": len(data),
                      "sha256": hashlib.sha256(data).hexdigest(),
                      "shards": shard_cids})
    manifest = {"format": "cid-rescue/1", "created": int(time.time()),
                "files": files}
    manifest_blob = encrypt(key, json.dumps(manifest, sort_keys=True).encode(),
                            aad=b"manifest")
    pack_cid = cid_of(manifest_blob)
    (out / "manifest.enc").write_bytes(manifest_blob)
    return {"cid": pack_cid, "key": base64.urlsafe_b64encode(key).decode(),
            "files": len(files), "shards": sum(len(f["shards"]) for f in files)}

def claim_payload(cid: str, key_b64: str | None) -> str:
    payload = f"cid-rescue://claim?cid={cid}"
    if key_b64:
        payload += f"&key={key_b64}"
    return payload

def write_qr(payload: str, out_png: Path) -> bool:
    """QR via segno if available; False -> caller falls back to text."""
    try:
        import segno
    except ImportError:
        return False
    segno.make(payload, error="m").save(str(out_png), scale=8, border=2)
    return True

# ---------- Ledger (hash-chained, append-only) ----------
class Ledger:
    def __init__(self, path: Path):
        self.path = path
        self.entries = []
        if path.exists():
            self.entries = [json.loads(l) for l in path.read_text().splitlines() if l]
            self.verify()

    def verify(self):
        prev = "0" * 64
        for e in self.entries:
            body = {k: e[k] for k in ("seq", "ts", "event", "cid", "prev")}
            digest = hashlib.sha256(
                json.dumps(body, sort_keys=True).encode()).hexdigest()
            if e["prev"] != prev or e["hash"] != digest:
                raise ValueError(f"ledger chain broken at seq {e['seq']}")
            prev = e["hash"]

    def append(self, event: str, cid: str) -> dict:
        prev = self.entries[-1]["hash"] if self.entries else "0" * 64
        body = {"seq": len(self.entries), "ts": int(time.time()),
                "event": event, "cid": cid, "prev": prev}
        body["hash"] = hashlib.sha256(
            json.dumps(body, sort_keys=True).encode()).hexdigest()
        self.entries.append(body)
        with self.path.open("a") as f:
            f.write(json.dumps(body) + "\n")
        return body

    def burned(self, cid: str) -> bool:
        return any(e["event"] == "burn" and e["cid"] == cid for e in self.entries)

# ---------- Claim / unpack ----------
def claim(pack_dir: Path, cid: str, key_b64: str, dest: Path,
          ledger_path: Path) -> dict:
    key = base64.urlsafe_b64decode(key_b64)
    manifest_blob = (pack_dir / "manifest.enc").read_bytes()
    if cid_of(manifest_blob) != cid:
        raise ValueError("CID does not match manifest block")
    ledger = Ledger(ledger_path)
    if ledger.burned(cid):
        raise ValueError("token already burned: second claim rejected")
    manifest = json.loads(decrypt(key, manifest_blob, aad=b"manifest"))
    restored = []
    for f in manifest["files"]:
        data = bytearray()
        for i, shard_cid in enumerate(f["shards"]):
            blob = (pack_dir / "shards" / shard_cid).read_bytes()
            if cid_of(blob) != shard_cid:
                raise ValueError(f"tampered shard {shard_cid}")
            data += decrypt(key, blob, aad=f"{f['path']}:{i * CHUNK}".encode())
        if hashlib.sha256(bytes(data)).hexdigest() != f["sha256"]:
            raise ValueError(f"hash mismatch restoring {f['path']}")
        target = dest / f["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(bytes(data))
        restored.append(f["path"])
    entry = ledger.append("burn", cid)
    return {"cid": cid, "restored": restored, "ledger_seq": entry["seq"],
            "ledger_hash": entry["hash"], "confirmation": "all data saved"}

# ---------- CLI ----------
def main(argv=None):
    ap = argparse.ArgumentParser(prog="cid-rescue")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pack"); p.add_argument("src"); p.add_argument("out")
    p.add_argument("--embed-key", action="store_true",
                   help="put key in QR payload (photo alone is bearer)")
    c = sub.add_parser("claim"); c.add_argument("pack_dir"); c.add_argument("cid")
    c.add_argument("key"); c.add_argument("dest")
    c.add_argument("--ledger", default="cid-rescue-ledger.jsonl")
    args = ap.parse_args(argv)
    if args.cmd == "pack":
        result = pack(Path(args.src), Path(args.out))
        payload = claim_payload(result["cid"],
                                result["key"] if args.embed_key else None)
        qr_path = Path(args.out) / "claim-qr.png"
        qr_ok = write_qr(payload, qr_path)
        print(f"CID: {result['cid']}")
        print(f"KEY (shown once, store separately): {result['key']}")
        print(f"files={result['files']} shards={result['shards']}")
        print(f"QR: {qr_path if qr_ok else 'segno unavailable; payload below'}")
        print(f"payload: {payload}")
    else:
        receipt = claim(Path(args.pack_dir), args.cid, args.key,
                        Path(args.dest), Path(args.ledger))
        print(json.dumps(receipt, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
