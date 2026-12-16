---
title: "Set Up a VPS on a Raspberry Pi: Static IP, nginx and HTTPS"
date: "2026-12-16T23:52:23+08:00"
tags: ["network", "nginx", "raspberry-pi"]
description: "Serve chejinying.com on ports 80 and 443 from a Raspberry Pi at home, using a broadband static IP, a DNS A record, router port forwarding, nginx and Let's Encrypt."
---

## Goal

Serve `chejinying.com` from a Raspberry Pi at home instead of a cloud VPS:

- `http://chejinying.com` (port 80) redirects to HTTPS
- `https://chejinying.com` (port 443) is served by nginx on the Pi

What we have:

| Item | Value |
|---|---|
| Broadband | Static public IP (`203.0.113.10` in this post) |
| Router | ASUS RT-BE86U |
| Server | Raspberry Pi, LAN IP `192.168.50.54` |
| Domain | `chejinying.com`, DNS hosted on AWS Route 53 |

> `203.0.113.10` is a documentation address (RFC 5737) standing in for the real public IP.

## Architecture

![A browser resolves chejinying.com to the home static IP, the router forwards ports 80 and 443 to nginx on the Raspberry Pi](/images/raspberry_pi_vps_arch.png)

1. The browser asks DNS for `chejinying.com` and gets the home static IP.
2. It connects to that IP on port 80 or 443. The packet reaches the ASUS router.
3. The router forwards (DNAT) ports 80/443 to the Pi at `192.168.50.54`.
4. nginx on the Pi terminates TLS and serves the site.

## Step 1: Check the Prerequisites

### 1.1 Find the Public IP

Ask a service on the internet which address your traffic comes from:

```bash
curl -s ifconfig.me
# 203.0.113.10

# or over DNS, without curl
dig +short myip.opendns.com @resolver1.opendns.com
# 203.0.113.10
```

This is the address the outside world sees. It does **not** prove that the address sits on your router.

### 1.2 Rule Out CGNAT

Port forwarding only works if the public IP is on your router's WAN interface. Compare the router's WAN IP with the address above:

| Router WAN IP | Meaning | Port forwarding works? |
|---|---|---|
| Same as `curl ifconfig.me` | Public IP is on your router | Yes |
| `100.64.x.x` – `100.127.x.x` or `10.x.x.x` | Behind CGNAT, the public IP is shared | No, ask the ISP to apply the static IP |

Where to read it:

- ASUS web UI: `http://router.asus.com` → Network Map → Internet status → WAN IP
- Or over UPnP, if enabled on the router (WAN → Internet Connection → Enable UPnP):

```bash
sudo apt install -y miniupnpc
upnpc -s | grep ExternalIP
```

TODO: record the result.

> A hint from `mtr`: if hop 2 is in `100.64.0.0/10` (here `100.71.0.2`), check further. That range is reserved for CGNAT, but many ISPs also use it for internal links, so it is not proof on its own. Why your own public IP never shows up in a trace is explained in [MTR: Why Your Own Public IP Never Appears](/tech/posts/network/mtr/#why-your-own-public-ip-never-appears).

## Step 2: Router

TODO: fill in while doing it.

1. **Fixed LAN IP for the Pi**: LAN → DHCP Server → Manually Assigned IP → bind the Pi's MAC to `192.168.50.54`.
2. **Port forwarding**: WAN → Virtual Server / Port Forwarding:

| Service | External port | Internal IP | Internal port | Protocol |
|---|---|---|---|---|
| HTTP | 80 | 192.168.50.54 | 80 | TCP |
| HTTPS | 443 | 192.168.50.54 | 443 | TCP |

3. **Do not use the router's own ports**: make sure the ASUS web UI and AiCloud are not exposed on 80/443 from the WAN side.

> Testing from inside the LAN to `203.0.113.10` depends on NAT loopback (hairpin NAT). Always test from outside, e.g. a phone on mobile data.

## Step 3: DNS

TODO: fill in while doing it.

In Route 53, hosted zone `chejinying.com`:

| Name | Type | Value | TTL |
|---|---|---|---|
| `chejinying.com` | A | `203.0.113.10` | 300 |
| `www.chejinying.com` | CNAME | `chejinying.com` | 300 |

- Lower the TTL **before** the switch so a rollback propagates quickly. Raise it again once stable.
- The domain currently points to a cloud VPS. Switching the A record moves all traffic, including `/tech/`, to the Pi, so the Pi must serve the same content first.

Verify:

```bash
dig +short chejinying.com A
dig +short chejinying.com A @8.8.8.8
```

## Step 4: nginx on the Pi

TODO: fill in while doing it.

Make sure nothing else is already listening on 80/443:

```bash
sudo ss -ltnp | grep -E ':(80|443)\b'
```

Install:

```bash
sudo apt update
sudo apt install -y nginx
```

Minimal site, `/etc/nginx/sites-available/chejinying.com`:

```nginx
server {
    listen 80;
    listen [::]:80;
    server_name chejinying.com www.chejinying.com;

    root /var/www/site/current;
    index index.html;

    location / {
        try_files $uri $uri/ =404;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/chejinying.com /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx
```

Firewall on the Pi:

```bash
sudo apt install -y ufw
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

## Step 5: HTTPS with Let's Encrypt

TODO: fill in while doing it.

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d chejinying.com -d www.chejinying.com --redirect
sudo certbot renew --dry-run
```

- The HTTP-01 challenge needs port **80** reachable from the internet, which is why port 80 stays open even though the site is HTTPS-only.
- `--redirect` adds the 80 → 443 redirect.
- Renewal runs from a systemd timer: `systemctl list-timers | grep certbot`.

## Step 6: Verify from Outside

TODO: fill in while doing it. Run from a machine outside the home network:

```bash
curl -I http://chejinying.com     # expect 301 to https
curl -I https://chejinying.com    # expect 200
openssl s_client -connect chejinying.com:443 -servername chejinying.com </dev/null 2>/dev/null \
  | openssl x509 -noout -issuer -dates
```

If it fails, check layer by layer:

| Symptom | Likely cause |
|---|---|
| DNS returns the old IP | TTL not expired, check `dig @8.8.8.8` |
| Connection timeout | Port forward missing, ufw blocking, ISP blocks inbound 80/443, or CGNAT |
| Connection refused | Forward points to the wrong LAN IP, or nginx not listening |
| Certificate error | certbot not run, or wrong `server_name` |

## Step 7: Security

Exposing a home server opens your home network to the internet. Minimum hardening:

- SSH: key-only login, `PasswordAuthentication no`, do not forward port 22 (or use a non-default port / VPN)
- `fail2ban` for SSH and nginx
- `unattended-upgrades` for security updates
- Only forward 80/443; everything else stays closed
- Consider putting the Pi on a separate VLAN or guest network

## References

- [RFC 6598: 100.64.0.0/10 Shared Address Space](https://www.rfc-editor.org/rfc/rfc6598)
- [Certbot instructions for nginx](https://certbot.eff.org/)
- [mtr](/tech/posts/network/mtr/)
