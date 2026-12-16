---
title: "Set Up a VPS on a Raspberry Pi: Static IP, nginx and HTTPS"
date: "2026-12-16T23:52:23+08:00"
tags: ["network", "nginx", "raspberry-pi"]
description: "Serve chejinying.com on ports 80 and 443 from a Raspberry Pi at home, using a broadband static IP, a DNS A record, router port forwarding, nginx and Let's Encrypt."
draft: true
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

Ask a service on the internet which address your traffic comes from.

Over HTTP:

```bash
curl -s ifconfig.me
# 203.0.113.10
```

Over DNS, without curl:

```bash
# OpenDNS answers the special name myip.opendns.com with the asker's address (A record)
dig +short myip.opendns.com @resolver1.opendns.com
# 203.0.113.10

# Google answers with a TXT record instead
dig TXT +short o-o.myaddr.l.google.com @ns1.google.com
# "203.0.113.10"
```

| Part | Meaning |
|---|---|
| `myip.opendns.com` | Special name. No stored record; the server replies with the source IP of the query |
| `@resolver1.opendns.com` | Ask this server directly, skipping the router and ISP resolver. Otherwise the answer would be the ISP resolver's IP |
| `+short` | Print only the answer |
| `TXT` | Ask for a text record, which is why Google's answer is quoted |

Both methods show the address the outside world sees. They do **not** prove that this address sits on your router (see CGNAT below).

### 1.2 Why Traceroute Never Shows Your Own Public IP

```bash
mtr -rw 8.8.8.8
```

```
HOST: raspberrypi                     Loss%   Snt   Last   Avg  Best  Wrst StDev
  1.|-- RT-BE86U-2E58                    0.0%    10    4.2   3.4   1.2   4.3   1.2
  2.|-- 100.71.0.2                      50.0%    10    3.1   7.6   3.1  11.7   3.3
  3.|-- 103-6-148-172.myrepublic.com.sg  0.0%    10  103.4  15.3   3.3 103.4  31.0
  4.|-- 72.14.196.14                     0.0%    10   22.2   8.9   4.9  22.2   4.8
  5.|-- 209.85.255.97                    0.0%    10   11.5   9.4   4.7  13.9   2.7
  6.|-- 142.251.241.1                    0.0%    10    7.3   5.5   3.8   8.6   1.7
  7.|-- dns.google                       0.0%    10    3.6   6.8   3.6  11.9   2.2
```

Each hop replies from the interface **facing you**:

```
Pi 192.168.50.54 ──LAN── [router] ──WAN 203.0.113.10── [ISP 100.71.0.2] ── ... ── 8.8.8.8
                     ▲                    ▲
            hop 1 replies from      never shown: it faces
            the LAN side            away from you
```

- Hop 1 is the router's LAN address, so the WAN address (the public IP) never appears.
- The Pi itself only has `192.168.50.54`. The router rewrites the source address on the way out (SNAT), so nothing on the Pi holds the public IP.
- The 50% loss at hop 2 is ICMP rate limiting on the ISP router, not real loss: every later hop shows 0%.

### 1.3 Rule Out CGNAT

Hop 2 is `100.71.0.2`, inside `100.64.0.0/10`, the range reserved for carrier-grade NAT. That alone is not proof of CGNAT, because many ISPs number their internal links from this range. The real check is the router's own WAN address:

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

## Cloud VPS vs Home Raspberry Pi

| | Cloud VPS | Raspberry Pi at home |
|---|---|---|
| Cost | Monthly fee | Hardware once + electricity |
| Uptime | Data center power and network | Depends on home power, broadband and router |
| Upload bandwidth | Data center link | Home upload speed |
| Public IP | Included | Needs a static IP, no CGNAT |
| Security impact | Isolated from home | Exposes a device on the home network |
| Hardware | Virtual, easy to resize | ARM, limited CPU and RAM, SD card wear |

## References

- [RFC 6598: 100.64.0.0/10 Shared Address Space](https://www.rfc-editor.org/rfc/rfc6598)
- [Certbot instructions for nginx](https://certbot.eff.org/)
- [mtr](/tech/posts/network/mtr/)
