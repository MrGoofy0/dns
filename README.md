# Custom DNS Control Center

Termux-friendly local lab project: Flask dashboard, SQLite rules, a DNS test resolver, and Nginx reverse proxy.

## Important Android non-root limits

This configuration uses unprivileged ports: dashboard TCP 8080, DNS test UDP 5353, Nginx HTTP 8081 and HTTPS 8443. A typical router DHCP DNS setting expects port 53 and cannot specify 5353. Therefore this rootless Termux setup is **not yet a router-wide DNS server**. Do not configure the router to use this phone as DNS until port 53 is available through a supported setup (for example, a separate Linux host or rooted device).

Portless browser URLs require ports 80/443. This non-root setup uses 8081/8443, so URLs include the port. Nginx reverse proxy works on high ports; omitting the port is a separate privileged-port issue.

DNS overrides answer custom A records; unmatched requests forward to Cloudflare 1.1.1.1 / 1.0.0.1. DNS query logs are not browsing history. VPN, Android Private DNS, DoH and DoT can bypass this resolver. Tell network users before collecting DNS logs.

## Features

- Dashboard protected by an IP/CIDR allowlist (no password login)
- Add, enable/disable and delete domain rules\n- Bulk import up to 500 domain rules from CSV, with per-row validation and duplicate detection
- Multiple domains can point to one local IP
- Per-domain internal web port and generated Nginx virtual hosts
- SQLite storage, query log and CSV export
- Custom DNS A records and Cloudflare forwarding
- Manual start/stop scripts and self-signed TLS helper

## Install

In Termux:

```bash
pkg update -y && pkg upgrade -y
pkg install -y git
git clone https://github.com/MrGoofy0/dns.git
cd dns
bash scripts/setup.sh
```

## Configure admin access

Find the IP of the device that will open the dashboard (PC/other phone). It is not the server phone's IP. Edit `.env`:

```bash
nano .env
```

Example values (replace the admin IP with the real client IP):

```ini
ADMIN_ALLOWED_IPS=192.168.15.20
SERVER_IP=192.168.15.62
DEFAULT_DOMAIN=test.home.arpa
```

Multiple addresses or CIDRs can be comma-separated. Default is localhost-only; remote access returns 403 until configured.

## Start / stop

```bash
bash scripts/start.sh
```

On the phone open `http://127.0.0.1:8080`. From an allowed LAN device open `http://192.168.15.62:8080` (adjust if phone IP changes).

Stop all components:

```bash
bash scripts/stop.sh
```

Manual mode only; no automatic startup is configured.

## Bulk domain import\n\nOpen the dashboard and use **Bulk Domain Import**. Download the CSV template, fill it in, then upload it. Required columns are `domain` and `redirect_ip`; optional columns are `target_port` (defaults to `8080`) and `enabled` (`true`/`false`, defaults to `true`). Each row is validated independently. Invalid rows, duplicate rows in the file, and domains already in the database are skipped and listed in the import report. The upload is limited to 1 MB and 500 data rows. Import updates the generated Nginx configuration; validate and reload Nginx manually after import.\n\n## Multiple domains and Nginx

Add `alpha.home.arpa` and `beta.home.arpa` in the dashboard. Set Redirect IP to `192.168.15.62`; set each internal app port (e.g. 5001 and 5002). The dashboard writes `proxy/generated.conf`. Validate and reload Nginx after rule changes:

```bash
nginx -p "$PWD/" -c proxy/nginx.conf -t
nginx -p "$PWD/" -c proxy/nginx.conf -s reload
```

Applications should listen on `127.0.0.1` at their configured internal ports.

## DNS test

```bash
pkg install -y dnsutils
dig @127.0.0.1 -p 5353 test.home.arpa A
dig @127.0.0.1 -p 5353 example.org A
```

Add the test domain in the dashboard first. The second request is forwarded to Cloudflare. Port 5353 cannot normally be entered in a router DHCP DNS field.

## HTTPS test

```bash
bash scripts/cert.sh test.home.arpa
```

Nginx endpoints are `http://test.home.arpa:8081` and `https://test.home.arpa:8443`. Configure name resolution on the test client (for example, a temporary hosts-file entry pointing the name to 192.168.15.62). The generated certificate is self-signed; browsers warn until the certificate is explicitly trusted. This helper does not create a publicly trusted CA.

## Troubleshooting and security

- Dashboard 403: set `ADMIN_ALLOWED_IPS` to the admin client's actual IP and restart.
- Nginx error: inspect `logs/nginx-error.log`; run the config test before reload.
- DNS port busy: change `DNS_PORT` in `.env` and restart.
- Phone IP changes: update `SERVER_IP`; configure router DHCP reservation if supported.
- Android may stop background processes; battery optimization exclusions can help but do not guarantee uptime.
- Do not expose these services to the public internet. The dashboard has no password by design; keep the IP allowlist narrow. DNS logs can reveal requested domains.

## Not included / needs separate compatibility work

Router-wide DNS on port 53, portless HTTP/HTTPS on 80/443, reliable device discovery through a router DNS proxy, automatic Nginx reload, and trusted CA distribution are not claimed by this rootless starter. Router hardware model is still needed for DHCP/DNS capability checks.
