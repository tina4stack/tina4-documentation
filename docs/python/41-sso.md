# OpenID Connect SSO

Tina4 completes one provider-neutral OpenID Connect flow. You configure an
issuer. Tina4 discovers the provider, runs Authorization Code with PKCE,
verifies the result, regenerates the Session, and hands the normalized identity
to the existing secured-route gate.

No provider SDK. No second authentication system. The browser keeps the normal
Tina4 Session cookie.

## Configure SSO

```ini
TINA4_SSO_ISSUER=https://identity.example.com/realms/my-app
TINA4_SSO_CLIENT_ID=my-app
TINA4_SSO_CLIENT_SECRET=replace-me
TINA4_SSO_REDIRECT_URI=https://app.example.com/auth/callback
TINA4_SSO_SCOPES=["openid", "profile", "email"]
TINA4_SSO_VERIFY=introspection
TINA4_SSO_POST_LOGOUT_REDIRECT_URI=https://app.example.com/
```

SSO stays off until the issuer, client id, and redirect URI exist. A
confidential client also needs its secret. Production issuer and callback URLs
require HTTPS. Loopback HTTP remains available for local development.

When configured, Tina4 mounts these routes:

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/auth/login` | Start login and create one-use state, nonce, and PKCE values. |
| `GET` | `/auth/callback` | Validate state, exchange the code, and create the Session identity. |
| `POST` | `/auth/logout` | Destroy the local Session, then request provider logout when supported. |

An application route that collides with one of these paths stops startup with
an error. Tina4 never replaces part of the login flow in silence.

`POST /auth/logout` is public. Sign-out always works: it ends the local Session
even after the provider's token lifetime has passed, and it answers normally with
no Session at all. When `TINA4_SSO_POST_LOGOUT_REDIRECT_URI` is unset, the
provider is sent back to the local return path on the origin of
`TINA4_SSO_REDIRECT_URI`.

## When the provider is down

Startup stops only for a problem in your own configuration: a missing client id,
a setting out of range, or a discovery document that's wrong (an issuer that
doesn't match, or a missing required endpoint). A provider that can't be reached
at start-up doesn't stop the app. Tina4 logs one warning and serves:

- Ordinary routes and `/health` never contact the provider.
- The SSO routes fetch the discovery document when they're first used. While the
  provider stays unreachable they answer `503` with the error code
  `SSO_PROVIDER_UNAVAILABLE`, and Tina4 tries the provider again at most once
  every 60 seconds.
- Once the provider answers, sign-in works with no restart.

## Protect a route

SSO uses the same `@secured()` gate as local Tina4 authentication.

```python
from tina4_python import get, secured

@get("/account")
@secured()
async def account(request, response):
    return response.json(request.user)
```

`request.user` contains:

```json
{
  "issuer": "https://identity.example.com/realms/my-app",
  "subject": "provider-stable-subject",
  "username": "andre",
  "email": "andre@example.com",
  "name": "Andre",
  "roles": ["admin", "developer"],
  "groups": ["/engineering"]
}
```

Issuer and subject are required. Roles and groups are sorted, de-duplicated
lists. Provider tokens never enter `request.user`, logs, error pages, Swagger,
or `session.all()`.

## Use the SSO client

Automatic routes cover the normal browser flow. The public client remains
available when an application needs to start or inspect the flow itself.

```python
from tina4_python import Sso

if Sso.configured():
    sso = Sso.from_issuer()
    metadata = sso.discover()
    identity = sso.identity(request)
```

| Method | Result |
| --- | --- |
| `Sso.configured()` | Reports whether the required environment values exist. |
| `Sso.from_issuer()` | Creates the client and discovers the configured issuer. |
| `discover(force=False)` | Returns validated provider metadata. `force=True` refreshes it. |
| `login(request, return_to="/")` | Stores one-use login state and returns the authorization URL. |
| `callback(request, query=None)` | Validates the callback, regenerates Session, and returns identity plus the local return path. |
| `identity(request)` | Returns the normalized identity or `None`. |
| `refresh(request)` | Replaces provider credentials and identity atomically. |
| `logout(request, return_to="/")` | Destroys local Session first and returns the safe logout target. |

`return_to` accepts a local absolute path. Tina4 rejects schemes, hosts,
protocol-relative URLs, backslashes, and control characters.

## Map provider claims

Use `TINA4_SSO_CLAIM_MAP` when a provider stores a normalized field under
another claim path:

```ini
TINA4_SSO_CLAIM_MAP={"username":"preferred_username","roles":"realm_access.roles","groups":"groups"}
```

The value is a native `.env` object, not a comma-separated string.

## Provider recipes

The runtime does not name providers. Recipes only supply standard OIDC values.

### Keycloak

```ini
TINA4_SSO_ISSUER=https://sso.example.com/realms/my-realm
TINA4_SSO_REDIRECT_URI=https://app.example.com/auth/callback
```

Enable Authorization Code flow, register the exact callback URI, and map realm
roles, client roles, or groups into claims when the application needs them.

### Microsoft Entra ID

```ini
TINA4_SSO_ISSUER=https://login.microsoftonline.com/your-tenant-id/v2.0
TINA4_SSO_CLIENT_ID=your-application-id
TINA4_SSO_REDIRECT_URI=https://app.example.com/auth/callback
TINA4_SSO_VERIFY=jwks
TINA4_SSO_CLAIM_MAP={"roles":"roles"}
```

Use the tenant-specific v2 issuer. Entra ID has no introspection endpoint, so set
`TINA4_SSO_VERIFY=jwks`. App roles arrive in the `roles` claim.

## Verification and failure rules

`TINA4_SSO_VERIFY` picks how Tina4 checks the provider's answer:

- `introspection` (the default) asks the provider's introspection endpoint about
  the access token. It needs a confidential client secret.
- `jwks` verifies the ID token's signature against the keys the provider
  publishes at the discovery document's `jwks_uri`. It needs no client secret and
  no introspection endpoint, so it works with providers that do not offer
  introspection, such as Microsoft Entra ID. Python's standard library has no RSA or ECDSA, so install the `cryptography` package (`uv add cryptography`); Tina4 does not add it for you, and `jwks` fails at configuration without it.

In `jwks` mode Tina4 accepts only RS256 and ES256 signatures. It requires a
`sub` and checks the issuer, the audience (and `azp` when present), `exp` and
`nbf` with a leeway of `TINA4_SSO_CLOCK_SKEW` seconds (default 60), and
the login nonce. A token without a `kid` is accepted only when exactly one
published key fits its algorithm. Keys are cached for `TINA4_SSO_JWKS_MAX_AGE`
seconds (default 3600), so a key the provider removes stops working within that
time; a token signed with a new key makes Tina4 fetch the key set again, at most
once a minute.

`introspection` mode checks the ID token's claims the same way: `iss`, `aud`
and `azp`, `exp`, `iat`, `sub` and the nonce. The signature is left to the TLS
connection to the provider in this mode, so no keys are fetched. The ID token's
`sub` must match the subject the introspection endpoint reports, and a refresh
that returns a new ID token is checked by the same rules.

In both modes `iat` is required. A token with no `iat`, an `iat` that isn't a
number, or one issued further in the future than the clock skew allows is
refused. In both modes, UserInfo claims are merged only when their `sub`
matches the verified token.

Both settings have a ceiling: `TINA4_SSO_CLOCK_SKEW` at most 300 and
`TINA4_SSO_JWKS_MAX_AGE` at most 86400. Each takes plain ASCII digits only. A
larger value, or one written any other way (`+60`, `6e1`, `60.0`), fails
configuration with an error that names the setting. The same limits apply to
the `clock_skew` and `jwks_max_age` options when you build the client yourself.

State, nonce, authorization code, and PKCE verifier are one-use. A mismatch or
replay creates no identity. A callback with the wrong `state` gets a 400 and
leaves the sign-in in progress alone, so the real callback can still finish it.
A failed refresh removes SSO identity rather than continuing with expired
credentials. Logout always destroys the local Session
before it contacts the provider.

## Swagger

When SSO is configured, Swagger publishes the issuer discovery URL as an
`openIdConnect` scheme. Secured routes accept the normal Tina4 Session cookie or
the configured bearer scheme. Swagger never presents a provider access token as
a Tina4 Session.
