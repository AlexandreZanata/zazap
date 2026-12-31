# Zazap performance gaps and optimizations

**Scope:** actionable gaps for the native client, based on measured UI/M3-M5 work and code review. Measurements
that did not exist are labelled "unmeasured"; nothing here is presented as a measurement when it is an estimate.

## Measured baseline (already in repo)

- UI demo Linux, Blood 0.0.28 (`docs/BENCHMARK.md` §7, `bench/results/zazap_ui_linux.json`):
  synthetic 10k chats/100k messages frame p50 0.478 ms / p95 0.51 ms / p99 0.547 ms (headless Scene),
  search 15.3 ms, headless idle RSS 49.9 MiB, 0 idle redraws; real window first frame 135.9 ms warm /
  147.7 ms evicted, CPU 0.13 s/30 s, 1 process, binary 1.900 MiB, but real-window idle/peak RSS 192.4 MiB
  (wgpu-native/EGL software fallback) — a renderer footprint gap, not UI data cost.
- M3/M4 test execution exercises pure-Blood AES/XEdDSA/Noise/Signal and bsqlite migrations; no formal
  throughput harness yet (gap below).

## M6 mock messaging benchmark

`bench/m6_protocol_bench.py` runs `zazap bench --dir <tmp> --iterations 100` three times; raw data is in
`bench/results/zazap_m6_linux.json`. Measured on Linux: 100 mock roundtrips (send_text + receive_wire +
delivery receipt + receive receipt, each writing real SQLite) median 5856 ms, range 3754–10989 ms,
avg 58.6 ms/roundtrip, RSS ~7.9 MiB. The wide run-to-run spread and ~40–100 ms/op point directly at the
store-open/SQL-parse cost per call (each API call opens a fresh writer and bsqlite performs admission/lease
work): this is the highest-priority M6 performance gap — keep a single long-lived Store in client/watch loops,
add prepared statement caching, and batch message+session+outbox writes in one transaction.

## M7 group messaging benchmark

`bench/m7_group_bench.py` runs `zazap bench-group --dir <tmp> --iterations 50` three times; raw data is in
`bench/results/zazap_m7_linux.json`. Measured on Linux: 50 mock group roundtrips (sender-key
`send_group_text` + `receive_group_wire` over real SQLite stores) median 6898 ms, range 4985–7607 ms,
avg 138.0 ms/roundtrip (range 99.7–152.1 ms), RSS ~8.3 MiB. This is ~2.4x slower than the M6 1:1 mock
roundtrip because each group operation opens SQLite and reloads/rewrites group metadata, membership and
sender-key state plus the message row. Same top optimization: long-lived Store handles, prepared statement
cache and single-transaction batch for state + message + outbox writes.

## M8 media benchmark

`bench/m8_media_bench.py` runs `zazap bench-media --dir <tmp> --iterations 30` three times; raw data is in
`bench/results/zazap_m8_linux.json`. Measured on Linux: 30 mock media roundtrips (validate + AES-CBC/HMAC
encrypt + cache write + mock CDN upload + descriptor wire + chunked download/decrypt + cache read) median
5040 ms, range 3880–5976 ms, avg 168.0 ms/roundtrip (range 129.3–199.2 ms), RSS ~8.4 MiB. The hot path is
dominated by per-call SQLite open/parse/lease and filesystem writes; the pure-Blood AES-CBC cost is also
notable for larger payloads. Prioritize long-lived Store handles, prepared statements, single-transaction
media records, and streaming chunked I/O instead of holding whole payloads in memory.

## M9 social benchmark

`bench/m9_social_bench.py` runs `zazap bench-social --dir <tmp> --iterations 20` three times; raw data is in
`bench/results/zazap_m9_linux.json`. Measured on Linux: 20 mock social roundtrips (post status + view + react
+ channel update + channel view + channel reaction over real SQLite) median 13,743 ms, range 12,568–16,267 ms,
avg 687 ms/roundtrip (range 628–813 ms), RSS ~8.8 MiB. Each iteration performs six separate API calls that
each open SQLite and update rows; this is the same per-call store-open cost documented in M6–M8. Long-lived
Store handles, prepared statements and batched transactions are the top optimization across all phases.

## M10 call benchmark

`bench/m10_call_bench.py` runs `zazap bench-call --dir <tmp> --iterations 15` three times; raw data is in
`bench/results/zazap_m10_linux.json`. Measured on Linux: 15 mock call roundtrips (start call + connect +
activate + media/screen update + end + favorite over real SQLite) median 11,958 ms, range 9,768–12,210 ms,
avg 797 ms/roundtrip (range 651–814 ms), RSS ~8.5 MiB. Each iteration performs six separate API calls that
each open SQLite and rewrite the call record/event rows; this matches the M6–M9 per-call store-open gap.
Long-lived Store handles, prepared statements and batched call+event+participant transactions are the
top optimization before live calls.

## M11 business benchmark

`bench/m11_business_bench.py` runs `zazap bench-business --dir <tmp> --iterations 15` three times; raw data is in
`bench/results/zazap_m11_linux.json`. Measured on Linux: 15 mock business roundtrips (create cart order +
place/confirm/complete + expand quick reply + assign label over real SQLite) median 4,738 ms, range
4,370–10,146 ms, avg 316 ms/roundtrip (range 291–676 ms), RSS ~8.8 MiB. Each iteration performs six separate
API calls that open SQLite and update product/order/label rows; the same per-call store-open gap dominates.

## Final local benchmark summary (M13)

`bench/final_summary.py` aggregates all M6–M11 raw Linux mock benchmark files into
`bench/results/zazap_final_linux.json` (6 benchmark files, 3 runs each, local deterministic
workloads, no live network). Latest medians: M6 1:1 mock 5,856 ms/100 ops (~58.6 ms avg, RSS
7.9 MiB); M7 group 6,898 ms/50 ops (~138 ms avg, RSS 8.3 MiB); M8 media 5,040 ms/30 ops
(~168 ms avg, RSS 8.4 MiB); M9 social 13,743 ms/20 ops (~687 ms avg, RSS 8.8 MiB); M10 calls
11,958 ms/15 ops (~797 ms avg, RSS 8.5 MiB); M11 business 4,738 ms/15 ops (~316 ms avg,
RSS 8.8 MiB). Cross-cutting bottleneck remains per-call SQLite open/statement parse; binary
size budget verified (<20 MiB; M13 local Linux release binary ~5.95 MiB vs WhatSie baseline
1345 MiB install footprint). UI real-window memory gap (~192 MiB RSS vs 64/128 MiB targets)
from M12/BENCHMARK remains an open renderer risk; Windows performance measurements are
still pending separate Windows runs.

## Prioritized gaps

| Area | Gap / hot path | Proposed optimization | Status |
|---|---|---|---|
| XEdDSA scalar multiplication | `point_add` unpacked `GF_D2` from bytes on every point add (~512 adds per scalar mult) | Hoist `GF_D2` unpack once per `point_mul`/verify (implemented in `pkg/wacrypto/xeddsa.blood`); next: 4-bit fixed-base window/table for base-point multiplication and Jacobian mixed addition | First hoist implemented; window precompute pending |
| XEdDSA signing/verification | 256-step double-and-add with two point additions per bit and field inversion via generic `gf_pow` | Fixed-base precomputed table (basepoint), batch/affine normalization, dedicated `fe_invert` chain; benchmark sign/verify ops/s before/after | Pending (measure first) |
| AES/HMAC (Signal path) | Pure-Blood AES `gmul` recomputes 8-step multiplication per byte/column every round; per-message key expansion each message | Precompute AES T-tables/xtime tables at compile/runtime; reuse `AesGcmKey`/round keys across frames; compare with a SIMD/hardware backend behind a non-core adapter only if owner approves | Pending (profile first) |
| Noise/transport | `std.crypto.aes_gcm_seal/open` called with key bytes; each call re-derives key schedule; frame path allocates `Vec` for ciphertext + framing; `WsConn.recv` copies binary payload into a new `Vec` | Keep `AesGcmKey` in `CipherState`; reuse a bounded receive buffer / frame decoder; batch small writes (magic/header+length+frame in one buffer) | Pending |
| Media pipeline | Media upload/download holds full payload/hash/chunks in memory; download uses whole-file reads from mock CDN; cache file writes whole buffers; no streaming or resumable partial on disk yet | Stream chunk files with bounded buffers, resume partial from disk, hash incrementally, move media bytes out of SQLite metadata path | Pending |
| Receive/decrypt loop | `waclient` mock path uses synchronous copies; real dispatch should avoid decoding nodes twice and avoid cloning large BLOBs | Zero-copy WABinary slice decode for trusted inbound frames, bounded buffers, drop large payloads after persistence; parser streaming limits | Pending |
| Store/SQLite | Every `exec_params`/`query_params` parses SQL and binds values individually; session/group/sender-key/media/social/call/business state update per event may write one row at a time; WAL sync defaults FULL | Prepare/cache statements in a bounded LRU; batch per-turn writes in one `BEGIN IMMEDIATE`; tune `synchronous=NORMAL` only with documented durability tradeoff; keep indexes on `messages(chat,timestamp)` and `outbox(chat)` | Indexes added in M4/M6/M7; statement cache/batching pending |
| Session serialization | Full session blob re-encoded on every save; skipped-key list grows up to 1000 entries | Incremental/packed encoding, cap skipped-key memory with LRU/expiry, prefer compact fixed-width counters | Pending |
| Crypto memory hygiene | Secret key material lives in ordinary arrays/Vec; zeroization is not systematic | Wrap secret buffers in `std.crypto.Secret`/`wipe` at boundaries; avoid logging errors with values (already enum-only) | Pending |
| Renderer (UI/full client) | Real window 192 MiB RSS vs 50 MiB core, due wgpu/EGL/LLVM fallback; software fallback retains swapchain/texture allocations | Prefer hardware Vulkan backend where available; lazy font/atlas allocation; release renderer resources when hidden/minimized; measure with `bench/zazap_ui_bench.py` after each change | Open risk; reported honestly in `docs/BENCHMARK.md` |
| Calls media | No native WebRTC/SRTP transport, capture/playback or OS permission portal adapter yet; pure core only holds signaling/SDP/state/keys | Integrate platform capture/permission adapter (M12) and bounded media engine behind feature gate; measure handshake/CPU/RSS under ZA_LIVE=1 before claiming call support | Pending |
| Transport/TLS | Pure-Blood TLS + WebSocket in `http`/`tls` is CPU-bound and unaudited; live path allocates per record | Keep one connection, coalesce writes, cap frame size; benchmark handshake/throughput under `ZA_LIVE=1`; evaluate `tls.awslc` behind a platform adapter if owner approves a non-pure backend | Pending |
| Search/dataset | Synthetic search scans up to 100k messages (~15 ms for the test query) | Inverted index by lowercased token/chat with generation cancellation; incremental index update on local send; cap candidate set | Pending |
| Startup | Real window first frame 135–148 ms is within target but dominated by renderer/font init | Measure per-phase timings (`--startup-probe`), defer non-essential font/atlas work and prefs I/O until after first frame | Partial (startup probe implemented) |

## Measurement plan

Add a small native microbenchmark (not present yet) for AES-256-CBC blocks/s, HMAC/HKDF ops/s, XEdDSA sign/verify
ms, Noise handshake ms, WABinary encode/decode MB/s, Signal ratchet encrypt/decrypt ms and SQLite
insert/read ops/s; run 3+ repetitions per platform and store raw JSON under `bench/results/`. Until then the
table above distinguishes structural findings from measurements.
