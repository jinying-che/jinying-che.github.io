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

> A hint from `mtr`: if hop 2 is in `100.64.0.0/10` (here `100.71.0.2`), check further. That range is reserved for CGNAT, but many ISPs also use it for internal links, so it is not proof on its own. Why your own public IP never shows up in a trace is explained in [MTR: Why Your Own Public IP Never Appears](/tech/posts/network/mtr/#why-your-own-public-ip-never-appears).

## Step 2: Router

1. **Fixed LAN IP for the Pi**: LAN → DHCP Server → Manually Assigned IP → bind the Pi's MAC to `192.168.50.54`. Use Ethernet if you can; Wi-Fi works but is less stable for a server.
2. **Port forwarding**: WAN → Virtual Server / Port Forwarding:

| Service | External port | Internal IP | Internal port | Protocol |
|---|---|---|---|---|
| HTTP | 80 | 192.168.50.54 | 80 | TCP |
| HTTPS | 443 | 192.168.50.54 | 443 | TCP |
| SSH (deploy) | 2222 | 192.168.50.54 | 22 | TCP |

3. **Keep the router's own services off these ports**: the ASUS web UI and AiCloud must not be exposed on 80/443 from the WAN side.

> Testing from inside the LAN to `203.0.113.10` depends on NAT loopback (hairpin NAT). Test from outside, e.g. a phone on mobile data.

## Step 3: nginx and the Site (HTTP Only)

### 3.1 Install nginx

Nothing else may listen on 80/443:

```bash
sudo ss -ltnp | grep -E ':(80|443)\b'    # expect no output
sudo apt update
sudo apt install -y nginx
sudo rm /etc/nginx/sites-enabled/default
```

Debian loads both `/etc/nginx/conf.d/*.conf` and `/etc/nginx/sites-enabled/*`. Keep the site in **one** place, `conf.d/`, or nginx fails on duplicate blocks.

### 3.2 HTTP-only site

`/etc/nginx/conf.d/chejinying.conf`:

```nginx
server {
    listen 80;
    listen [::]:80;
    server_name chejinying.com www.chejinying.com;

    root /var/www/site/current;

    # Let's Encrypt HTTP-01 challenge (Step 5)
    location ^~ /.well-known/acme-challenge/ {
        root /var/www/site/current;
    }

    location = / {
        return 301 /tech/;
    }

    location ^~ /tech/ {
        alias /var/www/site/current/;
        try_files $uri $uri/ =404;
    }
}
```

The blog is built with `baseURL = "https://chejinying.com/tech/"`, so `/tech/` maps to the build root with `alias`. The ACME location is needed in Step 5.

### 3.3 Deploy the site

The GitHub Actions workflow (`.github/workflows/vps.yml`) rsyncs each build to `/var/www/site/releases/<sha>`, points `/var/www/site/current` at it and reloads nginx. Prepare the Pi for it:

```bash
# deploy user with the workflow's public key
sudo adduser --disabled-password --gecos "" deploy
sudo install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
sudo tee /home/deploy/.ssh/authorized_keys < deploy_key.pub
sudo chown deploy:deploy /home/deploy/.ssh/authorized_keys

# release directory owned by the deploy user
sudo install -d -o deploy -g deploy /var/www/site/releases

# allow only the nginx reload
echo 'deploy ALL=(root) NOPASSWD: /usr/bin/systemctl reload nginx' | sudo tee /etc/sudoers.d/deploy-nginx
sudo chmod 440 /etc/sudoers.d/deploy-nginx
```

Point the repository secrets at the Pi: `VPS_HOST` = `203.0.113.10`, `VPS_PORT` = `2222`, `VPS_USER` = `deploy`, `SSH_PRIVATE_KEY` = the matching private key. Then re-run the workflow.

### 3.4 Firewall and local check

```bash
sudo apt install -y ufw
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable

sudo nginx -t && sudo systemctl reload nginx
curl -sI --resolve chejinying.com:80:127.0.0.1 http://chejinying.com/tech/ | head -1    # HTTP/1.1 200 OK
```

## Step 4: DNS

In Route 53, hosted zone `chejinying.com`, lower the TTL of the existing records to 300 a day ahead, then set:

| Name | Type | Value | TTL |
|---|---|---|---|
| `chejinying.com` | A | `203.0.113.10` | 300 |
| `www.chejinying.com` | CNAME | `chejinying.com` | 300 |

Verify both names, then HTTP from outside the home network:

```bash
dig +short chejinying.com A @8.8.8.8        # 203.0.113.10
dig +short www.chejinying.com A @8.8.8.8    # chejinying.com. then 203.0.113.10
curl -sI http://chejinying.com/tech/ | head -1    # HTTP/1.1 200 OK
```

Raise the TTL again once everything is stable.

## Step 5: HTTPS with Let's Encrypt

### 5.1 Issue the certificate

`certonly --webroot` gets the certificate without touching the nginx config. Let's Encrypt fetches the challenge file over port 80 from the ACME location in Step 3.2.

```bash
sudo apt install -y certbot
sudo certbot certonly --webroot -w /var/www/site/current \
  --cert-name chejinying.com -d chejinying.com -d www.chejinying.com \
  --deploy-hook "systemctl reload nginx"
sudo certbot certificates    # Domains: chejinying.com www.chejinying.com
```

`--deploy-hook` reloads nginx after every renewal, so it picks up the new certificate.

### 5.2 Full site config

Replace `/etc/nginx/conf.d/chejinying.conf`: port 80 now only serves the ACME challenge and redirects to HTTPS; port 443 serves the site, `/x/` and Grafana.

```nginx
# nginx site config for chejinying.com, served from the Raspberry Pi.
# Install: /etc/nginx/conf.d/chejinying.conf (only there, not also in sites-enabled).
# Needs nginx 1.22+ (Debian 12) and a Let's Encrypt certificate for chejinying.com.

# This is required to proxy Grafana Live WebSocket connections.
map $http_upgrade $connection_upgrade {
    default upgrade;
    ''      close;
}

server {
    listen 80;
    listen [::]:80;
    server_name chejinying.com www.chejinying.com;

    location ^~ /.well-known/acme-challenge/ {
        allow all;
        root /var/www/site/current;
    }

    location / {
        return 301 https://$host$request_uri;
    }
}

upstream grafana {
    server 127.0.0.1:3000;
}

server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name chejinying.com www.chejinying.com;

    ssl_certificate     /etc/letsencrypt/live/chejinying.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/chejinying.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 1d;

    root /var/www/site/current;
    index index.html;
    error_page 404 /404.html;

    # Redirect site root to /tech/
    location = / {
        return 301 /tech/;
    }

    # Ensure /tech (no slash) canonicalizes
    location = /tech {
        return 301 /tech/;
    }

    # Serve /tech/ from the site root. alias (not rewrite) keeps the index
    # lookup for /tech/posts/x/ inside this block instead of "location /".
    # Missing pages return 404, not the home page.
    location ^~ /tech/ {
        alias /var/www/site/current/;
        try_files $uri $uri/ =404;
    }

    location /grafana/ {
        rewrite ^/grafana/(.*) /$1 break;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_pass http://grafana;
    }

    # Proxy Grafana Live WebSocket connections.
    location /grafana/api/live/ {
        rewrite ^/grafana/(.*) /$1 break;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection $connection_upgrade;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_pass http://grafana;
    }

    # Ensure /x (no slash) canonicalizes
    location = /x {
        return 301 /x/;
    }

    # Serve /x/ from the release's x/ directory
    location ^~ /x/ {
        autoindex off;
        try_files $uri $uri/ =404;
    }

    # Hugo's 404 page, only reachable through error_page
    location = /404.html {
        internal;
    }

    # Everything else: the build root is not a second copy of /tech/
    location / {
        return 404;
    }
}
```

```bash
sudo nginx -t && sudo systemctl reload nginx
```

### 5.3 Renewal

```bash
sudo certbot renew --dry-run
systemctl list-timers | grep certbot    # certbot.timer runs twice a day
```

## Step 6: Verify from Outside

From a machine outside the home network:

```bash
curl -sI http://chejinying.com/tech/ | grep -iE '^HTTP|^location'           # 301 → https://chejinying.com/tech/
curl -sI https://chejinying.com/ | grep -iE '^HTTP|^location'               # 301 → /tech/
curl -sI https://chejinying.com/tech/ | head -1                             # HTTP/2 200
curl -sI https://www.chejinying.com/tech/ | head -1                         # HTTP/2 200
curl -sI https://chejinying.com/tech/no-such-page/ | head -1                # HTTP/2 404
openssl s_client -connect chejinying.com:443 -servername chejinying.com </dev/null 2>/dev/null \
  | openssl x509 -noout -issuer -enddate -ext subjectAltName
```

If it fails, check layer by layer:

| Symptom | Likely cause |
|---|---|
| DNS returns the old IP | TTL not expired, check `dig @8.8.8.8` |
| Connection timeout | Port forward missing, ufw blocking, ISP blocks inbound 80/443, or CGNAT |
| Connection refused | Forward points to the wrong LAN IP, or nginx not listening |
| certbot challenge fails | DNS not on the Pi yet, port 80 not reachable, or ACME location missing |
| Certificate error on `www` | `www` missing from `-d`, or no `www` DNS record |

## Step 7: Security

Exposing a home server opens your home network to the internet. Minimum hardening:

- SSH: key-only login (`PasswordAuthentication no`, `PermitRootLogin no`), reachable from outside only on the forwarded port 2222 for the deploy
- `fail2ban` for SSH and nginx
- `unattended-upgrades` for security updates
- Forward only 80, 443 and the deploy SSH port; everything else stays closed
- Bind internal services such as Grafana to `127.0.0.1` (`http_addr = 127.0.0.1` in `grafana.ini`), so they are reachable only through nginx
- Consider putting the Pi on a separate VLAN or guest network

## Step 8: Retire the Old Server

Once the Pi has served traffic for a few days and the old DNS TTL has long expired:

```bash
# on the old server
sudo systemctl disable --now nginx certbot.timer
```

Then shut it down, and remove it from anything that still points at it.

## References

- [RFC 6598: 100.64.0.0/10 Shared Address Space](https://www.rfc-editor.org/rfc/rfc6598)
- [Certbot instructions for nginx](https://certbot.eff.org/)
- [mtr](/tech/posts/network/mtr/)
