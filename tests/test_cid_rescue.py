import base64
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cid_rescue as cr


class TestCidRescue(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.src = self.root / "work"
        (self.src / "sub").mkdir(parents=True)
        (self.src / "proof.lean").write_bytes(b"theorem prizoner : True := trivial\n" * 100)
        (self.src / "sub" / "notes.md").write_bytes("Growing Reward is Enough\n".encode())
        (self.src / "empty.txt").write_bytes(b"")
        (self.src / "big.bin").write_bytes(os.urandom(600_000))
        self.pack_dir = self.root / "pack"
        self.ledger = self.root / "ledger.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def test_roundtrip_byte_identical(self):
        r = cr.pack(self.src, self.pack_dir)
        receipt = cr.claim(self.pack_dir, r["cid"], r["key"],
                           self.root / "restored", self.ledger)
        self.assertEqual(receipt["confirmation"], "all data saved")
        for p in self.src.rglob("*"):
            if p.is_file():
                q = self.root / "restored" / p.relative_to(self.src)
                self.assertEqual(p.read_bytes(), q.read_bytes(), str(p))

    def test_wrong_key_fails(self):
        r = cr.pack(self.src, self.pack_dir)
        bad = base64.urlsafe_b64encode(os.urandom(32)).decode()
        with self.assertRaises(ValueError):
            cr.claim(self.pack_dir, r["cid"], bad, self.root / "x", self.ledger)

    def test_tampered_shard_detected(self):
        r = cr.pack(self.src, self.pack_dir)
        shard = next((self.pack_dir / "shards").iterdir())
        blob = bytearray(shard.read_bytes()); blob[20] ^= 1
        shard.write_bytes(bytes(blob))
        with self.assertRaises(ValueError):
            cr.claim(self.pack_dir, r["cid"], r["key"], self.root / "x", self.ledger)

    def test_second_claim_after_burn_rejected(self):
        r = cr.pack(self.src, self.pack_dir)
        cr.claim(self.pack_dir, r["cid"], r["key"], self.root / "a", self.ledger)
        with self.assertRaises(ValueError):
            cr.claim(self.pack_dir, r["cid"], r["key"], self.root / "b", self.ledger)

    def test_cid_changes_if_file_changes(self):
        r1 = cr.pack(self.src, self.pack_dir)
        (self.src / "proof.lean").write_bytes(b"changed")
        r2 = cr.pack(self.src, self.root / "pack2")
        self.assertNotEqual(r1["cid"], r2["cid"])

    def test_ledger_chain_verifies_and_detects_edit(self):
        r = cr.pack(self.src, self.pack_dir)
        cr.claim(self.pack_dir, r["cid"], r["key"], self.root / "a", self.ledger)
        cr.Ledger(self.ledger).verify()
        text = self.ledger.read_text().replace('"burn"', '"burnx"')
        self.ledger.write_text(text)
        with self.assertRaises(ValueError):
            cr.Ledger(self.ledger)

    def test_chacha20_rfc8439_vector(self):
        # RFC 8439 A.1 vector #1: zero key/nonce, counter 0
        out = cr.chacha20(bytes(32), bytes(12), bytes(64))
        self.assertEqual(
            out.hex(),
            "76b8e0ada0f13d90405d6ae55386bd28bdd219b8a08ded1aa836efcc8b770dc7"
            "da41597c5157488d7724e03fb8d84a376a43b8f41518a11cc387b669b2ee6586")

    def test_qr_payload(self):
        r = cr.pack(self.src, self.pack_dir)
        payload = cr.claim_payload(r["cid"], r["key"])
        self.assertIn(r["cid"], payload)
        qr = self.root / "qr.png"
        if cr.write_qr(payload, qr):
            self.assertGreater(qr.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
