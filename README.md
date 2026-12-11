# Advanced WiFi Security Testing Suite

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8%2B-blue?style=flat&logo=python" alt="Python" />
  <img src="https://img.shields.io/badge/License-MIT-green?style=flat" alt="License" />
  <img src="https://img.shields.io/badge/Version-1.0-orange?style=flat" alt="Version" />
  <img src="https://img.shields.io/badge/Platform-Linux%20%7C%20Windows-lightgrey?style=flat" alt="Platform" />
</p>

<p align="center">
  <em>A Tkinter front end that drives the standard Linux wireless assessment toolchain &mdash; for lab and authorized-testing use only.</em>
</p>

---

## ⚠️ Legal Notice &mdash; Read This First

This project is published **strictly for education and for authorized security testing**.

- Use it **only** on wireless networks **you own** or for which you hold **explicit written authorization** from the network owner.
- Deauthentication, evil-twin, WPS and handshake-cracking techniques are **disruptive**. Running them against networks you do not control is a criminal offence in most jurisdictions, including under the Computer Misuse Act (UK), the Computer Fraud and Abuse Act (US), and PECA 2016 (Pakistan).
- Interfering with radio communications may also breach telecommunications regulations (e.g. FCC rules in the US, Ofcom rules in the UK) independently of computer-misuse law.
- Capturing other people's wireless traffic can constitute unlawful interception even where the network is open.
- The author accepts **no liability** for misuse, damage, service disruption or legal consequences. You are solely responsible for your actions.

If you want to practise, build an isolated lab: a router you own, a dedicated adapter, and a client device. Never use public, corporate, or neighbour networks as a test target.

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [The Interface](#the-interface)
- [Configuration](#configuration)
- [External Tooling](#external-tooling)
- [Platform Support](#platform-support)
- [Project Structure](#project-structure)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)
- [Responsible Disclosure](#responsible-disclosure)
- [License](#license)

---

## Overview

This suite is a **GUI orchestrator**, not a from-scratch implementation of wireless attacks. It wraps the tools that wireless assessors already use &mdash; `aircrack-ng`, `airodump-ng`, `aireplay-ng`, `hostapd`, `dnsmasq`, `mdk4`, `reaver`, `pixiewps`, `hcxdumptool`, `hashcat` &mdash; behind a single Tkinter window, adds scan-result bookkeeping, wordlist management, configuration persistence and a live log.

That design has two consequences worth stating plainly:

1. **The heavy lifting is done by those binaries.** If a tool is missing, the corresponding feature is unavailable. The *Tools* tab runs a capability check and tells you what is missing.
2. **What actually works depends on your platform.** Monitor mode, deauthentication and evil-twin attacks are Linux-only here. On Windows the suite can enumerate nearby networks through `netsh wlan show networks`, but it cannot put an adapter into monitor mode.

---

## Features

### Network discovery
- Interface enumeration and monitor-mode capability detection
- Live scanning with per-network BSSID, ESSID, channel, encryption, signal and client count
- Vendor lookup derived from the BSSID OUI
- Channel and encryption filtering
- CSV/text scan output

### Packet capture and analysis
- Capture via `scapy` (and `airodump-ng` on Linux) into `.pcap` / `.pcapng`
- EAPOL / handshake inspection and extraction
- PMKID capture support through `hcxdumptool`
- Protocol decoding for WPA/WPA2/WPA3 and WPS frames

### Attack tooling (Linux only)
- **Deauthentication** via `aireplay-ng`, falling back to `mdk4`
- **Evil twin** access point via `hostapd` + `dnsmasq`
- **WPS** assessment via `reaver` and `pixiewps`
- **PMKID** collection via `hcxdumptool`

### Cracking
- Dictionary attack through `aircrack-ng -w <wordlist>`
- `hashcat` mode (`-m 2500` for legacy `.hccapx`, plus mask attacks)
- Wordlist manager with favourites and custom lists
- Progress reporting and result history

### Usability
- Six-tab UI with dark theme, live log pane and status bar
- Persistent configuration (`wifi_cracker_config.json`) with export/import
- Session statistics (networks scanned, attacks performed)
- Requirements check on startup with an actionable warning

---

## Architecture

```
                      ┌───────────────────────────────┐
                      │            main.py            │
                      │  WiFiCrackingSuite (Tkinter)  │
                      │  tabs: Network · Attack ·     │
                      │  Crack · Monitor · Tools ·    │
                      │  Settings                     │
                      └───────┬───────────────────────┘
                              │
   ┌──────────────┬───────────┼────────────┬────────────────┐
   │              │           │            │                │
┌──▼───────────┐ ┌▼─────────┐ ┌▼─────────┐ ┌▼─────────────┐ ┌▼──────────────┐
│network_      │ │packet_   │ │password_ │ │attack_       │ │config_        │
│scanner.py    │ │analyzer  │ │cracker.py│ │tools.py      │ │manager.py     │
│              │ │.py       │ │          │ │              │ │               │
│airodump-ng   │ │scapy     │ │aircrack- │ │aireplay-ng   │ │JSON config    │
│netsh (Win)   │ │pcap I/O  │ │ng        │ │mdk4          │ │export/import  │
│iw/airmon-ng  │ │EAPOL     │ │hashcat   │ │hostapd+      │ │defaults       │
│              │ │PMKID     │ │wordlists │ │dnsmasq       │ │session stats  │
│              │ │          │ │          │ │reaver+pixiewps│ │              │
└──────────────┘ └──────────┘ └──────────┘ └──────────────┘ └───────────────┘
                              │
                    ┌─────────▼──────────┐
                    │  external binaries │
                    │  (see Tooling)     │
                    └────────────────────┘
```

| Module | Responsibility |
|:-------|:---------------|
| `main.py` | `WiFiCrackingSuite` — the whole Tkinter application, tab builders and event handlers |
| `network_scanner.py` | `NetworkScanner`, `NetworkInfo`, `WirelessInterface` — discovery, monitor mode, vendor lookup |
| `packet_analyzer.py` | `PacketCapture`, `PacketAnalyzer` — scapy-based capture and frame decoding |
| `password_cracker.py` | `PasswordCracker`, `WordlistManager`, `CrackResult` — aircrack-ng/hashcat drivers |
| `attack_tools.py` | `AttackManager`, `DeauthAttack`, `EvilTwinAttack` — attack drivers and dry-run guards |
| `config_manager.py` | `ConfigManager` — defaults, persistence, export/import, session stats |

---

## Requirements

| Component | Requirement |
|:----------|:------------|
| Python | 3.8+ (`tkinter` required, bundled with the python.org installers) |
| Python packages | `scapy>=2.4.5`, `psutil>=5.8.0` |
| OS | Linux (full feature set) or Windows (scanning only) |
| Hardware | A wireless adapter; monitor-mode support is required for capture and attacks on Linux |
| Privileges | `root`/Administrator for monitor mode, capture and injection |
| External binaries | See [External Tooling](#external-tooling) |

`tkinter` is not a pip package. On Debian/Ubuntu install it with `sudo apt install python3-tk`.

---

## Installation

```bash
git clone https://github.com/alizafarbati/wifi-cracking-Suite.git
cd wifi-cracking-Suite

python3 -m venv .venv
source .venv/bin/activate        # Windows: .\.venv\Scripts\Activate.ps1

pip install -r requirements.txt  # scapy, psutil
```

Install the Python package itself to get the `wifi-cracker` command:

```bash
pip install -e .
```

Install the external toolchain (Debian/Ubuntu example):

```bash
sudo apt update
sudo apt install -y aircrack-ng hostapd dnsmasq mdk4 reaver pixiewps hcxdumptool hashcat
```

Verify what the suite can see:

```bash
python main.py     # then open the "Tools" tab for the capability matrix
```

---

## Quick Start

```bash
# Linux — monitor mode, capture, attacks and cracking all need root
sudo -E python main.py

# Windows — scanning and viewing only
python main.py
```

1. **Network Discovery** &mdash; pick an interface, optionally enable monitor mode, press *Start Scan*. Detected networks appear in the table.
2. **Attack Tools** &mdash; select a target BSSID/ESSID from the scan results, choose an attack, and review the dry-run output before executing.
3. **Password Cracking** &mdash; point the cracker at a captured `.cap`/`.pcapng` and a wordlist; choose `aircrack-ng` or `hashcat`.
4. **Monitor** &mdash; watch the live log and packet counters.
5. **Tools** &mdash; confirm which external binaries are installed.
6. **Settings** &mdash; set the default interface, timeouts, output format and wordlist paths.

---

## The Interface

| Tab | What it does |
|:----|:-------------|
| **Network Discovery** | Interface selection, monitor-mode toggle, live scan table, filters, export |
| **Attack Tools** | Deauth, evil twin, WPS and PMKID drivers with parameter forms and dry-run preview |
| **Password Cracking** | Handshake selection, wordlist selection, method choice (`aircrack-ng` / `hashcat`), progress |
| **Monitor** | Real-time log stream, packet counters, capture status |
| **Tools** | Capability matrix for every external binary, path detection |
| **Settings** | Configuration editor with save/reset/export/import |

---

## Configuration

Settings persist to `wifi_cracker_config.json` in the working directory (override by passing a different path to `ConfigManager`). Defaults include:

| Key | Default | Meaning |
|:----|:--------|:--------|
| `default_interface` | `""` | Interface to preselect |
| `auto_monitor_mode` | `true` | Try to enable monitor mode automatically |
| `monitor_interface_suffix` | `"mon"` | Suffix appended by `airmon-ng` |
| `scan_timeout` | `30` | Scan duration in seconds |
| `scan_channels` | `[]` | Channel list to hop (empty = all) |
| `scan_output_format` | `"csv"` | Export format for scan results |

The config file is **git-ignored** because it can contain local interface names, wordlist paths and recent-network history.

```python
from config_manager import ConfigManager

cfg = ConfigManager("wifi_cracker_config.json")
cfg.set("scan_timeout", 60)
cfg.save_config()
cfg.export_config("profile.json")   # portable copy
```

---

## External Tooling

| Binary | Used for | Tab |
|:-------|:---------|:----|
| `aircrack-ng` | Dictionary cracking of captured handshakes | Password Cracking |
| `airodump-ng` | Live scanning and capture on Linux | Network Discovery, Monitor |
| `aireplay-ng` | Deauthentication / injection | Attack Tools |
| `airmon-ng` | Monitor-mode management | Network Discovery |
| `iw` | Monitor-mode fallback | Network Discovery |
| `mdk4` | Deauth fallback | Attack Tools |
| `hostapd` | Evil-twin access point | Attack Tools |
| `dnsmasq` | DHCP/DNS for the evil twin | Attack Tools |
| `reaver` | WPS PIN assessment | Attack Tools |
| `pixiewps` | Offline WPS Pixie-Dust | Attack Tools |
| `hcxdumptool` | PMKID capture | Attack Tools |
| `hashcat` | GPU-accelerated cracking | Password Cracking |

The suite checks these with `which` and disables features it cannot reach. On Windows, `which` and the Linux tools are absent, so the attack tabs report unavailable &mdash; expected behaviour, not a bug.

---

## Platform Support

| Capability | Linux | Windows |
|:-----------|:-----:|:-------:|
| Interface enumeration | ✅ | ✅ (`netsh wlan show interfaces`) |
| Network scanning | ✅ `airodump-ng` | ✅ `netsh wlan show networks` |
| Monitor mode | ✅ `airmon-ng` / `iw` | ❌ |
| Packet capture | ✅ | ⚠️ `scapy` only, no monitor mode |
| Deauth / evil twin / WPS / PMKID | ✅ | ❌ |
| Cracking (aircrack-ng, hashcat) | ✅ | ✅ if the binaries are on `PATH` |

Windows driver stacks generally do not expose monitor mode or raw 802.11 injection. Use a Linux host (or a Linux VM with a USB adapter passed through) for the attack features.

---

## Project Structure

```
wifi-cracking-Suite/
├── main.py               # Tkinter application (entry point, `wifi-cracker`)
├── network_scanner.py    # Discovery, monitor mode, vendor lookup
├── packet_analyzer.py    # scapy capture + frame analysis
├── password_cracker.py   # aircrack-ng / hashcat drivers, wordlist manager
├── attack_tools.py       # Deauth, evil twin, WPS, PMKID drivers
├── config_manager.py     # JSON config, export/import, session stats
├── requirements.txt      # scapy, psutil
├── setup.py              # Packaging + console script
├── tests/test_smoke.py   # 17 side-effect-free unit tests
├── LICENSE               # MIT
└── SECURITY.md           # Disclosure policy
```

---

## Testing

The test suite never touches a wireless adapter, never shells out to the external binaries, and never opens a GUI window:

```bash
pip install -e ".[dev]"
pytest tests -q
```

Covered: module imports, the `NetworkInfo` / `CrackResult` / `AttackResult` models, configuration defaults + save/reload + export/import + reset, capability-check shape, and clean initial state for the scanner, cracker, wordlist manager and capture objects.

Anything requiring real hardware (monitor mode, injection, handshake capture) is intentionally outside the automated suite.

---

## Troubleshooting

| Symptom | Cause | Fix |
|:--------|:------|:----|
| `ModuleNotFoundError: No module named 'tkinter'` | `tkinter` not installed | `sudo apt install python3-tk` (Debian/Ubuntu) |
| Tools tab shows everything missing | Linux binaries absent, or you are on Windows | Install `aircrack-ng` etc.; expect this on Windows |
| Scan returns no networks | Interface down, not in monitor mode, or no root | `sudo airmon-ng start wlan0`, rerun with `sudo -E` |
| Deauth does nothing | Adapter/driver does not support injection | Use a supported adapter (Atheros/Ralink/Alfa) |
| `Permission denied` opening the adapter | Not running as root | `sudo -E python main.py` |
| hashcat immediately exits | Wrong hash mode or missing `.hccapx` | Convert with `aircrack-ng file.cap -J out` (mode 2500) or use `22000` for `.hc22000` |
| Config changes not saved | Wrong working directory | Pass an explicit path to `ConfigManager` |
| GUI freezes during a scan | Long-running operation on the UI thread | Known limitation; keep scan durations short |

---

## Responsible Disclosure

If you find a vulnerability **in this software**, please report it privately per [SECURITY.md](SECURITY.md) rather than opening a public issue.

If you find a vulnerability in a **wireless network or device you are authorized to test**, follow the vendor's disclosure policy. Do not publish exploit details for third-party hardware without coordination.

---

## License

MIT &mdash; see [LICENSE](LICENSE).

---

<p align="center"><em>Learn on your own network. Test only with permission.</em></p>
