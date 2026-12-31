# Network

```
                            Internet (PPPoE, dynamic IPv4)
                                       │
                       ┌───────────────┼────────────────────┐
                       │                                    │
                 TCP 80/443                           UDP 51821
                       │                                    │
                 ┌─────▼────────────────────────────────────▼──┐
                 │  MikroTik RB3011UiAS · RouterOS 7       │
                 │  192.168.1.1/24 · DHCP .100–.200              │
                 │  DNS → 192.168.1.213 (AdGuard)               │
                 │  WireGuard homelab-vpn 10.0.0.0/28            │
                 └─────────────────────┬────────────────────────┘
                                       │ vmbr0
                       ┌───────────────┴────────────────┐
                       │  Proxmox VE host 192.168.1.200  │
                       └─────────────────────────────────┘
```

## LAN

| Item | Value |
|---|---|
| LAN subnet | `192.168.1.0/24` |
| Router | MikroTik RB3011 — `192.168.1.1` |
| DHCP | MikroTik, range `.100–.200` (AdGuard DHCP is disabled) |
| DNS | `192.168.1.213` (AdGuard Home) as primary; router DNS as fallback |
| Bridge | `vmbr0` — all guests |
| Extra bridges | `vmbr99` (old pfSense WAN, USB NIC) · `vmbr10` (old pfSense LAN, down) — kept, unused |

### MikroTik NAT / firewall highlights

- `80/443 → 192.168.1.201` (NPM)
- `25/465/587/993 → 192.168.1.204` (Mailcow) — with hairpin NAT (LAN clients use public domain too)
- `51821/UDP → WireGuard` (server on the router itself, `10.0.0.1/28`, peers .2/.3/.4)
- Surfshark WireGuard tunnel on the router, used **only** by the TV (policy routing rule → vpn-tv table)
- IPv6 disabled; firewall input chain hardened; DHCP static leases for servers

## DNS — AdGuard Home (CT 113, `.213`)

- Upstream **DoH**: Cloudflare + Quad9, load-balanced; bootstrap `1.1.1.1` and `9.9.9.9` (never the router → no loop).
- Filter lists (≈1,400,000 rules): AdGuard DNS filter, OISD Big, HaGeZi NSFW, Phishing Army, HaGeZi Threat Intel.
- Rewrites (exact entries beat wildcards):
  - `*.vantonopoulos.gr → 192.168.1.201` (NPM) — LAN clients go straight to the proxy, even if the WAN is down
  - `mail.vantonopoulos.gr → 192.168.1.204` (mailcow SMTP/IMAP ports)
  - other exact rewrites as needed (hosts, auth, etc.)
- `dns.vantonopoulos.gr` → AdGuard UI via NPM.

> **Note on local names:** because of the `*.vantonopoulos.gr → .201` rewrite, a hostname served
> behind Cloudflare needs an exact rewrite to the Cloudflare anycast IPs, otherwise it lands on NPM and gives 404.

## Domain & DNS records (Cloudflare, DNS-only)

Zone `vantonopoulos.gr` — NS on Cloudflare, records **DNS-only** (grey cloud, so NPM terminates TLS).

| Type | Name | Value |
|---|---|---|
| A | `vantonopoulos.gr` | WAN IP (dynamic — updated every 1 min by DDNS script on CT 100) |
| CNAME | `*`, `www` | `vantonopoulos.gr` |
| MX | `vantonopoulos.gr` | `mail.vantonopoulos.gr` (10) |
| TXT | `vantonopoulos.gr` | `v=spf1 mx include:spf.brevo.com ~all` |
| TXT | `dkim._domainkey` | DKIM public key (`v=DKIM1;k=rsa;…`) |
| TXT | `_dmarc` | `v=DMARC1; p=quarantine; rua=…` |
| TXT | `_smtp._tls` | `v=TLSRPTv1; rua=…` |

DDNS: Cloudflare + DuckDNS updater scripts run **every minute** from CT 100 (`cron` + `@reboot`, retry ×5).
The WAN IP is dynamic and changes on reboots of the PPPoE session — the 1-minute loop keeps the names close to reality.

## Reverse proxy — Nginx Proxy Manager (CT 100)

- NPM (native install, not docker) + OpenResty; admin on `:81`, 29 active proxy hosts.
- Wildcard cert `*.vantonopoulos.gr` from Let's Encrypt (DNS-01), auto-renew.
- Hosts include: apex + `cv.` + `cv2.` (static sites), `cloud.` (Nextcloud), `homeassistant.`, `vault.`,
  `vat.` (invoice-tracker), `omv.`, `uptime.`, `dns.`, `mail.` (SOGo/web), `proxy.` (NPM admin),
  `proxmox.` (PVE UI), `auth.` (Authentik), `warpg.` (Warpgate UI), `papapan.` (Nametag, host currently disabled).
- HTTP/2, HSTS, forced HTTPS, websocket support.

## Remote access

### WireGuard (`homelab-vpn` on MikroTik)

- Listen UDP 51821, subnet `10.0.0.0/28` (host `.1`), peers `.2`, `.3`, `.4` (owner devices).
- Split tunnel — only `192.168.1.0/24` routed through the tunnel.
- NAT: masquerade `src 10.0.0.0/28 dst 192.168.1.0/24`.

### Warpgate bastion (CT 108, `192.168.1.117`)

- Warpgate — SSH proxy on `:2222`, web UI/admin `:8888`.
- Targets: **15 LXC + PVE host** (`proxmox`), each an SSH target with username `root` and
  auth `PublicKey` using Warpgate's own 3 client keys.
- Users: `admin` (admin + homelab-admin roles), `hermes` (public-key auth from CT 104, role `homelab-admin`),
  `nikolina` (limited role).
- SSH syntax: `ssh "hermes#ct113-dns"@192.168.1.117 -p 2222` (alias on CT 104: `ssh ct113`).
- Host keys registered in `known_hosts`; when a CT is rebuilt its host key must be refreshed from `ssh-keyscan`.
- **Session audit** in the journal + UI; recordings are disabled globally.
- Web UI `warpg.vantonopoulos.gr` is published through NPM; login protection blocks an IP after
  repeated failures (behind NPM every login appears as `192.168.1.201`).

## Nice-to-know details

- Hairpin NAT works: public hostnames resolve and answer **from inside the LAN** too.
- Default site in NPM redirects unknown Host headers to the apex.
- `vmbr99` / `vmbr10` and VM 200 (pfSense) are intentionally left alone.
- The 4 TB USB disk belongs to CT 112 (OMV). Do **not** `wipefs`/`parted` `/dev/sdb`.
  It is mounted inside OMV and shared as `backup-4tb` NFS + SMB `[Data]`.
