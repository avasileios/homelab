# Authentik — OIDC wiring (CT 114, `auth.vantonopoulos.gr`)

Authentik, base_url `https://auth.vantonopoulos.gr`, admin `vasilis`.
Applications ↔ providers (OIDC, confidential clients):

| Application | Provider | Notes |
|---|---|---|
| Nextcloud (`cloud.`) | OIDC — provider identifier **`SSO`** | the Nextcloud `user_oidc` login button says «Login with SSO» = the provider **identifier**; mapping uid = `nc_uid` |
| Proxmox VE (`proxmox.`) | OIDC realm `authentik` in PVE | verified browser login as `vasilis@authentik` |
| invoice-tracker (`vat.`) | OIDC | `/api/me` returns 200 after login |

## Setup checklist (what was done)

1. Create provider (OIDC, confidential) → client id/secret saved, redirect URI = 
   `https://<app>/...callback`.
2. Create application pointing at the provider; choose a **short identifier** for the login button
   (Nextcloud shows «Login with <identifier>»).
3. In the target app:
   - **Nextcloud:** `occ user_oidc:provider SSO --clientid=… --clientsecret-env=OIDC_SECRET \
     --discoveryuri='https://auth.vantonopoulos.gr/application/o/nextcloud/.well-known/openid-configuration' \
     --mapping-display-name=name --mapping-email=email --mapping-uid=nc_uid`
   - **Proxmox:** Datacenter → Permissions → Realms → Add OIDC (issuer, client id, secret), then
     add the user/group mapping.
   - **Custom app:** `openid-client` discovery + `client_credentials` exchange.
4. SMTP for Authentik emails (recovery flows): `mail.vantonopoulos.gr:587` STARTTLS,
   user `no-reply@vantonopoulos.gr` (send-only mailbox with a sieve reject on incoming).
5. Enrol TOTP for the admin; recovery via e-mail flow.

## Gotchas

- `setup` flag: if the instance redirects to `/setup`, the `SystemSettings` setup flag is still on in the
  DB — finish OOBE or flip it via Django shell (see the deploy notes).
- Branding: wallpaper is `branding_default_flow_background` in the default brand (file under
  `/static/dist/assets/images/flow_background.jpg` or an uploaded file).
- In the login page, if no IdP is allowed for the app the error is
  «There are no login methods available for this account» — ensure at least the One-time PIN or an SSO
  source is enabled in the flow.
- Cloudflare: the NPM host `auth.vantonopoulos.gr` → `192.168.1.218:9443`, wildcard cert.

## Not integrated (no OIDC/SAML)

Vaultwarden, Home Assistant, Warpgate (has its own users), AdGuard, Uptime Kuma, Mailcow/SOGo,
OpenMediaVault — each keeps its own auth (some have 2FA).
