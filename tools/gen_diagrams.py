#!/usr/bin/env python3
"""Generate the dark-themed SVG architecture diagrams for the homelab repo.

Pure standard library. Output goes to ../docs/diagrams/*.svg
"""
import os
from html import escape

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "diagrams")
os.makedirs(OUT, exist_ok=True)

BG = "#070b14"
GRID = "#131c2e"
PANEL = "#0d1523"
TXT = "#e2e8f0"
MUTED = "#94a3b8"
DIM = "#64748b"

COLORS = {
    "cyan":   ("#0b2531", "#22d3ee", "#67e8f9"),
    "emerald":("#0a2419", "#34d399", "#6ee7b7"),
    "violet": ("#1c1238", "#a78bfa", "#c4b5fd"),
    "amber":  ("#2a1e06", "#fbbf24", "#fde68a"),
    "rose":   ("#2a0d18", "#fb7185", "#fda4af"),
    "orange": ("#2a1707", "#fb923c", "#fdba74"),
    "slate":  ("#111827", "#64748b", "#cbd5e1"),
}

FONT = "JetBrains Mono, ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"


def svg_start(w, h, title):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family='{FONT}'>
<defs>
  <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
    <path d="M 40 0 L 0 0 0 40" fill="none" stroke="{GRID}" stroke-width="0.6"/>
  </pattern>
  <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">
    <feGaussianBlur stdDeviation="6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  {"".join(f'<marker id="ar-{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="{v[1]}"/></marker>' for k, v in COLORS.items())}
  <marker id="ar-gray" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#64748b"/></marker>
</defs>
<rect width="{w}" height="{h}" fill="{BG}"/>
<rect width="{w}" height="{h}" fill="url(#grid)"/>
{f'<text x="30" y="46" fill="{TXT}" font-size="22" font-weight="700">{escape(title)}</text>'}
'''


def header(sub):
    return f'<text x="30" y="70" fill="{MUTED}" font-size="12">{escape(sub)}</text>\n'


def box(x, y, w, h, title, lines=(), color="cyan", tsize=13, lsize=10, title_color=None, dash=None, fill_op=1.0, rx=8, sw=1.6):
    fill, stroke, tcol = COLORS[color]
    tcol = title_color or tcol
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{PANEL}" opacity="0.95"/>',
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" fill-opacity="{fill_op}" stroke="{stroke}" stroke-width="{sw}"{d}/>',
           f'<text x="{x + w / 2}" y="{y + 22}" fill="{tcol}" font-size="{tsize}" font-weight="700" text-anchor="middle">{escape(title)}</text>']
    yy = y + 40
    for ln in lines:
        out.append(f'<text x="{x + w / 2}" y="{yy}" fill="{MUTED}" font-size="{lsize}" text-anchor="middle">{escape(ln)}</text>')
        yy += lsize + 5
    return "".join(out) + "\n"


def label(x, y, s, size=10, fill=MUTED, anchor="start", weight="normal"):
    return f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}">{escape(s)}</text>\n'


def arrow(x1, y1, x2, y2, color="slate", dash=None, width=1.6, both=False):
    stroke = COLORS[color][1] if color in COLORS else color
    d = f' stroke-dasharray="{dash}"' if dash else ""
    m = f' marker-end="url(#ar-{color})"' if color in COLORS else ' marker-end="url(#ar-gray)"'
    m2 = f' marker-start="url(#ar-{color})"' if both and color in COLORS else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{width}"{d}{m}{m2}/>\n'


def path(d, color="slate", dash=None, width=1.6, both=False):
    stroke = COLORS[color][1] if color in COLORS else color
    dd = f' stroke-dasharray="{dash}"' if dash else ""
    m = f' marker-end="url(#ar-{color})"' if color in COLORS else ' marker-end="url(#ar-gray)"'
    m2 = f' marker-start="url(#ar-{color})"' if both and color in COLORS else ""
    return f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{width}"{dd}{m}{m2}/>\n'


def svg_end(footer=""):
    f = f'<text x="30" y="{{H}}" fill="{DIM}" font-size="10">{escape(footer)}</text>\n' if footer else ""
    return f + "</svg>\n"


# ------------------------------------------------------------------ 1. OVERVIEW
def overview():
    W, H = 1480, 1180
    s = [svg_start(W, H, "Homelab — Architecture Overview"),
         header("Proxmox VE 9 · single node · 15 LXC + 2 VMs · self-hosted domain vantonopoulos.gr · 29 reverse-proxied hosts")]

    # external row
    s.append(box(30, 92, 300, 78, "Internet / WAN", ["PPPoE · dynamic IPv4", "NAT 80/443 → .201"], "amber"))
    s.append(box(360, 92, 300, 78, "Cloudflare DNS", ["zone vantonopoulos.gr", "A/CNAME · SPF · DKIM · DMARC"], "amber"))
    s.append(box(690, 92, 270, 78, "Brevo SMTP relay", ["outbound SMTP :587", "IP-authorised"], "amber"))
    s.append(box(990, 92, 460, 78, "Let's Encrypt wildcard", ["*.vantonopoulos.gr · DNS-01 via NPM · auto-renew"], "amber"))

    # edge row
    s.append(box(30, 220, 340, 120, "MikroTik router · RouterOS 7",
                 ["LAN 192.168.1.1/24 · DHCP · DNS → .213",
                  "NAT 80/443 → NPM · 25/465/587/993 → .204",
                  "WireGuard homelab-vpn :51821 · 10.0.0.0/28"], "orange", 13, 10))
    s.append(box(410, 220, 360, 120, "Nginx Proxy Manager · CT 100 (.201)",
                 ["29 proxy hosts · wildcard TLS · HTTP/2 · HSTS",
                  "Let's Encrypt cert renewal (CT104 sync)",
                  "fail2ban: sshd + npm-scanner"], "cyan"))
    s.append(box(810, 220, 310, 120, "Authentik SSO · CT 114 (.218)",
                 ["OIDC provider · TOTP MFA · flows",
                  "OIDC: Nextcloud · Proxmox · invoice-tracker",
                  "recovery flow · SMTP no-reply"], "rose"))
    s.append(box(1160, 220, 290, 120, "Warpgate · CT 108 (.117)",
                 ["SSH proxy :2222 · UI :8888",
                  "16 targets: 15 CTs + PVE (via DB)",
                  "user#target · session audit"], "rose"))

    # arrows
    s.append(arrow(180, 170, 180, 218, "amber", both=False))
    s.append(arrow(510, 170, 300, 218, "amber", dash="4,3"))
    s.append(path("M 800 470 L 800 345 L 825 345 L 825 172", "amber", dash="4,3"))  # brevo ← mailcow (drawn symbolic)
    s.append(arrow(700, 170, 700, 218, "amber", dash="4,3"))
    s.append(arrow(230, 340, 500, 470, "orange", dash="4,3"))
    s.append(arrow(580, 340, 580, 470, "cyan"))
    s.append(path("M 965 400 L 965 430", "rose"))
    s.append(path("M 1300 340 L 1300 470", "rose"))

    # host container
    hx, hy, hw, hh = 30, 400, 1420, 640
    s.append(f'<rect x="{hx}" y="{hy}" width="{hw}" height="{hh}" rx="14" fill="#050a12" stroke="#334155" stroke-width="2" stroke-dasharray="8,4"/>')
    s.append(label(hx + 20, hy + 28, "PROXMOX VE 9  —  node pve  —  6-core CPU  —  16 GB RAM  —  kernel 7.0", 14, TXT, weight="700"))

    guests = [
        ("CT 100 · Nginx Proxy Manager", ".201", "29 hosts · wildcard TLS", "cyan"),
        ("CT 101 · Home Assistant", ".202", "Home Assistant · Mosquitto · govee2mqtt", "emerald"),
        ("CT 102 · Vaultwarden", ".203", "Vaultwarden · SMTP · invitations", "emerald"),
        ("CT 103 · debianmail", ".204", "Mailcow 18 containers · Brevo relay", "emerald"),
        ("CT 104 · hermes", ".207", "Hermes agent · fail2ban · ufw", "violet"),
        ("CT 105 · nextcloud", ".206", "Nextcloud 35 · MariaDB · Redis · restic", "emerald"),
        ("CT 106 · invoice-tracker", ".209", "Express + SQLite · OIDC SSO", "emerald"),
        ("CT 107 · uptimekuma", ".208", "Uptime Kuma · Telegram alerts", "violet"),
        ("CT 108 · warpgate", ".117", "Warpgate bastion", "rose"),
        ("CT 109 · nametag", ".215", "Nametag CRM (personal CRM) · stopped", "emerald"),
        ("CT 111 · watchyourlan", ".116", "WatchYourLAN · stopped", "emerald"),
        ("CT 112 · omv", ".205", "OpenMediaVault 7 · 4 TB USB · NFS/SMB", "violet"),
        ("CT 113 · dns", ".213", "AdGuard Home · ≈1.4 M filter rules", "violet"),
        ("CT 114 · authentik", ".218", "Authentik · OIDC SSO", "rose"),
        ("CT 201 · debiantest", ".199", "Debian idle test container", "slate"),
        ("VM 300 · win11", ".210", "Windows 11 · noVNC", "amber"),
        ("VM 200 · pfsense", "stopped", "old lab firewall (vmbr99/vmbr10)", "slate"),
    ]
    cols = [52, 398, 744, 1090]
    bw, bh = 322, 84
    for i, (t, sub, third, col) in enumerate(guests):
        r, c = divmod(i, 4)
        x = cols[c]
        y = 440 + r * 100
        fill, stroke, tcol = COLORS[col]
        s.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="7" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
        s.append(label(x + 14, y + 20, t, 12, tcol, weight="700"))
        s.append(label(x + 14, y + 38, sub, 9.5, MUTED))
        s.append(label(x + 14, y + 56, third, 9.5, MUTED))
        if t in ("VM 200 · pfsense", "CT 109 · nametag", "CT 111 · watchyourlan"):
            s.append(label(x + bw - 12, y + 20, "stopped", 9, DIM, anchor="end"))

    s.append(label(hx + 20, hy + hh - 16, "storage: NVMe LVM-thin pool  ·  SATA LVM-thin pool  ·  local dir  ·  backup-4tb NFS → OMV 4 TB USB", 10.5, MUTED))

    # bottom flows
    s.append(box(30, 1070, 460, 80, "vzdump — weekly", ["Sun 22:00 · snapshot · zstd · keep-weekly 8 · +monthly 3",
                                                        "all guests (Nextcloud data excluded) → backup-4tb NFS"], "violet", 12, 9.5))
    s.append(box(510, 1070, 460, 80, "restic — daily 03:30", ["Nextcloud data + config.php + DB dump",
                                                               "keep-last 1 (--group-by \"\") · OMV 4 TB · restore-tested"], "violet", 12, 9.5))
    s.append(box(990, 1070, 460, 80, "pve-config — daily 03:15", ["/etc/pve + storage/jobs + priv (600)",
                                                                    "keep 14 · also: SMART tests & update report"], "violet", 12, 9.5))
    s.append(arrow(260, 1040, 260, 1068, "violet"))
    s.append(arrow(740, 1040, 740, 1068, "violet"))
    s.append(arrow(1220, 1040, 1220, 1068, "violet"))

    s.append(svg_end("generated from the live homelab — all IPs are RFC1918 / internal"))
    return "".join(s).replace("{H}", str(H - 10))


# ------------------------------------------------------------------ 2. NETWORK & ACCESS
def network():
    W, H = 1480, 790
    s = [svg_start(W, H, "Network & Remote Access"),
         header("WAN is a dynamic PPPoE address — DDNS updates every 1 min (Cloudflare + DuckDNS) · LAN 192.168.1.0/24")]

    s.append(box(40, 95, 320, 90, "Internet (WAN)", ["PPPoE · dynamic IPv4", "DDNS updated every minute"], "amber"))
    s.append(box(430, 95, 470, 90, "Port forwards @ MikroTik", ["TCP 80 / 443 → 192.168.1.201 (NPM)",
                                                              "UDP 51821 → WireGuard · 10.0.0.0/28"], "orange", 13, 10))
    s.append(box(960, 95, 480, 90, "WireGuard VPN · homelab-vpn", ["10.0.0.0/28 · peer .1 = MikroTik · clients .2/.3/.4",
                                                                   "split tunnel · also: wg-surfshark for the TV only"], "rose", 13, 10))
    s.append(arrow(360, 140, 428, 140, "amber"))
    s.append(arrow(900, 140, 958, 140, "orange", dash="4,3"))

    # LAN bus
    s.append(f'<line x1="60" y1="260" x2="1420" y2="260" stroke="#475569" stroke-width="2"/>')
    s.append(label(70, 250, "LAN 192.168.1.0/24 — vmbr0 — MikroTik DHCP .100–.200 · DNS 192.168.1.213 (AdGuard, DoH upstream)", 10.5, MUTED))
    s.append(arrow(200, 185, 200, 258, "orange"))
    s.append(arrow(740, 185, 740, 258, "orange", dash="4,3"))
    s.append(arrow(1200, 185, 1200, 258, "rose", dash="4,3"))

    lan_nodes = [
        (40,  "MikroTik router", ".1 · RouterOS 7", "DHCP · NAT · WG · DNS .213", "orange"),
        (280, "Nginx Proxy Manager", "CT 100 · .201", "29 proxy hosts · :443", "cyan"),
        (520, "AdGuard Home", "CT 113 · .213", "DNS :53 · 1.4M rules", "violet"),
        (760, "Warpgate bastion", "CT 108 · .117", "SSH 2222 · UI 8888", "rose"),
        (1000, "Mailcow", "CT 103 · .204", "MX mail.vantonopoulos.gr", "emerald"),
        (1220, "win11 VM", "VM 300 · .210", "Windows 11 · noVNC", "amber"),
    ]
    for x, t, sub, third, col in lan_nodes:
        s.append(box(x, 300, 220, 96, t, [sub, third], col, 12.5, 9.5))
        s.append(arrow(x + 110, 263, x + 110, 298, "slate", dash="2,3", width=1.2))

    # host container
    s.append(f'<rect x="40" y="440" width="1400" height="330" rx="14" fill="#050a12" stroke="#334155" stroke-width="2" stroke-dasharray="8,4"/>')
    s.append(label(60, 468, "PROXMOX HOST 192.168.1.200 — vmbr0 — all guests on one bridge", 13, TXT, weight="700"))

    # access paths
    s.append(box(70, 490, 400, 120, "Path A · Web (HTTPS)", ["Internet → MikroTik 443 → NPM",
                                                             "→ service:port over LAN",
                                                             "SSO redirect to auth.vantonopoulos.gr",
                                                             "TLS: *.vantonopoulos.gr (LE)"], "cyan", 13, 10))
    s.append(box(500, 490, 400, 120, "Path B · SSH via Warpgate", ["ssh <user>#<target>@.117:2222",
                                                                   "→ Warpgate uses own keys (3)",
                                                                   "→ target as root · full audit log",
                                                                   "targets: 15 CTs + proxmox"], "rose", 13, 10))
    s.append(box(930, 490, 480, 120, "Path C · WireGuard VPN", ["WG peer 10.0.0.x → LAN full access",
                                                            "10.0.0.0/28 · split tunnel",
                                                            "admin UIs + SSH over the tunnel",
                                                            "home devices reachable remotely"], "amber", 13, 10))
    s.append(box(70, 630, 1340, 110, "Internal DNS (AdGuard Home, CT 113)",
                 ["upstream DoH: Cloudflare + Quad9 (load balance) · bootstrap 1.1.1.1 / 9.9.9.9",
                  "rewrite *.vantonopoulos.gr → 192.168.1.201 (NPM) · mail.vantonopoulos.gr → 192.168.1.204",
                  "filters: OISD Big + AdGuard DNS + HaGeZi NSFW + Phishing Army + HaGeZi Threat Intel ≈ 1.4 M domains"], "violet", 13, 10))

    s.append(svg_end("LAN-only diagram · the only ports reachable from the internet are 80/443 (NPM) and UDP 51821 (WireGuard)"))
    return "".join(s).replace("{H}", str(H - 10))


# ------------------------------------------------------------------ 3. MAIL FLOW
def mail():
    W, H = 1480, 1080
    s = [svg_start(W, H, "Mail flow — Mailcow on CT 103 (192.168.1.204)"),
         header("domain vantonopoulos.gr · MX mail.vantonopoulos.gr · 7 mailboxes · 18 containers · outbound via Brevo relay")]

    # inbound
    s.append(box(30, 95, 260, 80, "External sender", ["MTA → MX mail.vantonopoulos.gr"], "amber"))
    s.append(box(330, 95, 300, 80, "MikroTik NAT", ["25 / 465 / 587 / 993 → .204"], "orange"))
    s.append(box(670, 95, 360, 80, "Postfix (inbound) · :25", ["smtpd · TLS · DNSBL · rspamd milter"], "emerald"))
    s.append(box(1070, 95, 380, 80, "rspamd → LMTP → Dovecot", ["DKIM verify · spam scoring · sieve filters"], "emerald"))
    s.append(arrow(290, 135, 328, 135, "amber"))
    s.append(arrow(630, 135, 668, 135, "orange"))
    s.append(arrow(1030, 135, 1068, 135, "emerald"))
    s.append(label(670, 200, "mailboxes: vasilis@ · info@ · admin@ · postmaster@ · abuse@ · misc@ · no-reply@  (5 GB each)", 10.5, MUTED))

    # outbound
    s.append(box(30, 300, 300, 100, "Mail client", ["Outlook mobile · SOGo webmail", "IMAP 993 SSL · SMTP 587 STARTTLS", "app passwords when TOTP is on"], "cyan"))
    s.append(box(380, 300, 300, 100, "Postfix submission :587", ["sasl auth · TLS 1.3", "sender_bcc → +sent", "sieve sent copy"], "emerald"))
    s.append(box(730, 300, 300, 100, "Brevo relay", ["smtp-relay.brevo.com:587", "IP authorised (WAN)", "SPF include:spf.brevo.com"], "amber"))
    s.append(box(1080, 300, 370, 100, "Recipient MTA", ["DKIM signed · SPF pass", "DMARC p=quarantine", "TLS-RPT _smtp._tls"], "slate"))
    s.append(arrow(330, 350, 378, 350, "cyan"))
    s.append(arrow(680, 350, 728, 350, "emerald"))
    s.append(arrow(1030, 350, 1078, 350, "amber"))

    # containers grid
    s.append(label(30, 460, "Mailcow containers (docker compose, /opt/mailcow-dockerized) — 18 running", 13, TXT, weight="700"))
    conts = ["nginx", "postfix", "rspamd", "dovecot", "sogo", "unbound", "clamd", "redis",
             "mysql", "memcached", "acme", "netfilter", "watchdog", "php-fpm", "olefy", "postfix-tlspol", "ofelia", "dockerapi"]
    for i, c in enumerate(conts):
        r, col = divmod(i, 6)
        x = 30 + col * 240
        y = 480 + r * 62
        s.append(f'<rect x="{x}" y="{y}" width="220" height="48" rx="6" fill="#0a2419" stroke="#34d399" stroke-width="1.2"/>')
        s.append(label(x + 110, y + 29, c, 11, "#6ee7b7", anchor="middle"))

    # DNS table
    s.append(box(30, 720, 700, 300, "DNS records (Cloudflare, DNS-only)", [], "violet", 13, 10))
    dns = [("A", "vantonopoulos.gr → WAN (dynamic, DDNS 1 min)", "amber"),
           ("CNAME", "* , www → vantonopoulos.gr (DNS-only)", "slate"),
           ("MX", "vantonopoulos.gr → mail.vantonopoulos.gr (10)", "emerald"),
           ("TXT", "v = spf1 mx include:spf.brevo.com ~all", "amber"),
           ("TXT", "dkim._domainkey → v=DKIM1; k=rsa; p=… (selector: dkim)", "emerald"),
           ("TXT", "_dmarc → v=DMARC1; p=quarantine; rua=…", "emerald"),
           ("TXT", "_smtp._tls → v=TLSRPTv1; rua=…", "emerald"),
           ("TXT", "_mta-sts? (see docs)", "slate")]
    yy = 758
    for typ, val, col in dns:
        s.append(f'<text x="55" y="{yy}" fill="{COLORS[col][1]}" font-size="11" font-weight="700">{escape(typ)}</text>')
        s.append(label(140, yy, val, 10.5, MUTED))
        yy += 31

    # security card
    s.append(box(760, 720, 690, 300, "Deliverability & security", [], "emerald", 13, 10))
    lines = ["• SPF + DKIM + DMARC p=quarantine + TLS-RPT",
             "• outbound through Brevo (WAN IP is dynamic → can't self-host reputation)",
             "• sieve: reject mail addressed to no-reply@ (send-only)",
             "• server-side sent copies: sender_bcc → user+sent",
             "• SOGo: 7 identities + signatures; 2FA (TOTP) available per mailbox",
             "• wildcard TLS for mail.vantonopoulos.gr (NPM cert, synced by cron)",
             "• no-reply@ used by Vaultwarden + Authentik (SMTP 587 STARTTLS)",
             "• backups: vzdump weekly (2.7 GB dump) — mail data inside"]
    yy = 758
    for ln in lines:
        s.append(label(790, yy, ln, 11, MUTED)); yy += 30

    s.append(svg_end("mail flow — all MX/submission ports come from the MikroTik NAT; NPM serves only webmail/SOGo"))
    return "".join(s).replace("{H}", str(H - 10))


# ------------------------------------------------------------------ 4. BACKUP FLOW
def backup():
    W, H = 1480, 1050
    s = [svg_start(W, H, "Backup & recovery"),
         header("3 parallel mechanisms · different targets · restore-tested · monitoring on the reports")]

    s.append(box(30, 100, 420, 130, "Proxmox guests", ["vzdump: all guests, snapshot mode",
                                                          "Nextcloud data dir excluded (restic covers it)",
                                                          "weekly Sun 22:00 · zstd · keep-weekly 8",
                                                          "+ keep-monthly 3"], "cyan", 13, 10))
    s.append(box(530, 100, 420, 130, "CT 105 Nextcloud", ["data/ (≈140 GB) · config.php",
                                                            "mariadb-dump (138 tables, 4.4 MB gz)",
                                                            "docker volumes · restic daily 03:30",
                                                            "keep 7d / 8w / 6m"], "emerald", 13, 10))
    s.append(box(1030, 100, 420, 130, "PVE config", ["/etc/pve (all lxc/qemu configs)",
                                                       "storage.cfg · jobs.cfg · priv",
                                                       "pve-config-backup daily 03:15",
                                                       "keep 14 · chmod 600"], "rose", 13, 10))

    s.append(box(30, 340, 420, 150, "backup-4tb (NFS)", ["192.168.1.205:/…/proxmox-backup/vzdump",
                                                            "vzdump-*.tar.zst + .log + .notes",
                                                            "4 TB USB HDD · ext4",
                                                            "SMART: short Sun / long 1st of month"], "violet", 13, 10))
    s.append(box(530, 340, 420, 150, "OMV 4 TB — restic repo", ["sftp:root@192.168.1.205:/srv/…/nextcloud",
                                                                   "password file on CT 105 + PVE host",
                                                                   "check --read-data-subset=2% ✅",
                                                                   "2 restore tests with sha256 MATCH"], "violet", 13, 10))
    s.append(box(1030, 340, 420, 150, "PVE config archive", ["/mnt/pve/backup-4tb/pve-config/",
                                                                "pve-config-<ts>.tar.gz (≈18.7 KB, 63 files)",
                                                                "restore: extract to /etc/pve",
                                                                "inside the 4 TB disk"], "violet", 13, 10))

    s.append(arrow(240, 230, 240, 338, "cyan"))
    s.append(arrow(740, 230, 740, 338, "emerald"))
    s.append(arrow(1240, 230, 1240, 338, "rose"))

    # verification band
    s.append(box(30, 550, 1420, 130, "Verification & monitoring", [], "amber", 13, 10))
    ver = ["• restore-tested: CT 106 → CT 199 boot OK (then destroyed)   • zstd -t on latest dumps = OK",
           "• restic snapshot check (2% read-data) = no errors · full backup 66 GiB in 8m25s (~131 MB/s)",
           "• pve-update-report (Sun 08:00 → Telegram): cert expiry · thin pool usage · backup age & last job status",
           "• SMART guard on the 4 TB: health daily 08:00, /run/smart-4tb-problem + syslog alert on failure",
           "• Uptime Kuma monitors 11 endpoints; fails → Telegram after 2 retries"]
    yy = 588
    for ln in ver:
        s.append(label(55, yy, ln, 11, MUTED)); yy += 20

    # retention table
    s.append(box(30, 720, 1420, 260, "Retention cheat-sheet", [], "slate", 13, 10))
    rows = [("mechanism", "schedule", "target", "retention"),
            ("vzdump (all guests)", "Sun 22:00", "backup-4tb NFS (CT 112 OMV 4 TB)", "8 weekly + 3 monthly"),
            ("restic (Nextcloud)", "daily 03:30", "OMV 4 TB (different disk!)", "keep-last 1 (--group-by \"\")"),
            ("pve-config", "daily 03:15", "backup-4tb/pve-config", "14 copies"),
            ("SMART short/long", "Sun 03:00 / 1st 04:00", "PVE host → /var/log/smart-4tb.log", "log rotated 500 lines")]
    yy = 760
    for i, row in enumerate(rows):
        col = TXT if i == 0 else MUTED
        w = "700" if i == 0 else "normal"
        for j, (xx, ww) in enumerate(zip([55, 380, 700, 1090], [320, 320, 390, 340])):
            s.append(label(xx, yy, row[j], 11 if i else 12, col, weight=w))
        yy += 32
        s.append(f'<line x1="55" y1="{yy - 12}" x2="1420" y2="{yy - 12}" stroke="#1e293b" stroke-width="1"/>')

    s.append(svg_end("backup diagram — zdump snapshot mode + restic + config; all targets are on the 4 TB disk or the NFS share"))
    return "".join(s).replace("{H}", str(H - 10))



# ------------------------------------------------------------------ 5. SSO FLOW
def sso():
    W, H = 1480, 900
    s = [svg_start(W, H, "Single sign-on — Authentik OIDC flow"),
         header("One identity provider (auth.vantonopoulos.gr) · OpenID Connect authorization-code flow · 3 apps integrated")]

    cols = {"b": (80, 320, 240), "a": (580, 320, 740), "i": (1080, 320, 1240)}
    s.append(box(80, 100, 320, 78, "Browser (user)", ["any device · cookies on *.vantonopoulos.gr"], "cyan", 13, 10))
    s.append(box(580, 100, 320, 78, "Application (Relying Party)", ["Nextcloud · Proxmox · invoice-tracker", "client_id + client_secret"], "emerald", 13, 10))
    s.append(box(1080, 100, 320, 78, "Authentik (Identity Provider)", ["/application/o/<slug>/ · token endpoint"], "rose", 13, 10))

    for cx in (240, 740, 1240):
        s.append(f'<line x1="{cx}" y1="182" x2="{cx}" y2="640" stroke="#334155" stroke-width="1.4" stroke-dasharray="4,4"/>')

    msgs = [
        (232, "b", "a", "1. GET https://<app>.vantonopoulos.gr", "cyan", None),
        (272, "a", "b", "2. 302 → auth.vantonopoulos.gr/application/o/<slug>/authorize?client_id=…", "emerald", None),
        (312, "b", "i", "3. follow redirect (SSO session cookie if already signed in)", "cyan", None),
        (352, "i", "b", "4. login flow: password (+ TOTP) · consent", "rose", None),
        (392, "b", "i", "5. submit credentials", "cyan", None),
        (432, "i", "b", "6. 302 back to app with ?code=…", "rose", None),
        (472, "b", "a", "7. GET /callback?code=…", "cyan", None),
        (512, "a", "i", "8. token request (code + client_secret) — server → server", "emerald", "4,3"),
        (552, "i", "a", "9. id_token + access_token (claims: sub, email, name)", "rose", None),
        (592, "a", "b", "10. session cookie → app content", "emerald", None),
    ]
    for y, frm, to, txt, col, dash in msgs:
        x1 = cols[frm][2]; x2 = cols[to][2]
        s.append(arrow(x1 + (6 if x2 > x1 else -6), y, x2 - (6 if x2 > x1 else -6), y, col, dash=dash))
        s.append(label((x1 + x2) / 2, y - 6, txt, 9.5, MUTED, anchor="middle"))

    s.append(box(60, 648, 1360, 56, "Claims validation & user mapping", ["the app verifies issuer, audience & signature, then maps claims to a local user — Nextcloud: provider identifier SSO, uid = nc_uid · Proxmox: OIDC realm authentik · invoice-tracker: custom client"], "violet", 12.5, 9.5))

    s.append(box(60, 724, 430, 100, "Nextcloud · user_oidc", ["provider identifier: SSO (login button label)",
                                                                 "discovery: …/application/o/nextcloud/.well-known/openid-configuration",
                                                                 "uid mapping: nc_uid · display name & email mapped"], "emerald", 12.5, 9))
    s.append(box(525, 724, 430, 100, "Proxmox VE", ["OIDC realm: authentik",
                                                        "browser login verified: vasilis@authentik",
                                                        "permissions via PVE ACLs for the mapped user"], "violet", 12.5, 9))
    s.append(box(990, 724, 430, 100, "invoice-tracker (custom app)", ["OIDC authorization-code client (Express)",
                                                                        "session issued after /api/me → 200",
                                                                        "link to native OIDC library"], "cyan", 12.5, 9))

    s.append(label(60, 855, "own auth (not OIDC): Vaultwarden · Home Assistant · Warpgate · AdGuard · SOGo · OpenMediaVault", 10, DIM))
    s.append(svg_end("SSO diagram — authorization-code flow; secrets never leave the server-to-server leg (8)"))
    return "".join(s).replace("{H}", str(H - 10))

if __name__ == "__main__":
    for name, fn in (("architecture.svg", overview), ("network-access.svg", network),
                     ("mail-flow.svg", mail), ("backup-flow.svg", backup), ("sso-flow.svg", sso)):
        p = os.path.join(OUT, name)
        open(p, "w", encoding="utf-8").write(fn())
        print("wrote", p, os.path.getsize(p))
