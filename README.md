# cid-rescue — photograph one QR, your agent restores everything

You are on a computer that is not yours. No login, no Drive, no email.
Your work sits in a sandbox that auto-deletes when the event ends. You
have a minute between presentations and a phone camera.

That minute is enough.

## How-To: the minute-window rescue

On the stand computer (internet yes, personal accounts no):

```bash
python3 cid_rescue.py pack ./my-work ./pack --embed-key
```

This chunks every file into content shards, encrypts each shard
(ChaCha20 + HMAC-SHA256, key generated fresh and shown once), builds an
encrypted manifest, and names the whole pack by a real CIDv1
(raw codec, sha2-256 multihash, base32). It prints the CID, the key,
and writes `claim-qr.png` — a QR of the claim payload.

Photograph the QR. Walk away. For everyone else in the room, nothing
happened: you typed for a couple of minutes and took a picture.

At home, your agent decodes the photo and claims:

```bash
python3 cid_rescue.py claim ./pack <CID> <KEY> ./restored
```

Every shard hash is verified against its CID, every file hash against
the manifest, and the claim burns the token in a hash-chained,
append-only ledger. A second claim is rejected. The receipt says:
all data saved.

## Honest limits

- **Transport is yours.** A CID names content; it does not move it.
  Pin the pack with IPFS/Filecoin tooling, or carry the `pack/`
  directory however you can. This library works fully offline and
  never logs in anywhere.
- **Not a full IPFS graph.** CIDs here identify raw ciphertext blocks
  (manifest + shards). No dag-pb/dag-cbor linking, no pinning service.
- **No-cloning is simulated, not physical.** A photographed payload is
  classical information — copyable until burned. One-time burn plus
  the immutable ledger give you quantum-money behaviour by protocol:
  first claim wins, replay is rejected, the ledger proves the order.
- **Key handling.** `--embed-key` puts the key in the QR: the photo
  alone is a bearer capability. Without it, QR carries only the CID
  and the key travels separately — safer, one more thing to carry.
- **Speed.** Pure-Python ChaCha20, roughly a few hundred KB/s. Fine
  for proofs and notes in a minute window; bring a real crypto
  library for gigabytes.
- **QR** uses `segno` if installed; otherwise the payload text is
  printed and can be photographed as text.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Roundtrip byte-identical, wrong key fails, tampered shard detected,
second claim after burn rejected, CID changes if any file changes,
ledger chain detects edits, ChaCha20 checked against the RFC 8439
vector.

## Origin

Built after a real incident at a public event: insight on a stand
computer, politely asked to free it, work headed for an auto-deleting
archive, rescue by photographing a web link. The IPFS/QR version did
not happen that day. This library makes it happen next time.
