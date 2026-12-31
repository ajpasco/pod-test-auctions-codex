# Verify a Lotline close offline

1. Open **Standalone verifier** on the auction’s verification page and choose **Download JSON**.
2. [Download the verifier source (ZIP)](https://github.com/ajpasco/pod-test-auctions-codex/archive/refs/heads/main.zip)
   from GitHub. Extract the archive and open the folder containing `tools` and `web`.
3. Save the downloaded log in that folder as `auction-log.json`. With Node.js LTS
   (22.18 or later) installed, open a terminal there and run the command below.
   It works offline without installing any packages.

```sh
node tools/verifier/verify.mjs auction-log.json
```

To run from a smaller folder, keep these two files at the same relative paths
alongside the JSON. The [MIT License](LICENSE) covers only these files.

- `tools/verifier/verify.mjs` runs the command.
- `web/lib/verify/closed.ts` implements the shared checks.

Include `tools/verifier/LICENSE` when redistributing the verifier.

The command prints JSON with the recorded fingerprint, title, original rule
version, six check results and the replayed bidder number and price in cents.
Exit 0 means all applicable checks passed. Exit 1 means **Check failed**.
Look for the first affected event number (`entry`) and accepted bid number
(`bid`) in each failed check. Exit 2 indicates unreadable input.

The browser and command share [the verifier](../../web/lib/verify/closed.ts).
Rule version 1 checks the SHA-256 chain over the preceding lowercase fingerprint
and sorted, compact UTF-8 event JSON, starting with 64 zeros. It checks each
revealed amount in decimal cents followed by its 32 salt bytes against the
bid seal. It replays the last opening terms, bids, ties, leader increases,
price caps and deadline extensions in sequence and checks the seller marker.
An unsupported version fails verification. A no-bid close must be Unsold
without a winner or sale price.

This evidence covers accepted records and the recorded outcome. It cannot
establish account collusion, refused bids or internal access to maximums.
Bidder numbers belong to one auction. Compare the recorded fingerprint
with an independent copy when available. The local checks run without it.
