# AI-Powered Network Troubleshooter — Cisco IOS/IOS-XE × Claude AI

A next-generation network troubleshooting tool that combines **live Cisco device diagnostics** with **Claude AI analysis**. Describe your problem in plain English — the script collects the right data automatically and returns a root cause analysis with exact CLI fix commands.

Built for network engineers who want to work smarter with AI in 2026.

---

## How it works

```
You describe the problem
        ↓
Script auto-detects problem type (BGP / OSPF / Interface / VPN / CPU / Connectivity)
        ↓
SSH into your Cisco device → runs targeted diagnostic commands
        ↓
Sends all data to Claude AI
        ↓
Returns: Root cause + Severity + Exact fix commands + Prevention tips
        ↓
Saves full report to file
```

---

## Sample output

```
Describe your network problem: BGP neighbor 10.0.0.2 is down

  [✓] Problem category detected: BGP
  [✓] Will run 4 targeted diagnostic commands
  [~] Connecting to Core-Router-01 (192.168.1.1)... ✓ Connected
  [~] Running 4 diagnostic commands...
      ✓ show ip bgp summary
      ✓ show ip bgp neighbors | include BGP|state|prefix
      ✓ show ip route bgp | head 20
      ✓ show logging | include BGP | tail 20
  [~] Sending diagnostics to Claude AI... ✓ Analysis complete

══════════════════════════════════════════════════════════════════════
  AI ANALYSIS & RECOMMENDATIONS
══════════════════════════════════════════════════════════════════════

**ROOT CAUSE ANALYSIS**
The BGP neighbor 10.0.0.2 is in Idle state. The logs show repeated
TCP connection refused errors. This indicates the remote peer is
not accepting connections on port 179...

**SEVERITY: High**
BGP session failure causes loss of all routes learned from this peer...

**IMMEDIATE FIX**
  router bgp 65001
   neighbor 10.0.0.2 shutdown
   no neighbor 10.0.0.2 shutdown

  ! Verify TCP connectivity first:
  telnet 10.0.0.2 179

**VERIFICATION STEPS**
  show ip bgp summary | include 10.0.0.2
  show ip bgp neighbors 10.0.0.2 | include BGP state

**PREVENTION**
  - Configure BFD for faster failure detection
  - Set up BGP neighbor fall-over route-map
  - Enable logging buffered for audit trail
```

---

## Supported problem types

| You say...                        | Auto-detects as | Commands run          |
|-----------------------------------|-----------------|-----------------------|
| "BGP neighbor is down"            | BGP             | bgp summary, neighbors, routes, logs |
| "OSPF adjacency dropped"          | OSPF            | ospf neighbors, interfaces, routes    |
| "Interface keeps flapping"        | Interface       | interface counters, errors, logs      |
| "Can't ping 10.x.x.x"            | Connectivity    | ip route, arp, cdp neighbors          |
| "CPU is at 95%"                   | CPU             | processes cpu, memory, version        |
| "VPN tunnel dropping"             | VPN             | crypto isakmp sa, ipsec sa, session   |

---

## Requirements

- Python 3.8+
- SSH access to your Cisco device
- Free Anthropic API key → [console.anthropic.com](https://console.anthropic.com)

---

## Installation

```bash
git clone https://github.com/dhrumil1914/ai-network-troubleshooter.git
cd ai-network-troubleshooter
pip install -r requirements.txt
```

---

## Setup

**Step 1** — Get your free Anthropic API key at [console.anthropic.com](https://console.anthropic.com)

**Step 2** — Set it as an environment variable:

```bash
# Windows
set ANTHROPIC_API_KEY=sk-ant-your-key-here

# Mac/Linux
export ANTHROPIC_API_KEY=sk-ant-your-key-here
```

**Step 3** — Edit the `DEVICE` block in `ai_troubleshooter.py`:

```python
DEVICE = {
    "host":     "192.168.1.1",
    "username": "admin",
    "password": "your_password",
    "name":     "Core-Router-01",
}
```

**Step 4** — Run it:

```bash
python ai_troubleshooter.py
```

---

## Output

Every troubleshooting session is saved to the `reports/` folder as a timestamped `.txt` file containing the full diagnostic data + AI analysis. Great for change management records and post-incident reviews.

---

## Tech stack

| Component | Technology |
|-----------|-----------|
| AI Engine | Claude claude-sonnet-4-6 (Anthropic) |
| Device SSH | Netmiko |
| Language | Python 3 |
| Output | Terminal + timestamped report files |

---

## Why this matters

In 2026, companies are prioritizing network engineers who can work with AI-assisted monitoring and automation tools. This project demonstrates exactly that intersection — combining traditional network engineering (Cisco CLI, SSH, routing protocols) with modern AI tooling.

Skills demonstrated:
- Python network automation (Netmiko)
- AI/LLM API integration (Anthropic Claude)
- Problem classification and intelligent command selection
- Structured diagnostic reporting

---

## Author

**Dhrumil Patel** — Network Engineer  
[LinkedIn](https://linkedin.com/in/YOUR_PROFILE) | [GitHub](https://github.com/dhrumil1914)

---

## Roadmap

- [ ] Slack/Teams alerting integration
- [ ] Multi-device troubleshooting in parallel
- [ ] Web dashboard (Flask) for non-CLI users
- [ ] Support for Palo Alto and Juniper devices
- [ ] Scheduled health checks with AI summary emails
