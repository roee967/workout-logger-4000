# Ubuntu Server Idle Wi-Fi Disconnect (`rtw_8822ce`) — Diagnosis & Fix

## Problem Summary
* **Symptom:** An Ubuntu server running on an old laptop stayed awake (lid sleep already disabled), but lost all network connectivity after ~12 hours of inactivity.
* **Behavior:** Incoming pings returned `Destination Host Unreachable`, and a recurring 5-minute `systemd-networkd` restart script failed to restore connectivity.

---

## Diagnostic Checks & Findings

| Check / Command | Finding | Conclusion |
| :--- | :--- | :--- |
| **Network logs (`journalctl`)** | `systemd-networkd` restarted every 5 minutes via a recurring script without restoring access. | Problem is below the network service layer. |
| **Hardware & driver (`lspci -nnk`)** | PCIe wireless adapter using kernel driver `rtw_8822ce` (Realtek RTL8822CE). | Known Linux driver bug causing silent firmware sleep when idle. |
| **Kernel logs (`dmesg`)** | No errors or link-down messages recorded during disconnects. | Firmware hangs silently without crashing the kernel. |
| **Interface & IP state (`ip a`)** | Interface state remained `UP` and retained the same IPv4 address. | OS believed the connection was active while the radio stopped responding. |
| **Wi-Fi radio link (`iw dev`)** | `tx` packet counter kept rising while `rx` counter remained completely frozen. | Wi-Fi receiver (`rx`) went into deep sleep and stopped hearing incoming packets. |
| **Supplicant logs (`wpa_supplicant`)** | No authentication changes since last boot. | Not an authentication or WPA handshake failure. |
| **Kernel power policies** | `/sys/module/pcie_aspm/parameters/policy` = `[default]`<br>`/sys/module/usbcore/parameters/autosuspend` = `2` | System-level PCIe and USB power-saving active. |
| **Driver parameters (`rtw88`)** | `disable_lps_deep=N` and `disable_aspm=N` under `/sys/module/rtw88_core` and `rtw88_pci`. | **Root Cause:** Driver enabled Leisure Power Save (LPS) deep sleep and PCIe ASPM by default. |

---

## Changes Applied

1. **Disabled `rtw88` Deep Sleep and PCIe ASPM**
   Created `/etc/modprobe.d/rtw88.conf` with the following module options:
   ```ini
   options rtw88_core disable_lps_deep=y
   options rtw88_pci disable_aspm=y
   ```
   * `disable_lps_deep=y`: Prevents the Realtek Wi-Fi radio receiver (`rx`) from entering firmware deep sleep when idle.
   * `disable_aspm=y`: Prevents the motherboard from putting the Wi-Fi card's PCIe link into low-power sleep states.
   * *(Note: `disable_msi` was intentionally left untouched as it relates to interrupt handling, not idle sleep.)*

2. **Updated Boot Image (`initramfs`)**
   ```bash
   sudo update-initramfs -u
   ```

3. **Cleaned Up Legacy Workaround**
   * Located and removed/disabled the ineffective 5-minute `systemd-networkd` restart job (checked via `systemctl list-timers --all`, `crontab -l`, and `/etc/cron*`).

4. **Rebooted & Verified**
   * Rebooted the server (`sudo reboot`) and confirmed both parameters flipped to `Y`:
     ```bash
     grep . /sys/module/rtw88_core/parameters/disable_lps_deep /sys/module/rtw88_pci/parameters/disable_aspm
     ```
     Output:
     ```text
     /sys/module/rtw88_core/parameters/disable_lps_deep:Y
     /sys/module/rtw88_pci/parameters/disable_aspm:Y
     ```
