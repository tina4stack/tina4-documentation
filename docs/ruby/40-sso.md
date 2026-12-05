# OpenID Connect SSO

Tina4 completes one provider-neutral OpenID Connect flow. Configure an issuer
and Tina4 discovers the provider, runs Authorization Code with PKCE, regenerates
the Session, and sends the normalized identity through the existing secured
route gate. The browser keeps the normal Tina4 Session cookie.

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

SSO stays off until the issuer, client id, and redirect URI exist. Production
issuer and callback URLs require HTTPS; loopback HTTP remains available for development.
When configured, Tina4 mounts `GET /auth/login`, `GET /auth/callback`, and
`POST /auth/logout`. A route collision stops startup with an error.

### When the provider is down

Startup fails only when the configuration itself is wrong: a missing setting, a
value over its ceiling, or a discovery document that doesn't match the issuer.
A provider that can't be reached is not a configuration error. Tina4 logs one
warning and the app serves. Ordinary routes never contact the provider, and
`/health` stays green. The SSO routes fetch the discovery document when they are
first used; until that works they answer `503` with the error code
`SSO_PROVIDER_UNAVAILABLE`, and the fetch is retried at most once every 60
seconds. Sign-out still ends the local session while the provider is down.

## Use the identity

Secured routes use the same gate as local Tina4 authentication. The normalized
identity is available as `request.user`. Provider tokens never enter it, logs,
error pages, Swagger, or `session.all`.

```ruby
if Tina4::Sso.configured?
  sso = Tina4::Sso.from_issuer
  metadata = sso.discover
  identity = sso.identity(request)
end
```

| Method | Result |
| --- | --- |
| `Tina4::Sso.configured?` | Reports whether required environment values exist. |
| `Tina4::Sso.from_issuer` | Creates the client and discovers the issuer. |
| `discover(force = false)` | Returns validated metadata. Force refreshes it. |
| `login(request, return_to = "/")` | Stores one-use state and returns the authorization URL. |
| `callback(request, query = nil)` | Validates the callback and regenerates Session. |
| `identity(request)` | Returns the normalized identity or `nil`. |
| `refresh(request)` | Replaces credentials and identity atomically. |
| `logout(request, return_to = "/")` | Destroys Session and returns the safe logout target. |

The return path must be local and absolute. Tina4 rejects schemes, hosts,
protocol-relative URLs, backslashes, and control characters.

## Claims and provider recipes

```ini
TINA4_SSO_CLAIM_MAP={"username":"preferred_username","roles":"realm_access.roles","groups":"groups"}
```

The runtime does not name providers. Keycloak uses a realm issuer such as
`https://sso.example.com/realms/my-realm`. Microsoft Entra ID uses its
tenant-specific v2 issuer and has no introspection endpoint, so it needs `jwks`:

```ini
TINA4_SSO_ISSUER=https://login.microsoftonline.com/your-tenant-id/v2.0
TINA4_SSO_CLIENT_ID=your-application-id
TINA4_SSO_REDIRECT_URI=https://app.example.com/auth/callback
TINA4_SSO_VERIFY=jwks
TINA4_SSO_CLAIM_MAP={"roles":"roles"}
```

Register the exact callback URI and map claims only when roles or groups use
different names.

`TINA4_SSO_VERIFY` picks how Tina4 checks the provider's answer:

- `introspection` (the default) asks the provider's introspection endpoint about
  the access token. It needs a confidential client secret.
- `jwks` verifies the ID token's signature against the keys the provider
  publishes at the discovery document's `jwks_uri`. It needs no client secret and
  no introspection endpoint, so it works with providers that do not offer
  introspection, such as Microsoft Entra ID. It uses Ruby's standard `openssl` library; nothing to install.

In `jwks` mode Tina4 accepts only RS256 and ES256 signatures. It requires a
`sub` and checks the issuer, the audience (and `azp` when present), `exp` and
`nbf` with a leeway of `TINA4_SSO_CLOCK_SKEW` seconds (default 60), and
the login nonce. A token without a `kid` is accepted only when exactly one
published key fits its algorithm. Keys are cached for `TINA4_SSO_JWKS_MAX_AGE`
seconds (default 3600), so a key the provider removes stops working within that
time; a token signed with a new key makes Tina4 fetch the key set again, at most
once a minute. In both modes, UserInfo claims are merged only when their `sub`
matches the verified token.

`introspection` mode checks the ID token's claims too, the same way `jwks` mode
does: `iss`, `aud` (and `azp`), `exp`, `iat`, `sub` and the nonce. The token's
`sub` must match the subject the introspection endpoint returned, and an ID token
that comes back from a refresh is checked the same way. In both modes `iat` is
required: a token without a numeric `iat`, or one issued further in the future
than the clock skew allows, is refused.

The two timing settings have ceilings. `TINA4_SSO_CLOCK_SKEW` is at most 300
seconds and `TINA4_SSO_JWKS_MAX_AGE` at most 86400. Both take plain ASCII digits
only, so `+60`, `6e1` or `60.0` is refused. A value outside these rules, from the
environment or the matching option, fails configuration with an error naming the
setting.

State, nonce, code, and verifier are one-use. A callback with the wrong `state`
gets a 400 and leaves the sign-in in progress alone, so the real callback can
still finish it.

Sign-out always works. `POST /auth/logout` is public: it ends the local Session
first, even when the provider's token has expired or there is no session at all,
and then sends the browser to the provider's end-session endpoint, or straight
back to the app when the provider has none or can't be reached. The provider is
told to return to `TINA4_SSO_POST_LOGOUT_REDIRECT_URI`, which defaults to the
local return path on the origin of `TINA4_SSO_REDIRECT_URI`.

When configured, Swagger publishes the issuer discovery URL as an
`openIdConnect` scheme.
