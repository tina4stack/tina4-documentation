# Task: SSO JWKS verification (`TINA4_SSO_VERIFY=jwks`) in all four frameworks

**Outcome:** an OpenID Connect provider without an introspection endpoint (Microsoft
Entra ID) works with Tina4 SSO: `TINA4_SSO_VERIFY=jwks` verifies the ID token against
the provider's JWKS in Python, PHP, Ruby and Node, with the same rules and errors.

Issue: tina4-nodejs#230. Decision: ADR-0114 (supersedes ADR-0056's JWKS clause).
Fixture: `plan/v3/fixtures/sso_jwks_contract.json`.

## Scope
- [x] Value check: all four refused `verify: jwks` at configuration; none had a JWKS path
- [x] ADR-0114 + executable fixture (7 invariants, 31 cases)
- [x] Python (master): `cryptography` opt-in (same as Auth RS256), never declared
- [x] Node: `node:crypto` (`createPublicKey({format: 'jwk'})`, `crypto.verify`)
- [x] PHP: ext-openssl (JWK -> SPKI DER, ES256 r||s -> DER)
- [x] Ruby: stdlib OpenSSL (`OpenSSL::ASN1` SPKI, `PKey#verify`)
- [x] `TINA4_SSO_CLOCK_SKEW` implemented (Feature 136 documented it; nothing read it)
- [x] Docs (four SSO chapters, Entra recipe), Feature 136, CONTRACT-MAP, ADR-0056 note
- [x] Developer skill references in the four framework repos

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
- [x] Mutation-proved: Python 22, PHP 21, Ruby 21, Node 21 mutations, each red

## Bugs
- [x] tina4-nodejs#230: `verify: jwks` refused, so Entra ID could not be used (all four)
- [x] PHP `tests/TestServer.php` could not start `php -S` on Windows (`/dev/null`, `exec`);
      Windows-only branch added, Linux path unchanged

## Commits
- (filled in as the PRs land)

## Status: In Progress
