```markdown
# Docker Network Diagnostics Cheat Sheet

## 💡 The Golden Rule
**Never edit system/kernel network settings or firewalls if you didn't change them yourself.**

* **It is NOT:** UFW/iptables, kernel routing, or Tailscale interference.
* **It IS:** A crashed or orphaned Docker bridge interface (`br-...`) caused by a physical interface (Wi-Fi/LAN) restart.

---

## 🔍 Quick Diagnostic Checklist

### 1. Test Host-to-Container Bridge Directly
Bypass physical host IPs and probe the virtual bridge directly on the server host:
```bash
# Extract container internal IP (e.g., 172.18.0.2)
docker inspect <container_id> | grep IPAddress

# Test port directly on the internal bridge IP
nc -zv 172.18.0.2 5432

```

*If this fails, the Docker bridge routing is broken—do not touch OS configs.*

### 2. Protocol Differences (TCP vs ICMP)

* `ping` uses **ICMP** (Layer 3).
* Database services use **TCP** (Layer 4).
* Docker port-forwarding (`5432:5432`) maps TCP only. **Pinging containers directly usually fails by default—always test with `nc -zv` (TCP).**

---

## ⚡ The Fix: Reset Virtual Bridge Stack

If direct container reachability (`nc -zv <container_ip> 5432`) fails, reset the Docker network stack:

```bash
# 1. Stop containers and remove current virtual bridge
docker compose down

# 2. Clean up orphaned networks
docker network prune -f

# 3. Start stack (rebuilds fresh bridge & iptables hooks)
docker compose up -d

```

---

📌 **TL;DR:** If SSH works but Docker services fail → Test direct container bridge IP with `nc -zv` → Reset Compose stack.

```

```