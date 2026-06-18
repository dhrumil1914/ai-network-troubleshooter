#!/usr/bin/env python3
"""
AI-Powered Network Troubleshooter
-----------------------------------
Describe any network problem in plain English.
The script collects real diagnostic data from your Cisco device,
then sends it to Claude AI for analysis and a fix recommendation.

Author  : Dhrumil Patel
GitHub  : github.com/dhrumil1914
Version : 1.0.0

Requirements:
    pip install anthropic netmiko
    Set environment variable: ANTHROPIC_API_KEY=your_key_here
"""

import os
import sys
from datetime import datetime
from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoTimeoutException, NetmikoAuthenticationException
import anthropic


# ─────────────────────────────────────────────
#  DEVICE CONFIG — edit before running
# ─────────────────────────────────────────────
DEVICE = {
    "host":        "192.168.1.1",       # your device IP
    "username":    "admin",
    "password":    "cisco123",
    "device_type": "cisco_ios",
    "name":        "Core-Router-01",
}

# ─────────────────────────────────────────────
#  DIAGNOSTIC COMMAND SETS
#  Based on the problem type, we run relevant commands
# ─────────────────────────────────────────────
COMMAND_SETS = {
    "bgp": [
        "show ip bgp summary",
        "show ip bgp neighbors | include BGP|state|prefix",
        "show ip route bgp | head 20",
        "show logging | include BGP | tail 20",
    ],
    "ospf": [
        "show ip ospf neighbor",
        "show ip ospf interface brief",
        "show ip route ospf | head 20",
        "show logging | include OSPF | tail 20",
    ],
    "interface": [
        "show interfaces | include line|error|rate",
        "show interfaces counters errors",
        "show ip interface brief",
        "show logging | include LINK | tail 20",
    ],
    "connectivity": [
        "show ip route",
        "show ip arp",
        "show ip interface brief",
        "show cdp neighbors",
    ],
    "cpu": [
        "show processes cpu sorted | head 20",
        "show processes memory sorted | head 20",
        "show version | include uptime|memory",
        "show logging | tail 20",
    ],
    "vpn": [
        "show crypto isakmp sa",
        "show crypto ipsec sa | include local|remote|pkts",
        "show crypto session",
        "show logging | include CRYPTO|IKE | tail 20",
    ],
    "general": [
        "show version | include uptime|IOS|memory",
        "show ip interface brief",
        "show processes cpu | include CPU utilization",
        "show logging | tail 30",
    ],
}

# Keywords to auto-detect problem type from user input
KEYWORD_MAP = {
    "bgp":         ["bgp", "border gateway", "as path", "peer", "neighbor", "route advertisement"],
    "ospf":        ["ospf", "open shortest", "adjacency", "lsa", "area"],
    "interface":   ["interface", "port", "link", "down", "flap", "error", "crc", "gi", "fa", "eth"],
    "connectivity":["ping", "reach", "unreachable", "route", "traffic", "forward", "packet loss"],
    "cpu":         ["cpu", "high utilization", "slow", "memory", "process", "hang"],
    "vpn":         ["vpn", "ipsec", "tunnel", "isakmp", "crypto", "ikev"],
}


def detect_problem_type(problem_description: str) -> str:
    """Detect the type of problem from user's description."""
    desc_lower = problem_description.lower()
    for problem_type, keywords in KEYWORD_MAP.items():
        if any(kw in desc_lower for kw in keywords):
            return problem_type
    return "general"


def collect_diagnostics(device: dict, problem_type: str) -> dict:
    """SSH into device and collect diagnostic data."""
    commands = COMMAND_SETS[problem_type]
    results = {}

    print(f"\n  [~] Connecting to {device['name']} ({device['host']})...", end=" ")

    try:
        conn = ConnectHandler(
            host=device["host"],
            username=device["username"],
            password=device["password"],
            device_type=device["device_type"],
            timeout=15,
        )
        print("✓ Connected")
        print(f"  [~] Running {len(commands)} diagnostic commands...")

        for cmd in commands:
            try:
                output = conn.send_command(cmd, read_timeout=15)
                results[cmd] = output.strip() if output.strip() else "No output"
                print(f"      ✓ {cmd}")
            except Exception as e:
                results[cmd] = f"Command failed: {e}"
                print(f"      ✗ {cmd}")

        conn.disconnect()

    except NetmikoAuthenticationException:
        print("✗ Auth failed")
        results["error"] = "SSH authentication failed — check username/password in DEVICE config"
    except NetmikoTimeoutException:
        print("✗ Timeout")
        results["error"] = "SSH connection timed out — check IP and SSH is enabled on device"
    except Exception as e:
        print(f"✗ Error: {e}")
        results["error"] = str(e)

    return results


def ask_claude(problem_description: str, device_name: str, problem_type: str, diagnostics: dict) -> str:
    """Send diagnostic data to Claude AI and get troubleshooting analysis."""

    # Format diagnostics into readable text
    diag_text = ""
    for cmd, output in diagnostics.items():
        diag_text += f"\n### Command: {cmd}\n```\n{output}\n```\n"

    prompt = f"""You are a senior network engineer with 15+ years of experience in Cisco IOS/IOS-XE environments.

A network engineer is reporting the following problem:
**Problem:** {problem_description}

**Device:** {device_name}
**Problem Category Detected:** {problem_type.upper()}
**Time of Analysis:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Here is the live diagnostic data collected from the device:
{diag_text}

Please provide:

1. **ROOT CAUSE ANALYSIS** — What is most likely causing this issue based on the data?

2. **SEVERITY** — Rate the severity: Critical / High / Medium / Low and explain why.

3. **IMMEDIATE FIX** — Provide the exact Cisco CLI commands to resolve this issue right now.

4. **VERIFICATION STEPS** — Commands to confirm the issue is resolved after applying the fix.

5. **PREVENTION** — What can be done to prevent this from happening again?

Be specific. Use exact Cisco CLI command syntax. If the diagnostic data looks normal, say so clearly and suggest what else to check.
"""

    print("\n  [~] Sending diagnostics to Claude AI...", end=" ")

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return "ERROR: ANTHROPIC_API_KEY environment variable not set.\nGet your free API key at: https://console.anthropic.com"

    try:
        client = anthropic.Anthropic(api_key=api_key)
        message = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=2000,
            messages=[{"role": "user", "content": prompt}]
        )
        print("✓ Analysis complete")
        return message.content[0].text

    except Exception as e:
        return f"Claude API error: {e}"


def save_report(problem: str, problem_type: str, diagnostics: dict, analysis: str):
    """Save full report to a text file."""
    os.makedirs("reports", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"reports/troubleshoot_{problem_type}_{timestamp}.txt"

    with open(filename, "w") as f:
        f.write("=" * 70 + "\n")
        f.write("AI NETWORK TROUBLESHOOTING REPORT\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Device: {DEVICE['name']} ({DEVICE['host']})\n")
        f.write(f"Problem: {problem}\n")
        f.write(f"Category: {problem_type.upper()}\n")
        f.write("=" * 70 + "\n\n")

        f.write("DIAGNOSTIC DATA COLLECTED\n")
        f.write("-" * 40 + "\n")
        for cmd, output in diagnostics.items():
            f.write(f"\n[Command]: {cmd}\n{output}\n")

        f.write("\n" + "=" * 70 + "\n")
        f.write("AI ANALYSIS & RECOMMENDATIONS\n")
        f.write("-" * 40 + "\n")
        f.write(analysis)

    return filename


def print_banner():
    print("""
╔══════════════════════════════════════════════════════════════╗
║         AI-Powered Network Troubleshooter                    ║
║         Cisco IOS/IOS-XE  ×  Claude AI                      ║
║         by Dhrumil Patel  |  github.com/dhrumil1914          ║
╚══════════════════════════════════════════════════════════════╝
""")


def main():
    print_banner()

    # ── Get problem description from user ──
    print("Describe your network problem in plain English.")
    print("Examples:")
    print("  - BGP neighbor is down with AS 65001")
    print("  - GigabitEthernet0/1 keeps flapping")
    print("  - Cannot ping 10.10.10.5 from this router")
    print("  - CPU utilization is at 95%")
    print("  - IPsec VPN tunnel to branch office is dropping\n")

    problem = input("Your problem: ").strip()
    if not problem:
        print("No problem entered. Exiting.")
        sys.exit(1)

    # ── Auto-detect problem type ──
    problem_type = detect_problem_type(problem)
    print(f"\n  [✓] Problem category detected: {problem_type.upper()}")
    print(f"  [✓] Will run {len(COMMAND_SETS[problem_type])} targeted diagnostic commands")

    # ── Collect diagnostics from device ──
    diagnostics = collect_diagnostics(DEVICE, problem_type)

    # ── Send to Claude AI for analysis ──
    analysis = ask_claude(problem, DEVICE["name"], problem_type, diagnostics)

    # ── Print analysis ──
    print("\n" + "═" * 70)
    print("  AI ANALYSIS & RECOMMENDATIONS")
    print("═" * 70)
    print(analysis)

    # ── Save report ──
    report_file = save_report(problem, problem_type, diagnostics, analysis)
    print(f"\n{'═' * 70}")
    print(f"  [✓] Full report saved → {report_file}")
    print(f"{'═' * 70}\n")


if __name__ == "__main__":
    main()
