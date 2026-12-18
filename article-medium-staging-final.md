# Medium staging — ready to publish, NOT published
# Pavel fresh-eyes review before release. Repo creation blocked 2026-12-18:
# GitHub App returned 403 on create_repository; intended URL below goes live
# once repo is created/granted. Do not publish until URL verified live.

**Title:** How to Rescue Your Work From a Computer That Isn't Yours, With One Photograph
**Subtitle:** Growing Reward is Enough, a priZoner dilemma, and a tiny library that turns a photographed QR into quantum money by protocol
**Publication:** @cherkashin (private experiences)
**Tags:** Artificial Intelligence, Agents, Quantum Computing, IPFS, How To
**Hero image prompt:** Warm pencil illustration, a guest at a public tech-event booth photographing a glowing QR code on a stand computer monitor with a phone, agents as small friendly robots at home unpacking glowing content shards from the photograph, online golf game on a neighbouring screen, humorous, no logos, no readable text except a simple QR pattern.
**Hero alt text:** A guest photographs a QR code on a stand computer while home agents restore the work from the picture.

---

There is a special kind of computer at public tech events: the stand
computer. It belongs to everyone, which means it belongs to no one,
which means that whatever genius you produce on it has the lifespan
of a soap bubble.

I was sitting at one of these, at a Google event, when the insight
arrived — as insights do, at the worst possible address. I had been
playing with a Lean proof of the prisoner's dilemma, and somewhere
between the booths it flipped: add one letter and the game changes
sign. Not *prisoner* — *priZoner*. A prize game, like the TV shows,
where the reward grows when you share it. Growing Reward is Enough,
I wrote, answering Silver, Singh, Precup and Sutton's *Reward is
Enough* (2021) from inside their own house, on their own machine.

The machine, however, was needed for a scheduled presentation. I was
asked to free it — politely, insistently, and entirely reasonably.
My work would be moved to a local archive, the kind that deletes
itself when the event ends. The chat was even titled "quantum
money", which did not help my case. Materials like these, I was
told with sympathy, simply cannot be taken away. There is no way.

There was no login. No Drive, no email, no personal accounts — quite
rightly, it was a public machine. I had a minute between
presentations, a phone camera, and agents at home who are very good
at receiving things.

In reality, that day, I photographed a web link and that was that.
This article is about the version that did not happen — and the small
library we built afterwards so that next time, it does. Everything
below works today; it just works *now*, not retroactively. That is
the whole joke, and also the serious point.

## The minute-window rescue

Here is the procedure, for the next stand computer that tries to eat
your insight.

**Minute zero.** Your agents have already written you a tiny library,
`cid-rescue`, and tested the channel. It needs no installation, no
accounts, no network. Pure Python, standard library.

**Minute one.** You run one command:

```bash
python3 cid_rescue.py pack ./my-work ./pack --embed-key
```

The library slices your files into content shards, encrypts each one
with a fresh key, builds an encrypted manifest, and names the whole
pack with a CID — a content identifier, the IPFS way of saying "this
exact pile of bytes, no other". Then it draws a QR code on the
screen: the claim payload, CID plus key.

You photograph the screen.

For the employee who archived your "quantum money" chat, nothing has
happened. A guest typed for a couple of minutes, took a picture of
the monitor — tourists do that — and finally left, no longer
blocking the real clients from the online golf game that an agent
swarm had built in one go. Everyone's day improves.

**At home.** Your agent decodes the photograph and claims the pack.
Every shard is checked against its hash, every file against the
manifest. The claim burns the token in a hash-chained ledger: first
claim wins, a second claim is rejected, and the ledger proves the
order forever. Your agent sends you the only message that matters:
all data saved.

## Why this is quantum money (a simulation, honestly labelled)

I called the chat "quantum money" before I had the library, and I
stand by the name — with the labels attached.

A photographed CID is a bearer capability: whoever holds the photo
holds the claim. Until somebody claims it, the token is unresolved —
unclaimed or claimed, restored by this agent or that one. Call that
the superposition analogue; the claim is the measurement. The sender
and the home agent share correlated knowledge through the CID and
the ledger, so a state change on one side is visible on the other.
Entanglement, by protocol.

The honest gap: a photograph is classical information. It copies
perfectly. Real quantum money gets no-cloning from physics; we get
it from the burn. One claim, then the token is ash, and the
immutable ledger remembers who was first. Simulation is honest when
it says where protocol replaces physics.

## What you need, and what you don't

You need: a minute, a camera, agents (or a future self) who can
receive. You don't need: a login, a Drive, an email account, or
anyone's permission to remember your own thoughts.

One limit, stated plainly: a CID names content, it does not move
it. Pin the pack with IPFS or Filecoin tooling, or carry the folder
however the venue allows. The library itself never touches the
network — on a stand computer, that is a feature.

Next time the archive starts deleting itself, I will type for two
minutes, photograph the screen, and leave the golf to the clients.

Growing reward is enough. So is one photograph.

---

*Repo: https://github.com/pashamango/cid-rescue — article draft, unpublished.*
Tests: roundtrip byte-identical, wrong key fails, tampered shard
detected, second claim after burn rejected.*
