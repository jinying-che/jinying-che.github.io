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
| Server | Raspberry Pi, Ethernet IP `192.168.50.52` |
| Domain | `chejinying.com`, DNS hosted on AWS Route 53 |

> `203.0.113.10` is a documentation address (RFC 5737) standing in for the real public IP.

## Architecture

![A browser resolves chejinying.com to the home static IP, the router forwards ports 80 and 443 to nginx on the Raspberry Pi](/images/raspberry_pi_vps_arch.png)

1. The browser asks DNS for `chejinying.com` and gets the home static IP.
2. It connects to that IP on port 80 or 443. The packet reaches the ASUS router.
3. The router forwards (DNAT) ports 80/443 to the Pi at `192.168.50.52`.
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

### 2.1 Forward Ports to the Wired IP

The Pi can stay connected to both Ethernet and Wi-Fi. Under **LAN → DHCP Server → Manually Assigned IP**, reserve `192.168.50.52` for the MAC address of `eth0` (Ethernet). Wi-Fi (`wlan0`) has its own address, `192.168.50.54`.

Under **WAN → Virtual Server / Port Forwarding**, enable port forwarding and add these rules.

| Service | External port | Internal IP | Internal port | Protocol |
|---|---|---|---|---|
| HTTP | 80 | 192.168.50.52 | 80 | TCP |
| HTTPS | 443 | 192.168.50.52 | 443 | TCP |
| SSH (deploy) | 2222 | 192.168.50.52 | 22 | TCP |

### 2.2 Test Port Forwarding

Before nginx is running, even a correct forwarding rule can give you `Connection refused` because nothing is listening on port 80. A temporary Python server lets you test HTTP before changing DNS.

**On the Pi**, serve a single test page from a fresh directory. Leave the server running.

```bash
test_dir=$(mktemp -d) &&
echo 'Port forwarding works!' \
  > "$test_dir/index.html" &&
python3 -m http.server 8080 \
  --bind 192.168.50.52 \
  --directory "$test_dir"
```

**From another device on the LAN**, check that the Pi returns `Port forwarding works!` before testing the router.

```bash
curl -m 5 http://192.168.50.52:8080/
```

On the ASUS router, temporarily change **only the HTTP rule's internal port** to `8080`. The router now forwards public TCP port `80` to `192.168.50.52:8080`.

**Test over mobile data.** A request to the public IP from home Wi-Fi depends on NAT loopback (hairpin NAT). Use a laptop on a cellular hotspot, replacing `203.0.113.10` with your public IPv4 address from Step 1.

If you started the server over SSH from that laptop, keep it on the LAN and open the HTTP URL on a phone with Wi-Fi off instead.

```bash
curl -m 5 http://203.0.113.10:80/
# Port forwarding works!

# Optional TCP check
nc -vz -w 5 203.0.113.10 80
```

Seeing `Port forwarding works!` over mobile data confirms that the request reached the Pi. A successful `nc` check only tells you that something accepted the TCP connection.

**If only the LAN test works**, run `tcpdump` in a second terminal on the Pi and repeat the external request. Install it with `sudo apt install tcpdump` if needed.

```bash
sudo tcpdump -nni eth0 'tcp port 8080'
```

`-nn` keeps IP addresses and ports numeric. `-i eth0` selects Ethernet. Watch the **internal** port because the router has already translated `80` to `8080`.

- **No incoming SYN** (`Flags [S]`) during the test — check the forwarding rule, WAN IP, upstream NAT and ISP filtering.
- **SYN arrives but the page fails to load** — check the Pi's firewall, the Python server and the return route.

**After the test**, restore the HTTP rule to `80 → 192.168.50.52:80` for nginx and Certbot. Stop the temporary server and any packet capture with `Ctrl+C`.

## Step 3: DNS

In Route 53, hosted zone `chejinying.com`:

| Name | Type | Value | TTL |
|---|---|---|---|
| `chejinying.com` | A | `203.0.113.10` | 300 |
| `www.chejinying.com` | CNAME | `chejinying.com` | 300 |

```bash
dig +short chejinying.com A @8.8.8.8        # 203.0.113.10
dig +short www.chejinying.com A @8.8.8.8    # chejinying.com. then 203.0.113.10
```

## Step 4: nginx

```bash
sudo apt update
sudo apt install -y nginx
sudo rm /etc/nginx/sites-enabled/default
```

Copy your site config to `/etc/nginx/conf.d/chejinying.conf`. It points at the certificate under `/etc/letsencrypt/live/chejinying.com/`, which does not exist yet, so `nginx -t` fails until Step 5. Stop nginx so port 80 is free for certbot:

```bash
sudo systemctl stop nginx
```

> Debian loads both `conf.d/*.conf` and `sites-enabled/*`. Keep the site in only one of them, or nginx fails on duplicate blocks.

## Step 5: HTTPS with Let's Encrypt

certbot answers the HTTP-01 challenge itself on port 80 (`--standalone`), so it does not depend on nginx:

```bash
sudo apt install -y certbot
sudo certbot certonly --standalone \
  --cert-name chejinying.com -d chejinying.com -d www.chejinying.com \
  --pre-hook "systemctl stop nginx" --post-hook "systemctl start nginx"

sudo nginx -t
sudo systemctl enable --now nginx
sudo certbot renew --dry-run
```

The hooks are saved for renewal: nginx stops for a few seconds while certbot renews, then starts with the new certificate. `certbot.timer` runs the renewal.

## Step 6: Deploy the Site

The GitHub Actions workflow rsyncs each build to `/var/www/site/releases/<sha>`, points `/var/www/site/current` at it and reloads nginx. On the Pi:

```bash
sudo adduser --disabled-password --gecos "" deploy
sudo install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
sudo install -m 600 -o deploy -g deploy deploy_key.pub /home/deploy/.ssh/authorized_keys
sudo install -d -o deploy -g deploy /var/www/site/releases
echo 'deploy ALL=(root) NOPASSWD: /usr/bin/systemctl reload nginx' | sudo tee /etc/sudoers.d/deploy-nginx
sudo chmod 440 /etc/sudoers.d/deploy-nginx
```

Set the repository secrets `VPS_HOST=203.0.113.10`, `VPS_PORT=2222`, `VPS_USER=deploy` and `SSH_PRIVATE_KEY`, then re-run the workflow.

## Step 7: Verify from Outside

From a machine outside the home network:

```bash
curl -sI http://chejinying.com/tech/ | grep -iE '^HTTP|^location'    # 301 → https://chejinying.com/tech/
curl -sI https://chejinying.com/tech/ | head -1                      # HTTP/2 200
curl -sI https://www.chejinying.com/tech/ | head -1                  # HTTP/2 200
openssl s_client -connect chejinying.com:443 -servername chejinying.com </dev/null 2>/dev/null \
  | openssl x509 -noout -enddate -ext subjectAltName
```

| Symptom | Likely cause |
|---|---|
| DNS returns the old IP | TTL not expired, check `dig @8.8.8.8` |
| Connection timeout | Port forward missing, firewall, ISP blocks inbound ports, or CGNAT |
| certbot challenge fails | DNS not on the Pi yet, or port 80 not forwarded |
| 404 on every page | Site not deployed yet (Step 6) |

## Step 8: Security

- SSH: key-only login (`PasswordAuthentication no`), reachable from outside only on port 2222
- Forward only 80, 443 and 2222
- Bind internal services such as Grafana to `127.0.0.1`, so they are reachable only through nginx
- `unattended-upgrades` and `fail2ban`

## Step 9: Retire the Old Server

After a few days on the Pi:

```bash
sudo systemctl disable --now nginx certbot.timer    # on the old server
```

## References

- [RFC 6598: 100.64.0.0/10 Shared Address Space](https://www.rfc-editor.org/rfc/rfc6598)
- [Certbot](https://certbot.eff.org/)
- [mtr](/tech/posts/network/mtr/)
