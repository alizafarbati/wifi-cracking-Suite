"""Smoke tests for the WiFi Cracking Suite.

These tests are deliberately side-effect free: they never touch a wireless
adapter, never shell out to aircrack-ng/hashcat, and never open a GUI window.
They verify that every non-GUI module imports, that the data models behave, and
that configuration round-trips correctly. Anything that would require real
hardware or external tooling is out of scope for a unit test run.

Legal note: the suite itself is for authorized wireless security testing only.
Running the tests below is harmless -- they exercise pure Python code paths.
"""

import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import attack_tools  # noqa: E402
import config_manager  # noqa: E402
import network_scanner  # noqa: E402
import packet_analyzer  # noqa: E402
import password_cracker  # noqa: E402


# ---------------------------------------------------------------------------
# Import / wiring
# ---------------------------------------------------------------------------

def test_all_non_gui_modules_import():
    """Every module except the tkinter GUI must import cleanly."""
    for module in (attack_tools, config_manager, network_scanner,
                   packet_analyzer, password_cracker):
        assert module.__name__


def test_main_module_defines_entrypoint():
    """setup.py exposes wifi-cracker=main:main, so main() must exist.

    Importing main.py would create a Tk root, so the source is inspected instead.
    """
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(root, "main.py"), encoding="utf-8") as fh:
        source = fh.read()
    assert "\ndef main():" in source
    assert "if __name__ == \"__main__\":" in source
    # Guards against the duplicated run()/main() blocks that once shipped here.
    assert source.count("    def run(self):") == 1


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

def test_network_info_defaults_and_vendor_lookup():
    info = network_scanner.NetworkInfo(
        bssid="00:11:22:33:44:55", essid="TestNet", channel="6",
        encryption="WPA2", signal="-55", clients=2,
    )
    assert info.essid == "TestNet"
    assert info.channel == "6"
    assert info.encryption == "WPA2"
    assert info.clients == 2
    assert info.wps is False
    assert info.wps_locked is False
    assert info.first_seen <= info.last_seen


def test_network_info_empty_bssid_is_safe():
    info = network_scanner.NetworkInfo()
    assert info.bssid == ""
    assert isinstance(info.vendor, str)


def test_crack_result_to_dict_roundtrip():
    result = password_cracker.CrackResult(
        bssid="AA:BB:CC:DD:EE:FF", essid="Net", password="secret",
        method="aircrack-ng", time_taken=1.5, found=True,
    )
    data = result.to_dict()
    assert data["bssid"] == "AA:BB:CC:DD:EE:FF"
    assert data["password"] == "secret"
    assert data["found"] is True
    json.dumps(data)  # must be serialisable


def test_attack_result_records_log_entries():
    result = attack_tools.AttackResult(
        attack_type="deauth",
        target_bssid="AA:BB:CC:DD:EE:FF",
        target_essid="LabNet",
        success=False,
        details="dry run",
    )
    assert result.success is False
    assert result.details == "dry run"
    assert result.log_entries == []

    result.add_log_entry("planning deauth")
    assert len(result.log_entries) == 1
    assert "planning deauth" in result.log_entries[0]

    data = result.to_dict()
    assert data["attack_type"] == "deauth"
    assert data["target_essid"] == "LabNet"
    json.dumps(data)  # must be serialisable


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

def test_config_manager_defaults(tmp_path):
    cfg = config_manager.ConfigManager(str(tmp_path / "cfg.json"))
    assert cfg.get("scan_timeout") == 30
    assert cfg.get("auto_monitor_mode") is True
    assert cfg.get("default_interface") == ""
    # Unknown keys fall back to the supplied default only.
    assert cfg.get("does_not_exist", "fallback") == "fallback"


def test_config_manager_set_persist_reload(tmp_path):
    path = str(tmp_path / "cfg.json")
    cfg = config_manager.ConfigManager(path)
    assert cfg.set("scan_timeout", 99) is True
    assert cfg.save_config() is True
    assert os.path.exists(path)

    reloaded = config_manager.ConfigManager(path)
    assert reloaded.get("scan_timeout") == 99


def test_config_manager_export_import(tmp_path):
    cfg = config_manager.ConfigManager(str(tmp_path / "cfg.json"))
    cfg.set("scan_timeout", 45)
    exported = str(tmp_path / "export.json")
    assert cfg.export_config(exported) is True

    imported = config_manager.ConfigManager(str(tmp_path / "other.json"))
    assert imported.import_config(exported) is True
    assert imported.get("scan_timeout") == 45


def test_config_manager_reset_restores_defaults(tmp_path):
    cfg = config_manager.ConfigManager(str(tmp_path / "cfg.json"))
    cfg.set("scan_timeout", 5)
    assert cfg.reset_to_defaults() is True
    assert cfg.get("scan_timeout") == 30


def test_config_manager_session_stats(tmp_path):
    cfg = config_manager.ConfigManager(str(tmp_path / "cfg.json"))
    cfg.update_session_stats(networks_scanned=3, attacks_performed=1)
    stats = cfg.get_session_stats()
    assert isinstance(stats, dict)


# ---------------------------------------------------------------------------
# Capability detection (read-only, no hardware use)
# ---------------------------------------------------------------------------

def test_check_attack_capabilities_shape():
    caps = attack_tools.check_attack_capabilities()
    expected = {
        "aircrack_ng", "aireplay_ng", "hostapd", "dnsmasq",
        "reaver", "pixiewps", "hcxdumptool", "mdk4", "hashcat",
    }
    assert expected.issubset(set(caps))
    assert all(isinstance(v, bool) for v in caps.values())


def test_scanner_starts_clean():
    scanner = network_scanner.NetworkScanner()
    assert scanner.networks == {}
    assert scanner.scanning is False


def test_cracker_starts_clean():
    cracker = password_cracker.PasswordCracker()
    assert cracker.cracking is False
    assert cracker.results == []


def test_wordlist_manager_load_missing_file():
    manager = password_cracker.WordlistManager()
    assert manager.load_wordlist("definitely-not-a-real-wordlist.txt") is False


def test_wordlist_manager_load_real_file(tmp_path):
    wordlist = tmp_path / "words.txt"
    wordlist.write_text("password\n123456\nletmein\n", encoding="utf-8")
    manager = password_cracker.WordlistManager()
    assert manager.load_wordlist(str(wordlist), name="test") is True
    assert "test" in manager.wordlists


def test_packet_capture_starts_clean():
    capture = packet_analyzer.PacketCapture()
    assert capture.capturing is False
    assert capture.packets_captured == 0
