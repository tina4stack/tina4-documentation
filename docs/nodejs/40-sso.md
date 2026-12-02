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

## Use the identity

Secured routes use the same gate as local Tina4 authentication. The normalized
identity is available as `request.user`. Provider tokens never enter it, logs,
error pages, Swagger, or `session.all()`.

```typescript
import { Sso } from "tina4-nodejs";

if (Sso.configured()) {
  const sso = await Sso.fromIssuer();
  const metadata = await sso.discover();
  const identity = sso.identity(request);
}
```

| Method | Result |
| --- | --- |
| `Sso.configured()` | Reports whether required environment values exist. |
| `Sso.fromIssuer()` | Creates the client and discovers the issuer. |
| `discover(force = false)` | Returns validated metadata. Force refreshes it. |
| `login(request, returnTo = "/")` | Stores one-use state and returns the authorization URL. |
| `callback(request, query)` | Validates the callback and regenerates Session. |
| `identity(request)` | Returns the normalized identity or `null`. |
| `refresh(request)` | Replaces credentials and identity atomically. |
| `logout(request, returnTo = "/")` | Destroys Session and returns the safe logout target. |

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
  introspection, such as Microsoft Entra ID. It uses Node's built-in `crypto` module; nothing to install.

In `jwks` mode Tina4 accepts only RS256 and ES256 signatures. It requires a
`sub` and checks the issuer, the audience (and `azp` when present), `exp` and
`nbf` with a leeway of `TINA4_SSO_CLOCK_SKEW` seconds (default 60), and
the login nonce. A token without a `kid` is accepted only when exactly one
published key fits its algorithm. Keys are cached for `TINA4_SSO_JWKS_MAX_AGE`
seconds (default 3600), so a key the provider removes stops working within that
time; a token signed with a new key makes Tina4 fetch the key set again, at most
once a minute. In both modes, UserInfo claims are merged only when their `sub`
matches the verified token.

State, nonce, code, and verifier are one-use. Logout always destroys the local Session first.

When configured, Swagger publishes the issuer discovery URL as an
`openIdConnect` scheme.
