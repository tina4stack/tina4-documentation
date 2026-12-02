# Task: binary stream chunks, reserved handler argument names, binary Api bodies (3.13.169 sweep, task B)

**Outcome:** binary bytes survive `response.stream()` and the buffered `Api` verbs in all four
frameworks, and a path parameter named `request`/`req`/`response`/`res` never replaces the
handler's own request or response argument. Source issues: tina4-nodejs#228, #233, #234.

## Scope
- [x] Read the issues, CONTRACT-MAP, ADR-0060 + `api_stream_contract.json`, feature 081
- [x] #228 reproduce in all four (real server, real bytes): fault in Node only
- [x] #228 Node fix: write Buffer/Uint8Array chunks as bytes; SSE heartbeat only on `text/event-stream`
- [x] #228 regression pins in Python, PHP (both transports), Ruby
- [x] #233 reproduce in all four (real server): fault in ALL FOUR
- [x] #233 fix Node, Python, PHP, Ruby (reserved names/type hints bind before path params)
- [x] #233 Python: also bind position by position (`(request, id, response)` got the id as `request`)
- [x] #234 value check: PHP/Ruby buffered verbs already binary-safe; Python/Node lossy; `download` is
      binary-safe to disk everywhere; `stream_bytes` has no status/headers
- [x] #234 ADR-0109 (no new method; non-UTF-8 body = raw bytes); Python + Node fixed, PHP + Ruby pinned
- [x] Feature 081 + DECISIONS.md updated
- [x] ADR-0109 ACCEPTED by the maintainer (2026-12-02). No shared `api_contract.json` exists yet
      (feature 081 AC-03, owed), so the invariant is recorded in the ADR for when it is written
- [x] Node `test/sse.test.ts`: the hand-built `ServerResponse` stand-in (whose `write()` called
      `toString()` and hid #228) replaced by real-socket cases on a real `startServer()`, read by a
      raw `net` client parsing the chunked framing; the octet-stream content-type case dropped as
      covered by `test/streamBinary.test.ts`

## Parity
| Fault | Python | PHP | Ruby | Node |
|---|---|---|---|---|
| #228 stream bytes decoded as text | not present (pinned) | not present (pinned, built-in + php -S) | not present (pinned) | ✅ fixed |
| #228 heartbeat in non-SSE body | n/a (no heartbeat) | n/a | n/a | ✅ fixed |
| #233 path param replaces request/response arg | ✅ fixed | ✅ fixed (typed handler TypeError'd) | ✅ fixed | ✅ fixed |
| #234 buffered body lossy for non-UTF-8 | ✅ fixed | not present (pinned) | not present (pinned) | ✅ fixed |

## Tests (written first, real - no mocks, positive + negative, each mutation-proved)
- [x] Node `test/streamBinary.test.ts`, `test/reservedHandlerArgNames.test.ts`, `test/apiBinaryBody.test.ts`
- [x] Python `tests/test_stream_binary_and_reserved_args.py`, `tests/test_api_binary_body.py`
- [x] PHP `tests/SSEWireTest.php` (new binary case), `tests/ReservedHandlerArgNamesTest.php`, `tests/ApiBinaryBodyTest.php`
- [x] Ruby `spec/stream_binary_and_reserved_args_spec.rb`, `spec/api_binary_body_spec.rb`

## Bugs
- [x] Node `res.stream()` decodes Buffer chunks (tina4-nodejs#228)
- [x] Node heartbeat writes `: keep-alive` into non-SSE streams (tina4-nodejs#228)
- [x] Path param named like the handler's request/response argument wins, all four (tina4-nodejs#233)
- [x] Python appends path params before request/response regardless of position
- [x] Python + Node buffered `Api` body lossy for non-UTF-8 (tina4-nodejs#234)
- [x] Node `test/sse.test.ts` stand-in hid #228 (its fake `write()` decoded chunks): replaced with
      real-socket tests, 9 mutations red (headers, coalesced writes, no end anywhere, rethrow,
      no cleanup, no disconnect check, heartbeat at 0, wrong return value). Removing only
      `stream()`'s own `end()` is an equivalent mutant: dispatch ends the response after the handler.

## PRs
- tina4stack/tina4-nodejs#240 (Fixes #228, #233, #234)
- tina4stack/tina4-python#345
- tina4stack/tina4-php#398
- tina4stack/tina4-ruby#202
- tina4stack/tina4-documentation#229 (this plan + ADR-0109)

## Commits
- nodejs 899bed7  fix(response): stream() sends Buffer/Uint8Array chunks byte-for-byte
- nodejs f4373bf  fix(router): request/response argument names win over a same-named path param
- nodejs 2126784  fix(api): keep a binary response body as a Buffer (ADR-0109)
- nodejs baf46460 test(sse): run the stream() cases on a real server, drop the stand-in
- python a52e37a7 fix(router): request/response argument names win over a same-named path param
- python e1ffc42f fix(api): keep a binary response body as bytes (ADR-0109)
- python a0fec14a fix(router): a defaulted extra handler parameter keeps its default (CI caught the first binder filling AutoCRUD's `_cls=model_class`)
- php 6ff8f1c6    fix(router): request/response arguments win over a same-named path param
- php d5b0de68    test: pin byte-exact binary streaming and binary Api bodies
- ruby dd73873    fix(router): request/response block params win over a same-named path param
- ruby 7cd79b6    test(api): pin binary response bodies byte-for-byte (ADR-0109)

## Status: In Progress (PRs open, awaiting CI and review)
