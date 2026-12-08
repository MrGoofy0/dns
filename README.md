# Custom DNS Control Center

A Linux-hosted local DNS server, LAN web dashboard, and plain-HTTP reverse proxy. SSL/HTTPS is intentionally not included.

## What it does

- Custom A-record overrides: a configured hostname resolves to this server's LAN IP.
- HTTP reverse proxy on port 80 routes each hostname to its configured private backend IP and port.
- Dashboard on port 8000, reachable from localhost and private LAN addresses.
- Add, enable/disable, and delete domain rules.
- CSV bulk import and downloadable template.
- DNS query logs and basic dashboard statistics.
- Unknown DNS queries are forwarded to Cloudflare (1.1.1.1, 1.0.0.1).
- DNS listens on both UDP and TCP port 53.

## Important requirements

This build targets Debian/Ubuntu Linux on a PC or VPS. It is not designed for unrooted Android Termux.

- The host needs a stable private LAN IPv4 address for home-network use.
- Port 53 (UDP/TCP) and port 80 (TCP) must be available.
- Configure the router's DHCP DNS setting to the server's LAN IP, then reconnect client devices or renew DHCP.
- Do not expose the dashboard (8000) or this DNS service to the public Internet.
- The dashboard has no password by design in this local-LAN build. Anyone on the trusted LAN can manage rules. Use only on a trusted network.
- This project uses plain HTTP only. Do not enter passwords or sensitive information on these HTTP sites.
- DNS only works for devices configured to use this DNS server. VPN, Private DNS, DoH/DoT, or other DNS settings may bypass it.
- This service does not provide public authoritative DNS for Internet users.

## Install on Debian/Ubuntu

Clone into the required path:

```bash
sudo apt-get update
sudo apt-get install -y git
sudo git clone https://github.com/MrGoofy0/dns.git /opt/custom-dns
cd /opt/custom-dns
sudo bash scripts/install.sh
```

Find the server's LAN IPv4 address:

```bash
hostname -I
```

Open the dashboard from a device on the same Wi-Fi:

```
http://SERVER-LAN-IP:8000
```

For example, if the server IP is 192.168.1.20, open http://192.168.1.20:8000.

Allow these ports only from your private LAN in the host firewall/router:
- TCP 8000: admin dashboard
- TCP 80: local websites
- UDP 53 and TCP 53: DNS

After confirming the server is running, set the router's DHCP DNS server to the server LAN IP. Router menu names vary by model.

## Add a domain

Example: an application is listening on 127.0.0.1:8000 on this same Linux server.

In the dashboard add:
- Domain: `test.home.arpa`
- Backend IP: `127.0.0.1`
- Backend port: `8000`

Then open `http://test.home.arpa` without writing `:8000`.

For another device on the LAN, use the backend device's private LAN IP and its app port. The target backend must accept connections from this server.

Use `home.arpa` or another domain you control for private testing. A made-up local DNS record does not register a public domain or make it accessible from the Internet.

## Service management

```bash
sudo systemctl status custom-dns
sudo systemctl restart custom-dns
sudo systemctl stop custom-dns
sudo journalctl -u custom-dns -f
```

## Troubleshooting

- **Port 53 already in use:** another resolver (often systemd-resolved/dnsmasq) is listening. Identify it with `sudo ss -lntup | grep ':53'`; do not disable system services without understanding the host's DNS setup.
- **Port 80 already in use:** stop or reconfigure the existing web server, or choose a different host setup. Portless HTTP URLs require port 80.
- **Domain does not resolve:** confirm the client uses this server as DNS, and check UDP/TCP 53 firewall rules.
- **Domain resolves but site fails:** verify backend IP/port and that the backend app is running.
- **Dashboard unavailable:** verify TCP 8000 firewall access and check service logs.

## Data

SQLite database: `data/custom_dns.sqlite3`. Back it up before moving or reinstalling.
