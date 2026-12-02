# Task: SSO JWKS verification (`TINA4_SSO_VERIFY=jwks`) in all four frameworks

**Outcome:** an OpenID Connect provider without an introspection endpoint (Microsoft
Entra ID) works with Tina4 SSO: `TINA4_SSO_VERIFY=jwks` verifies the ID token against
the provider's JWKS in Python, PHP, Ruby and Node, with the same rules and errors.

Issue: tina4-nodejs#230. Decision: ADR-0114 (supersedes ADR-0056's JWKS clause).
Fixture: `plan/v3/fixtures/sso_jwks_contract.json`.

## Scope
- [x] Value check: all four refused `verify: jwks` at configuration; none had a JWKS path
- [x] ADR-0114 + executable fixture (8 invariants, 40 cases)
- [x] Python (master): `cryptography` opt-in (same as Auth RS256), never declared
- [x] Node: `node:crypto` (`createPublicKey({format: 'jwk'})`, `crypto.verify`)
- [x] PHP: ext-openssl (JWK -> SPKI DER, ES256 r||s -> DER)
- [x] Ruby: stdlib OpenSSL (`OpenSSL::ASN1` SPKI, `PKey#verify`)
- [x] `TINA4_SSO_CLOCK_SKEW` implemented (Feature 136 documented it; nothing read it)
- [x] Docs (four SSO chapters, Entra recipe), Feature 136, CONTRACT-MAP, ADR-0056 note
- [x] Developer skill references in the four framework repos
- [x] Maintainer follow-ups: kid-less token only with exactly one fitting key; `TINA4_SSO_JWKS_MAX_AGE` (default 3600); ID token `sub` required; introspection-mode UserInfo `sub` check (login + refresh)

## Parity
| Feature | Python | PHP | Ruby | Node |
|---------|--------|-----|------|------|
| jwks configures without secret / introspection endpoint | ✅ | ✅ | ✅ | ✅ |
| RS256 + ES256, alg/kid/use pinned | ✅ | ✅ | ✅ | ✅ |
| strict iss/aud/azp/exp/nbf/nonce + clock skew | ✅ | ✅ | ✅ | ✅ |
| kid cache, one unknown-kid refetch per 60 s | ✅ | ✅ | ✅ | ✅ |
| refresh ID token verified, same subject | ✅ | ✅ | ✅ | ✅ |
| missing crypto capability fails configuration | ✅ (`-S` test) | ✅ (ext-openssl check; not reachable in CI) | n/a (stdlib) | n/a (builtin) |

## Tests (written first, real — no mocks, positive + negative)
- [x] Fixture runners: `tests/test_sso_jwks_contract.py`, `tests/SsoJwksContractTest.php`,
      `spec/sso_jwks_contract_spec.rb`, `test/ssoJwksContract.test.ts`; real loopback
      provider, real RSA/EC keys, real signatures, real file Sessions
- [x] Red against `origin/v3` in all four (every case fails on the old refusal)
- [x] Mutation-proved: Python 28, PHP 27, Ruby 27, Node 27 mutations, each red (re-run after the module split and the follow-ups)

## Bugs
- [x] tina4-nodejs#230: `verify: jwks` refused, so Entra ID could not be used (all four)
- [x] PHP `tests/TestServer.php` could not start `php -S` on Windows (`/dev/null`, `exec`);
      Windows-only branch added, Linux path unchanged

## Commits
- Python (tina4-python#348): `2a738003` feature + tests, `29cfd1e8` verification moved to `tina4_python/sso_jwks.py` (metrics ratchet)
- PHP (tina4-php#401): `acefce0b` feature + tests, `7374b510` verification moved to `Tina4/JwksVerifier.php`, `32663c74` provider router finds its state by port (no new TINA4_TEST_* name)
- Ruby (tina4-ruby#205): `0f1d098` feature + tests, `e32093c` verification moved to `lib/tina4/sso_jwks.rb`
- Node (tina4-nodejs#242): `701f6f7` feature + tests, `a38de6e` verification moved to `packages/core/src/ssoJwks.ts`, `cb605d14` verifier loaded lazily (keeps the eager core graph at its 92-module ceiling)
- Docs (tina4-documentation#232): `47be566` ADR-0114, fixture, plan, chapters

## Follow-up commits
- Python `2b925447`, PHP `31a65ae6`, Ruby `32d986a`, Node `36fb9f9b`: kid-less single-key tokens, JWKS max age, UserInfo subject check in both modes

## Verification
- CI (Linux, real services) green at the final heads: python 29cfd1e8, php 32663c74, ruby e32093c, node cb605d14 (node grand total 23262 passed, 0 failed; php 7273 tests, 0 failures)
- Local Windows full runs: every failure also fails on a clean `origin/v3` (absent MySQL/MSSQL/Mongo/Redis/Memcached/Kafka/RabbitMQ/S3, Windows-only server-boot and symlink paths); PHP's full run blocks on two Windows-only hangs (connect-timeout probe, legacy-env guard under `php -S`), so PHP rests on CI
- Docs `audit` stays red until the framework PRs merge (`TINA4_SSO_CLOCK_SKEW` is read only on these branches)

## Status: Complete (PRs open, awaiting review and merge)
