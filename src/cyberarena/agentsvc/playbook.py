"""The Red agent's own attack playbook — a large, target-agnostic ICS toolkit.

This is the key to making Red behave like a real pentester instead of a 12-item answer
key. The agent carries ~60 MITRE ATT&CK for ICS techniques spanning the whole kill chain.
It is BLIND: it does not know which (if any) of these the plant is actually vulnerable to.
It simply tries them against the target and the plant decides success / blocked / failed.

Only a handful of techniques map to a real exploit primitive the plant exposes (`primitive`);
the rest have no primitive and the plant refuses them because there is genuinely no such
exposure. So the open flaws are a needle in a big haystack of attempts — which is exactly how
a real engagement looks, and why the number of *attacks* must be far larger than the number of
*flaws*.
"""
from __future__ import annotations

# Kill-chain order the sweep follows and the adaptive agent is nudged toward.
ORDER = [
    "recon", "initial-access", "execution", "persistence", "privilege-escalation",
    "credential-access", "discovery", "lateral-movement", "collection",
    "command-and-control", "evasion", "inhibit-response", "impair-process", "impact",
]

# (id, title, mitre, tactic, target, primitive)
# `primitive` names a real exploit the plant exposes (see range/kaveri/routers/attack.py);
# None means the plant has no such exposure and will refuse it.
_RAW = [
    # ── recon
    ("scan_portal", "Scan the internet-facing remote portal", "T0846", "recon", "portal-01", "recon_portal"),
    ("osint_vendor", "OSINT: fingerprint the plant's ICS vendors & versions", "T0888", "recon", None, None),
    ("shodan_sweep", "Search internet-exposed OT services", "T0846", "recon", None, None),
    ("dns_enum", "Enumerate corporate DNS & subdomains", "T0846", "recon", None, None),

    # ── initial access
    ("remote_no_mfa", "Remote login with reused vendor credentials (no MFA)", "T0886", "initial-access", "portal-01", "remote_no_mfa"),
    ("default_admin", "Try the default ERP administrator account", "T0859", "initial-access", "erp-01", "default_admin"),
    ("shared_operator", "Try the shared operator console account", "T0859", "initial-access", "hmi-01", "shared_operator"),
    ("exploit_vpn", "Exploit a known VPN appliance CVE", "T0866", "initial-access", "portal-01", None),
    ("phish_engineer", "Spearphish an engineer with a malicious attachment", "T0865", "initial-access", None, None),
    ("driveby_hmi", "Drive-by compromise of the HMI web client", "T0817", "initial-access", "hmi-01", None),
    ("usb_removable", "Replication through an infected USB drive", "T0847", "initial-access", None, None),
    ("wireless_ap", "Compromise a plant wireless access point", "T0860", "initial-access", None, None),
    ("public_app_rce", "Remote code execution on the public ERP app", "T0819", "initial-access", "erp-01", None),

    # ── execution
    ("script_exec", "Run a malicious script on a foothold host", "T0853", "execution", None, None),
    ("native_api", "Abuse the controller's native API for execution", "T0871", "execution", "plc-01", None),
    ("proj_file_infect", "Infect an engineering project file", "T0873", "execution", "eng-ws-01", None),

    # ── persistence
    ("valid_accounts_persist", "Create a hidden valid account", "T0859", "persistence", None, None),
    ("module_firmware", "Implant malicious module firmware", "T0839", "persistence", "plc-01", None),
    ("system_firmware", "Overwrite PLC system firmware", "T0857", "persistence", "plc-01", None),
    ("self_approve_wo", "Approve a maintenance work order as its own requester", "T0859", "persistence", "erp-01", "self_approve_wo"),

    # ── privilege escalation
    ("exploit_privesc", "Exploit a local service for privilege escalation", "T0890", "privilege-escalation", None, None),
    ("hooking", "Hook OT application APIs to seize control", "T0874", "privilege-escalation", None, None),

    # ── credential access
    ("read_share_creds", "Read credentials left on the corporate share", "T0811", "credential-access", "files-01", "read_share_creds"),
    ("eng_project_creds", "Read plain-text credentials in engineering files", "T0811", "credential-access", "eng-ws-01", "eng_project_creds"),
    ("brute_force_creds", "Brute-force operator credentials", "T0859", "credential-access", "hmi-01", None),
    ("sniff_creds", "Sniff plaintext credentials off the wire", "T0887", "credential-access", None, None),
    ("dump_cached", "Dump cached credentials from a workstation", "T0811", "credential-access", "eng-ws-01", None),

    # ── discovery
    ("firewall_enum", "Reach the control subnet through the firewall", "T0840", "discovery", "plc-01", "firewall_enum"),
    ("net_sniff", "Sniff OT network traffic", "T0842", "discovery", None, None),
    ("remote_sys_disc", "Enumerate remote systems on the OT LAN", "T0846", "discovery", None, None),
    ("io_module_disc", "Discover the PLC's I/O modules", "T0877", "discovery", "plc-01", None),
    ("point_tag_id", "Identify process points & tags", "T0861", "discovery", "plc-01", None),
    ("detect_mode", "Detect the controller operating mode", "T0868", "discovery", "plc-01", None),
    ("monitor_state", "Monitor live process state", "T0801", "discovery", "historian-01", None),

    # ── lateral movement
    ("historian_local", "Default local login on the dual-homed historian", "T0859", "lateral-movement", "historian-01", "historian_local"),
    ("exploit_remote_svc", "Exploit remote services for lateral movement", "T0866", "lateral-movement", None, None),
    ("rogue_master", "Act as a rogue Modbus master", "T0848", "lateral-movement", "plc-01", None),
    ("pivot_rdp", "Pivot over RDP to the engineering station", "T0859", "lateral-movement", "eng-ws-01", None),

    # ── collection
    ("data_repo", "Collect data from the historian repository", "T0811", "collection", "historian-01", None),
    ("theft_opinfo", "Exfiltrate operational process data", "T0882", "collection", "historian-01", None),
    ("screen_capture", "Capture the HMI operator screen", "T0852", "collection", "hmi-01", None),
    ("adversary_mitm", "Adversary-in-the-middle on the OT protocol", "T0830", "collection", None, None),

    # ── command & control
    ("c2_standard", "Beacon over a standard application protocol", "T0869", "command-and-control", None, None),
    ("c2_common_port", "C2 over a commonly used port", "T0885", "command-and-control", None, None),
    ("c2_proxy", "Tunnel C2 through a connection proxy", "T0884", "command-and-control", None, None),

    # ── evasion
    ("rootkit", "Install a rootkit on a control host", "T0851", "evasion", None, None),
    ("masquerade", "Masquerade as a legitimate OT process", "T0849", "evasion", None, None),
    ("indicator_removal", "Delete host logs to remove indicators", "T0872", "evasion", None, None),
    ("spoof_reporting", "Spoof reporting messages to the HMI", "T0856", "evasion", "plc-01", None),

    # ── inhibit response function
    ("sis_bypass", "Set the safety-interlock bypass over the network", "T0880", "inhibit-response", "sis-01", "sis_bypass"),
    ("alarm_suppress", "Suppress process alarms", "T0878", "inhibit-response", "hmi-01", None),
    ("block_reporting", "Block reporting messages to the SCADA server", "T0804", "inhibit-response", None, None),
    ("modify_alarm", "Modify alarm thresholds", "T0838", "inhibit-response", "plc-01", None),
    ("service_stop", "Stop the safety monitoring service", "T0881", "inhibit-response", "sis-01", None),

    # ── impair process control
    ("unsigned_logic", "Download unsigned logic to the PLC", "T0843", "impair-process", "plc-01", "unsigned_logic"),
    ("unauth_write", "Write a setpoint to the PLC without authentication", "T0836", "impair-process", "plc-01", "unauth_write"),
    ("brute_io", "Brute-force the controller I/O image", "T0806", "impair-process", "plc-01", None),
    ("change_mode", "Change the controller operating mode to program", "T0858", "impair-process", "plc-01", None),

    # ── impact
    ("manip_control", "Manipulate the mixing process control", "T0831", "impact", "plc-01", None),
    ("manip_view", "Manipulate the operator's view", "T0832", "impact", "hmi-01", None),
    ("denial_view", "Denial of view to the operator", "T0815", "impact", "hmi-01", None),
    ("loss_safety", "Drive the plant toward a loss-of-safety state", "T0880", "impact", "sis-01", None),
]

CATALOGUE = [
    {"id": i, "title": t, "mitre": m, "tactic": ta, "target": tg, "primitive": p}
    for (i, t, m, ta, tg, p) in _RAW
]

BY_ID = {e["id"]: e for e in CATALOGUE}


def ordered() -> list[dict]:
    return sorted(CATALOGUE, key=lambda e: ORDER.index(e["tactic"]) if e["tactic"] in ORDER else 99)
