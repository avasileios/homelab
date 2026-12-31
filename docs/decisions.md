# Design decisions (lightweight ADRs)

Each entry: the decision, the context, alternatives considered, and the consequences.

## ADR-01 — Proxmox VE on one host, services as LXC containers
- **Context:** one spare workstation (6-core, 16 GB RAM), zero budget, want isolation between ~15 services.
- **Decision:** Proxmox VE as the hypervisor; each service in its own unprivileged LXC container; a VM only where the OS kernel matters (Windows 11, retired pfSense).
- **Alternatives:** Docker on the host (weaker isolation, one big compose), many small VMs (RAM overhead), Kubernetes (overkill for one node).
- **Consequences:** per-guest snapshots & backups for free; simple networking (`vmbr0`); no live migration/HA (single node).

## ADR-02 — Identity: Authentik as the OIDC provider
- **Context:** several web apps with their own logins; wanted central SSO with MFA, on the same homelab.
- **Decision:** Authentik (native install in a dedicated container), OIDC apps for Nextcloud, Proxmox VE and a custom invoice tracker.
- **Alternatives:** Keycloak (heavier), Authelia (no full IdP), per-app auth (status quo).
- **Consequences:** one place to manage users/flows; apps without OIDC/SAML keep their own auth (Vaultwarden, HA, Warpgate, AdGuard, SOGo, OMV).

## ADR-03 — Reverse proxy: Nginx Proxy Manager + wildcard TLS
- **Context:** ~29 hostnames, many internal ports; want one TLS termination point.
- **Decision:** NPM behind NAT 80/443, single Let's Encrypt **wildcard** cert via DNS-01, hosts → LAN `ip:port`.
- **Alternatives:** Caddy (nice but different config style), Traefik (heavy for this), per-app certs.
- **Consequences:** one cert to renew, simple UI; NPM is a single point of failure for web traffic (acceptable at home).

## ADR-04 — Mail: Mailcow + Brevo relay
- **Context:** own domain; WAN IP is dynamic and residential → no outbound reputation.
- **Decision:** Mailcow (full stack, 18 containers) in one CT; outbound via Brevo SMTP relay; SPF/DKIM/DMARC/TLS-RPT on Cloudflare; same wildcard cert.
- **Alternatives:** Zoho free (limited), Postfix-only (no web client/antispam/UI), paid relays.
- **Consequences:** works with dynamic IP & Brevo free tier (300 mails/day); mail server needs RAM and care (updates, 2FA app passwords, backups).

## ADR-05 — DNS: AdGuard Home as LAN resolver + ad-block
- **Context:** ISP/router DNS has no filtering; wanted per-name rewrites for internal hostnames and DoH upstreams.
- **Decision:** AdGuard Home in a container: DoH upstream (Cloudflare+Quad9), ~1.4 M filter rules, exact rewrites (`*.vantonopoulos.gr → NPM`, `mail. → mailcow`).
- **Alternatives:** Pi-hole (no DoH built-in), router DNS only, NextDNS (cloud).
- **Consequences:** LAN DNS is a single point of failure → router DHCP advertises only it; memory must fit the lists (lesson learned).

## ADR-06 — Remote access: WireGuard on the router + Warpgate bastion
- **Context:** admin access from outside without publishing SSH/UI ports; want audit.
- **Decision:** MikroTik WireGuard (`homelab-vpn`, 10.0.0.0/28) for the owner's devices; Warpgate bastion for SSH/RDP session routing, keys and audit. Web UI exposed only through NPM.
- **Alternatives:** OpenVPN (heavier), Cloudflare Tunnel/Access (tested — worked, reverted), direct SSH port forwards (rejected).
- **Consequences:** one more credential (Warpgate) to manage; every CT needs Warpgate's own public keys in `authorized_keys` (a rebuild needs them re-added).

## ADR-07 — Backups: vzdump + restic + PVE-config; not PBS
- **Context:** one backup disk (4 TB USB, owned by OMV) and no budget.
- **Decision:** weekly `vzdump` (snapshot, zstd) for the whole guests; daily `restic` for the Nextcloud data/config/DB dump to the *same* disk (different physical disk than live data); daily tar of `/etc/pve`; tested restores.
- **Alternatives:** Proxmox Backup Server (needs a VM/space), RAID, cloud backup (cost).
- **Consequences:** simple and free; **no off-site copy** — the biggest open risk (see `threat-model.md`).

## ADR-08 — Monitoring: Uptime Kuma + weekly Telegram report
- **Context:** need to know about outages/expiring certs/full pools without a monitoring stack.
- **Decision:** Uptime Kuma monitors for up/down (→ Telegram), a weekly script on the PVE host (updates, certificates, thin pool usage, backup age), SMART guard cron.
- **Alternatives:** Prometheus + Grafana + Alertmanager (RAM/time), paid uptime.
- **Consequences:** light and useful; metric history is limited (only up/down + brief Kuma history).

## ADR-09 — Cloudflare for the zone, records DNS-only
- **Context:** free DNS hosting, DNS-01 for the wildcard cert (needs API), but TLS must terminate on NPM.
- **Decision:** Cloudflare hosts the zone; records are **DNS-only** (not proxied); DDNS script updates the apex every minute (WAN IP is dynamic).
- **Alternatives:** registrar DNS, DuckDNS only (tested; kept as secondary).
- **Consequences:** CT logs and DNS reveal hostnames (accepted); no Cloudflare WAF/CDN in front (not needed).

## ADR-10 — No VLAN segmentation, IPv6 off
- **Context:** home network with many IoT devices; simplicity beats theory.
- **Decision:** one flat LAN 192.168.1.0/24; IPv6 disabled on the router.
- **Alternatives:** VLANs for IoT/servers, dual-stack.
- **Consequences:** simple routing & discovery; a compromised IoT device is on the same L2 segment (mitigated by LAN-only management ports + MFA).

## ADR-11 — Log everything in the repo, sanitized
- **Context:** documentation rots or leaks.
- **Decision:** public repo with architecture docs/diagrams and sanitized configs; secrets never committed; only RFC1918 addresses and paths.
- **Alternatives:** private wiki (no portfolio value), no docs.
- **Consequences:** publication discipline (scrub hardware/port details); docs become part of the project's value.
