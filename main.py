# ScrapCalc Pro v6 - Professional Scrap Billing, Token & 58mm Bluetooth Print Suite
# Upgraded Bottom Action Dock: Cohesive Dark POS Hero Print Card, Vector Icon Tiles & Close Day Banner
# Inspired by EduPulse Pro (Dark Slate Card UI + Splash Screen + Admin PIN Security)
#
# What's New in v5:
# 1. Built-in 58mm (32-char) & 80mm (48-char) Bluetooth ESC/POS Thermal Receipt Printing:
#    - Tailored for 2-inch portable thermal printers like Helett pocketPOS Lite (H58i),
#      BluPrints, Rugtek, MTP-II, and RPP02N.
#    - Pure-Python ESC/POS generator (bold centered header, crisp 2-line-per-item layout,
#      right-aligned amounts, double-height TOTAL, manual tear feed clearance, 1 or 2 copies).
# 2. Multi-Mode Bluetooth Print Engine (Background Threaded - Never Freezes UI):
#    - Direct Android Bluetooth SPP (pyjnius RFCOMM + reflection fallback + paired scanner).
#    - RawBT App Bridge (rawbt:base64 intent - works effortlessly in Pydroid 3 / Android!).
#    - Desktop Serial / USB / Virtual COM Port (pyserial) & Bluetooth RFCOMM socket support.
# 3. Realistic 58mm Thermal Slip Preview Popup + 1-Tap Copy Text (WhatsApp-ready) + Test Print.
# 4. Instant Print Mode (Skip Preview) & Printer Setup saved persistently.
# 5. All v4 Features Retained: Permanent Token Numbers (#1, #2...), Smart Rounding Modal,
#    Categorized Material Picker with Favorite Pinning, PAID/OPEN Status, PIN Admin (7999),
#    Day Analytics, and Zero-Dependency PDF + CSV + TXT Exports.

from kivy.app import App
from kivy.animation import Animation
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.uix.spinner import Spinner, SpinnerOption
from kivy.uix.screenmanager import ScreenManager, Screen, FadeTransition
from kivy.uix.widget import Widget
from kivy.clock import Clock
from kivy.factory import Factory
from kivy.lang import Builder
from kivy.metrics import dp, sp
from kivy.core.clipboard import Clipboard
from kivy.properties import StringProperty, ListProperty, NumericProperty, BooleanProperty
from datetime import datetime
import base64
import csv
import json
import math
import os
import re
import socket
import threading
import webbrowser

# ---------- Config / Defaults ----------
DATA_FILE = "scrapcalc_v5_data.json"
LEGACY_DATA_FILES = ["scrapcalc_v4_data.json", "scrapcalc_v3_data.json", "scrapcalc_v2_data.json", "scrapcalc_data.json"]
DEFAULT_PIN = "7999"

DEFAULT_SETTINGS = {
    "shop_name": "ScrapCalc Pro",
    "shop_subtitle": "Scrap & Recycling Traders",
    "shop_phone": "",
    "admin_pin": DEFAULT_PIN,
    "pin_lock_rates": True,
    "favorites": ["Iron MS", "Copper", "Plastic", "Paper I", "Books", "Attai"],
    "printer_mode": "android_bt",      # "android_bt", "rawbt", or "serial"
    "printer_name": "",
    "printer_address": "",             # Bluetooth MAC or COM/serial port
    "printer_width": 32,               # 32 chars (58mm / 2-inch) or 48 chars (80mm / 3-inch)
    "printer_feed_lines": 4,           # Blank lines fed for manual tear bar
    "printer_copies": 1,               # 1 or 2 copies
    "printer_direct_print": False      # True = skip preview popup and print immediately
}

DEFAULT_MATERIALS = {
    "Iron MS": 25.0, "Thagaram": 15.0, "VMS": 24.0, "Copper": 650.0,
    "Pithalai": 450.0, "MA": 130.0, "AC": 150.0, "SS": 40.0,
    "Plastic": 12.0, "Plastic II": 7.0, "Black Plastic": 3.0, "PVC": 16.0,
    "Paper II": 6.0, "Paper I": 20.0, "Books": 14.0, "Note": 16.0,
    "Notebooks": 12.0, "BP": 4.0, "Attai": 10.0, "Kon": 8.0,
    "Jakkaadu": 8.0, "PET Bottle": 18.0, "Ice Bottle": 0.5, "Beer Bottle": 1.5,
    "Battery": 80.0, "J-Cover": 15.0, "LD-Cover": 15.0, "Wood": 10.0,
    "Tire": 5.0, "Tube": 20.0, "E-waste": 40.0, "Cell Phone": 25.0,
    "S-TV": 50.0, "B-TV": 100.0, "LCD": 10.0, "Mixie": 80.0,
    "Table Fan": 80.0, "Grinder I": 600.0, "Grinder II": 230.0
}

MATERIAL_CATEGORIES = {
    "Metals": {"Iron MS", "Thagaram", "VMS", "Copper", "Pithalai", "MA", "AC", "SS"},
    "Plastic": {"Plastic", "Plastic II", "Black Plastic", "PVC", "PET Bottle", "J-Cover", "LD-Cover"},
    "Paper": {"Paper I", "Paper II", "Books", "Note", "Notebooks", "BP", "Attai", "Kon", "Jakkaadu"},
    "E-Waste": {"Battery", "E-waste", "Cell Phone", "S-TV", "B-TV", "LCD", "Mixie", "Table Fan", "Grinder I", "Grinder II"},
    "Other": {"Ice Bottle", "Beer Bottle", "Wood", "Tire", "Tube"}
}

CATEGORY_COLORS = {
    "Metals": [0.96, 0.62, 0.04, 1],   # Amber / Gold
    "Plastic": [0.02, 0.71, 0.83, 1],  # Cyan
    "Paper": [0.13, 0.77, 0.45, 1],    # Emerald
    "E-Waste": [0.66, 0.33, 0.97, 1],  # Purple
    "Other": [0.58, 0.64, 0.72, 1]     # Slate
}


def get_material_category(name):
    for cat, members in MATERIAL_CATEGORIES.items():
        if name in members:
            return cat
    low = name.lower()
    if any(k in low for k in ("iron", "copper", "steel", "brass", "alum", "ss", "metal", "zinc", "tin")):
        return "Metals"
    if any(k in low for k in ("plastic", "pvc", "pet", "cover", "poly", "hdpe")):
        return "Plastic"
    if any(k in low for k in ("paper", "book", "note", "card", "box", "attai")):
        return "Paper"
    if any(k in low for k in ("tv", "fan", "mixie", "grinder", "phone", "battery", "lcd", "motor", "wire", "e-waste")):
        return "E-Waste"
    return "Other"


def compute_round_target(subtotal, step, direction):
    """
    Compute clean target rupee value for rounding down or up to a multiple of `step`.
    - direction='down': largest multiple of `step` <= subtotal (if already exact multiple and > 0, keeps it)
    - direction='up': smallest multiple of `step` >= subtotal (if already exact multiple, keeps it)
    Returns (target_amount, diff_adjustment).
    """
    val = round(float(subtotal), 2)
    if val <= 0:
        return 0.0, 0.0
    if direction == "down":
        target = math.floor(val / step) * step
    else:
        target = math.ceil(val / step) * step
    target = round(float(target), 2)
    diff = round(target - val, 2)
    return target, diff


# ---------- SAFE MONOSPACE FONT HELPER (FOR RECEIPT PREVIEW) ----------
def get_mono_font_name():
    candidates = [
        "/system/fonts/DroidSansMono.ttf",
        "/system/fonts/RobotoMono-Regular.ttf",
        "/system/fonts/CutiveMono.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/cour.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


# ---------- 58MM / 80MM ESC/POS THERMAL RECEIPT FORMATTER ----------
class ThermalESCPOSFormatter:
    """
    Pure-Python ESC/POS receipt builder optimized for 58mm (32-char, 2-inch)
    and 80mm (48-char, 3-inch) thermal printers like Helett pocketPOS Lite (H58i).
    Uses strict printable ASCII ('Rs.' instead of Unicode rupee) so every budget
    thermal printer prints cleanly with zero garbled bytes.
    """
    ESC_INIT = b"\x1b\x40"
    ALIGN_LEFT = b"\x1b\x61\x00"
    ALIGN_CENTER = b"\x1b\x61\x01"
    ALIGN_RIGHT = b"\x1b\x61\x02"
    BOLD_ON = b"\x1b\x45\x01"
    BOLD_OFF = b"\x1b\x45\x00"
    SIZE_NORMAL = b"\x1d\x21\x00"
    SIZE_DOUBLE_H = b"\x1d\x21\x01"
    SIZE_DOUBLE_WH = b"\x1d\x21\x11"

    @staticmethod
    def _clean(text):
        text = str(text)
        text = (
            text.replace("₹", "Rs.")
            .replace("×", "x")
            .replace("●", "*")
            .replace("—", "-")
            .replace("–", "-")
        )
        return "".join(ch if 32 <= ord(ch) <= 126 else " " for ch in text)

    @classmethod
    def _wrap_center(cls, text, width):
        clean = cls._clean(text).strip()
        if not clean:
            return []
        words = clean.split()
        lines, cur = [], ""
        for w in words:
            if len(w) > width:
                if cur:
                    lines.append(cur)
                    cur = ""
                for i in range(0, len(w), width):
                    lines.append(w[i:i + width])
            elif not cur:
                cur = w
            elif len(cur) + 1 + len(w) <= width:
                cur += " " + w
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        return lines

    @classmethod
    def _lr(cls, left, right, width):
        """Format left & right strings cleanly inside `width` columns without overflow."""
        l_txt = cls._clean(left)
        r_txt = cls._clean(right)
        if len(r_txt) >= width:
            return [l_txt[:width], r_txt[:width]] if l_txt else [r_txt[:width]]
        avail = width - len(r_txt) - 1
        if len(l_txt) <= avail:
            gap = width - len(l_txt) - len(r_txt)
            return [l_txt + (" " * gap) + r_txt]
        # If left text slightly overflows, keep both intact on two clean lines
        return [l_txt[:width], (" " * (width - len(r_txt))) + r_txt]

    @classmethod
    def build_receipt_payload(cls, bill, settings, subtotal, total_wt, adj, grand, copies=1):
        width = int(settings.get("printer_width", 32))
        if width not in (32, 48):
            width = 32
        feed_lines = max(2, min(8, int(settings.get("printer_feed_lines", 4))))
        copies = max(1, min(2, int(copies)))

        sep_eq = "=" * width
        sep_dash = "-" * width

        shop_name = cls._clean(settings.get("shop_name", "ScrapCalc Pro")).strip() or "ScrapCalc Pro"
        shop_sub = cls._clean(settings.get("shop_subtitle", "")).strip()
        shop_phone = cls._clean(settings.get("shop_phone", "")).strip()

        token = bill.get("token", 1)
        bname = cls._clean(bill.get("name", f"Bill {token}")).strip()
        cust = cls._clean(bill.get("customer", "")).strip()
        status_tag = "PAID" if bill.get("paid") else "OPEN"
        bdate = bill.get("date", datetime.now().strftime("%Y-%m-%d"))
        now_time = datetime.now().strftime("%H:%M")
        entries = bill.get("entries", [])

        raw = bytearray()
        preview_lines = []

        for copy_idx in range(copies):
            raw.extend(cls.ESC_INIT)

            # Copy label if printing 2 copies
            if copies > 1:
                copy_label = "--- CUSTOMER COPY ---" if copy_idx == 0 else "--- SHOP COPY ---"
                raw.extend(cls.ALIGN_CENTER + cls.BOLD_ON)
                raw.extend((copy_label + "\n").encode("ascii"))
                raw.extend(cls.BOLD_OFF)
                if copy_idx == 0:
                    preview_lines.append(copy_label.center(width))

            # Shop Header (Centered Bold Double-Height)
            raw.extend(cls.ALIGN_CENTER + cls.BOLD_ON + cls.SIZE_DOUBLE_H)
            for ln in cls._wrap_center(shop_name.upper(), width):
                raw.extend((ln + "\n").encode("ascii"))
                if copy_idx == 0:
                    preview_lines.append(ln.center(width))
            raw.extend(cls.SIZE_NORMAL + cls.BOLD_OFF)

            if shop_sub:
                for ln in cls._wrap_center(shop_sub, width):
                    raw.extend((ln + "\n").encode("ascii"))
                    if copy_idx == 0:
                        preview_lines.append(ln.center(width))
            if shop_phone:
                ph_line = f"Ph: {shop_phone}"[:width]
                raw.extend((ph_line + "\n").encode("ascii"))
                if copy_idx == 0:
                    preview_lines.append(ph_line.center(width))

            # Bill Metadata (Left Aligned)
            raw.extend(cls.ALIGN_LEFT)
            meta_lines = [sep_eq]
            meta_lines.extend(cls._lr(f"Token: #{token}", f"{bdate} {now_time}", width))
            meta_lines.extend(cls._lr(f"Bill : {bname}", f"[{status_tag}]", width))
            if cust:
                meta_lines.append(f"Cust : {cust}"[:width])
            meta_lines.append(sep_dash)

            for ln in meta_lines:
                raw.extend((ln + "\n").encode("ascii"))
                if copy_idx == 0:
                    preview_lines.append(ln)

            # Column Header
            raw.extend(cls.BOLD_ON)
            col_head = cls._lr("Item / Wt x Rate", "Amount", width)[0]
            raw.extend((col_head + "\n").encode("ascii"))
            raw.extend(cls.BOLD_OFF)
            raw.extend((sep_dash + "\n").encode("ascii"))
            if copy_idx == 0:
                preview_lines.append(col_head)
                preview_lines.append(sep_dash)

            # Line Items (Clean 2-line format for 32-char 58mm, spacious single/2-line for 80mm)
            for idx, e in enumerate(entries, start=1):
                mat = cls._clean(e.get("material", "Item"))
                wt = float(e.get("weight", 0.0))
                rt = float(e.get("rate", 0.0))
                amt = float(e.get("price", 0.0))
                tare = float(e.get("tare", 0.0))

                title_ln = f"{idx}. {mat}"[:width]
                wt_str = f"{wt:.2f}kg"
                if tare > 0:
                    calc_left = f"   {wt_str}(T:{tare:g}) x {rt:g}"
                else:
                    calc_left = f"   {wt_str} x Rs.{rt:g}"
                amt_right = f"Rs.{amt:.2f}"

                item_lines = [title_ln] + cls._lr(calc_left, amt_right, width)
                for ln in item_lines:
                    raw.extend((ln + "\n").encode("ascii"))
                    if copy_idx == 0:
                        preview_lines.append(ln)

            # Summary & Totals
            summary_lines = [sep_dash]
            summary_lines.extend(cls._lr(f"Items: {len(entries)}", f"Wt: {total_wt:.2f}kg", width))
            if adj != 0:
                summary_lines.extend(cls._lr("Subtotal:", f"Rs.{subtotal:.2f}", width))
                summary_lines.extend(cls._lr("Round/Adj:", f"Rs.{adj:+.2f}", width))
            summary_lines.append(sep_eq)

            for ln in summary_lines:
                raw.extend((ln + "\n").encode("ascii"))
                if copy_idx == 0:
                    preview_lines.append(ln)

            # Grand Total (Bold Double-Height)
            raw.extend(cls.BOLD_ON + cls.SIZE_DOUBLE_H)
            total_lines = cls._lr("TOTAL:", f"Rs.{grand:.2f}", width)
            for ln in total_lines:
                raw.extend((ln + "\n").encode("ascii"))
                if copy_idx == 0:
                    preview_lines.append(ln)
            raw.extend(cls.SIZE_NORMAL + cls.BOLD_OFF)

            raw.extend((sep_eq + "\n").encode("ascii"))
            if copy_idx == 0:
                preview_lines.append(sep_eq)

            # Footer
            raw.extend(cls.ALIGN_CENTER)
            thanks = "Thank you for recycling!"
            raw.extend((thanks + "\n").encode("ascii"))
            if copy_idx == 0:
                preview_lines.append(thanks.center(width))

            # Feed paper past tear bar
            raw.extend(b"\x1b\x64" + bytes([feed_lines]))

        return bytes(raw), "\n".join(preview_lines)

    @classmethod
    def build_test_payload(cls, settings):
        width = int(settings.get("printer_width", 32))
        if width not in (32, 48):
            width = 32
        feed_lines = max(2, min(8, int(settings.get("printer_feed_lines", 4))))
        shop_name = cls._clean(settings.get("shop_name", "ScrapCalc Pro")).strip() or "ScrapCalc Pro"
        sep = "=" * width
        ruler = ("1234567890" * 5)[:width]

        raw = bytearray()
        raw.extend(cls.ESC_INIT + cls.ALIGN_CENTER + cls.BOLD_ON + cls.SIZE_DOUBLE_H)
        raw.extend((shop_name[:width] + "\n").encode("ascii"))
        raw.extend(cls.SIZE_NORMAL + cls.BOLD_OFF)
        raw.extend(("58mm Bluetooth Test Print\n" if width == 32 else "80mm Bluetooth Test Print\n").encode("ascii"))
        raw.extend(cls.ALIGN_LEFT)
        lines = [
            sep,
            f"Mode : {cls._clean(settings.get('printer_mode', 'android_bt'))}",
            f"Width: {width} chars ({'58mm' if width == 32 else '80mm'})",
            f"Time : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "-" * width,
            ruler,
            cls._lr("Test Item (Copper)", "Rs.650.00", width)[0],
            sep,
        ]
        for ln in lines:
            raw.extend((ln + "\n").encode("ascii"))
        raw.extend(cls.ALIGN_CENTER + cls.BOLD_ON)
        raw.extend(("PRINTER CONNECTED OK!\n").encode("ascii"))
        raw.extend(cls.BOLD_OFF)
        raw.extend(b"\x1b\x64" + bytes([feed_lines]))
        return bytes(raw), "\n".join([shop_name.center(width)] + lines + ["PRINTER CONNECTED OK!".center(width)])


# ---------- MULTI-MODE BLUETOOTH & SERIAL PRINTER ENGINE ----------
class BluetoothPrinterManager:
    """
    Sends ESC/POS bytes to 58mm/80mm thermal printers via:
      1. 'android_bt' : Direct Android Bluetooth SPP (pyjnius) or Desktop BT socket
      2. 'rawbt'      : RawBT Android print service via rawbt:base64 intent (zero permissions!)
      3. 'serial'     : USB / Bluetooth Virtual COM Port via pyserial
    """
    SPP_UUID = "00001101-0000-1000-8000-00805F9B34FB"
    PRINTER_KEYWORDS = ("helett", "h58", "pos", "mtp", "rpp", "pt-", "printer", "bluprint", "rugtek", "thermal", "bt")

    @staticmethod
    def is_android():
        return ("ANDROID_ARGUMENT" in os.environ) or ("ANDROID_BOOTLOGO" in os.environ) or ("ANDROID_ROOT" in os.environ)

    @classmethod
    def request_android_bt_permissions(cls):
        try:
            from android.permissions import request_permissions, Permission
            perms = [Permission.BLUETOOTH, Permission.BLUETOOTH_ADMIN]
            for attr in ("BLUETOOTH_CONNECT", "BLUETOOTH_SCAN"):
                if hasattr(Permission, attr):
                    perms.append(getattr(Permission, attr))
            request_permissions(perms)
        except Exception:
            pass

    @classmethod
    def list_devices(cls, mode):
        """Return (ok, list_of_(name, address), message)."""
        if mode == "serial":
            try:
                import serial.tools.list_ports
                ports = [(p.description or p.device, p.device) for p in serial.tools.list_ports.comports()]
                if not ports:
                    return True, [], "No COM/Serial ports detected. Enter port manually."
                return True, ports, f"Found {len(ports)} serial port(s)"
            except ImportError:
                return False, [], "pyserial not installed (run: pip install pyserial) or enter COM port manually."
            except Exception as e:
                return False, [], f"Serial scan error: {e}"

        if mode == "rawbt":
            return True, [("RawBT Android Service", "rawbt://default")], "RawBT uses the printer selected inside the RawBT app."

        # mode == "android_bt"
        try:
            from jnius import autoclass
            cls.request_android_bt_permissions()
            BluetoothAdapter = autoclass("android.bluetooth.BluetoothAdapter")
            adapter = BluetoothAdapter.getDefaultAdapter()
            if adapter is None:
                return False, [], "No Bluetooth hardware detected on this device."
            if not adapter.isEnabled():
                return False, [], "Bluetooth is OFF. Turn ON Bluetooth and pair your printer first."
            paired = adapter.getBondedDevices().toArray()
            devices = []
            for dev in paired:
                nm = str(dev.getName() or "Unknown Device")
                addr = str(dev.getAddress() or "")
                devices.append((nm, addr))
            # Sort likely thermal printers to the top
            devices.sort(key=lambda d: (0 if any(k in d[0].lower() for k in cls.PRINTER_KEYWORDS) else 1, d[0].lower()))
            if not devices:
                return True, [], "No paired Bluetooth devices. Pair your printer in Android Settings first."
            return True, devices, f"Found {len(devices)} paired Bluetooth device(s)"
        except ImportError:
            return False, [], "Direct Android BT requires Android (pyjnius). On PC use Serial/COM mode, or on Pydroid try RawBT App mode."
        except Exception as e:
            return False, [], f"Bluetooth scan error: {e}"

    @classmethod
    def send_bytes(cls, data_bytes, settings):
        """Blocking send call (always invoke from a background thread). Returns (ok, message)."""
        mode = settings.get("printer_mode", "android_bt")
        address = str(settings.get("printer_address", "")).strip()
        pname = str(settings.get("printer_name", "")).strip()

        if mode == "rawbt":
            return cls._send_rawbt(data_bytes)
        if mode == "serial":
            return cls._send_serial(data_bytes, address)
        return cls._send_direct_bt(data_bytes, address, pname)

    @classmethod
    def _send_rawbt(cls, data_bytes):
        b64 = base64.b64encode(data_bytes).decode("ascii")
        uri_str = f"rawbt:base64,{b64}"
        try:
            from jnius import autoclass
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            intent = Intent(Intent.ACTION_VIEW, Uri.parse(uri_str))
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            PythonActivity.mActivity.startActivity(intent)
            return True, "Sent receipt to RawBT print service!"
        except Exception:
            try:
                webbrowser.open(uri_str)
                return True, "Opened RawBT print intent!"
            except Exception as e:
                return False, f"RawBT launch failed (is RawBT app installed?): {e}"

    @classmethod
    def _send_serial(cls, data_bytes, port_name):
        if not port_name:
            return False, "No COM / Serial port set. Open BT Setup first."
        try:
            import serial
            with serial.Serial(port_name, baudrate=9600, timeout=5, write_timeout=5) as ser:
                ser.write(data_bytes)
                ser.flush()
            return True, f"Printed via Serial port {port_name}"
        except ImportError:
            return False, "pyserial not installed. Run: pip install pyserial"
        except Exception as e:
            return False, f"Serial print error ({port_name}): {e}"

    @classmethod
    def _send_direct_bt(cls, data_bytes, mac_addr, pname):
        if not mac_addr and not pname:
            return False, "No Bluetooth printer selected. Tap 'BT Setup' to pick your printer."

        # 1. Android pyjnius Bluetooth SPP RFCOMM
        try:
            from jnius import autoclass
            cls.request_android_bt_permissions()
            BluetoothAdapter = autoclass("android.bluetooth.BluetoothAdapter")
            UUID = autoclass("java.util.UUID")
            adapter = BluetoothAdapter.getDefaultAdapter()
            if adapter is None:
                return False, "Bluetooth adapter not available."
            if not adapter.isEnabled():
                return False, "Bluetooth is OFF. Please turn ON Bluetooth."

            device = None
            if mac_addr:
                try:
                    device = adapter.getRemoteDevice(mac_addr)
                except Exception:
                    device = None
            if device is None:
                for dev in adapter.getBondedDevices().toArray():
                    if (mac_addr and str(dev.getAddress()) == mac_addr) or (pname and str(dev.getName()) == pname):
                        device = dev
                        break
            if device is None:
                return False, f"Printer '{pname or mac_addr}' not found in paired devices."

            # Cancel discovery before connecting (speeds up SPP handshake)
            try:
                adapter.cancelDiscovery()
            except Exception:
                pass

            sock = None
            connected = False
            try:
                spp_uuid = UUID.fromString(cls.SPP_UUID)
                sock = device.createRfcommSocketToServiceRecord(spp_uuid)
                sock.connect()
                connected = True
            except Exception:
                # Fallback reflection method for some 58mm printers (e.g. Helett / RPP02N)
                try:
                    if sock:
                        sock.close()
                except Exception:
                    pass
                try:
                    sock = device.createInsecureRfcommSocketToServiceRecord(UUID.fromString(cls.SPP_UUID))
                    sock.connect()
                    connected = True
                except Exception as e2:
                    return False, f"BT connect failed (is printer ON?): {e2}"

            if connected and sock:
                try:
                    out_stream = sock.getOutputStream()
                    out_stream.write(data_bytes)
                    out_stream.flush()
                    return True, f"Printed to {pname or mac_addr}!"
                finally:
                    try:
                        sock.close()
                    except Exception:
                        pass
        except ImportError:
            # 2. Desktop Python native AF_BLUETOOTH RFCOMM socket fallback
            if hasattr(socket, "AF_BLUETOOTH") and mac_addr:
                s = None
                try:
                    s = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM)
                    s.settimeout(6)
                    s.connect((mac_addr, 1))
                    s.sendall(data_bytes)
                    return True, f"Printed via Bluetooth to {pname or mac_addr}!"
                except Exception as e:
                    return False, f"Desktop BT error: {e}. Try Serial/COM mode in BT Setup."
                finally:
                    if s:
                        s.close()
            return False, "Direct BT needs Android (pyjnius) or Desktop BT socket. Switch Mode to 'RawBT App' or 'Serial/COM' in BT Setup."
        except Exception as e:
            return False, f"Bluetooth print error: {e}"


# ---------- ZERO-DEPENDENCY PURE-PYTHON PDF GENERATOR ----------
class SimplePDFWriter:
    """
    Lightweight, zero-dependency PDF 1.4 receipt/report writer using Courier monospace.
    Works reliably on Desktop and Android without needing ReportLab or FPDF.
    """
    PAGE_W = 595
    PAGE_H = 842
    MARGIN_X = 42
    MARGIN_TOP = 50
    MARGIN_BOTTOM = 48
    LINE_H = 15

    @staticmethod
    def _sanitize(text):
        text = str(text)
        text = text.replace("₹", "Rs.").replace("×", "x").replace("●", "*").replace("—", "-")
        cleaned = "".join(ch if 32 <= ord(ch) <= 126 else " " for ch in text)
        cleaned = cleaned.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        return cleaned

    @classmethod
    def write_lines(cls, filepath, title, lines):
        max_lines_per_page = int((cls.PAGE_H - cls.MARGIN_TOP - cls.MARGIN_BOTTOM) // cls.LINE_H)
        pages_lines = [
            lines[i:i + max_lines_per_page]
            for i in range(0, max(1, len(lines)), max_lines_per_page)
        ]

        objects = []

        def add_obj(body_bytes):
            objects.append(body_bytes)
            return len(objects)

        add_obj(b"")  # 1 Catalog
        add_obj(b"")  # 2 Pages
        add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>")       # 3
        add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier-Bold >>")  # 4

        page_ids = []
        total_pages = len(pages_lines)

        for p_idx, page_chunk in enumerate(pages_lines, start=1):
            stream_cmds = []
            y = cls.PAGE_H - cls.MARGIN_TOP

            for raw_line in page_chunk:
                is_bold = False
                font_size = 10
                line_text = raw_line

                if raw_line.startswith("##"):
                    is_bold = True
                    font_size = 14
                    line_text = raw_line[2:].strip()
                elif raw_line.startswith("**"):
                    is_bold = True
                    font_size = 10
                    line_text = raw_line[2:].strip()

                safe_txt = cls._sanitize(line_text)
                font_ref = "/F2" if is_bold else "/F1"
                stream_cmds.append(
                    f"BT {font_ref} {font_size} Tf {cls.MARGIN_X} {y} Td ({safe_txt}) Tj ET"
                )
                y -= (cls.LINE_H + (4 if font_size > 10 else 0))

            footer = cls._sanitize(f"{title}   |   Page {p_idx} of {total_pages}")
            stream_cmds.append(f"BT /F1 8 Tf {cls.MARGIN_X} 26 Td ({footer}) Tj ET")

            stream_data = "\n".join(stream_cmds).encode("latin-1")
            content_obj = (
                f"<< /Length {len(stream_data)} >>\nstream\n".encode("latin-1")
                + stream_data
                + b"\nendstream"
            )
            content_id = add_obj(content_obj)

            page_obj = (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {cls.PAGE_W} {cls.PAGE_H}] "
                f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> "
                f"/Contents {content_id} 0 R >>"
            ).encode("latin-1")
            page_id = add_obj(page_obj)
            page_ids.append(page_id)

        kids_str = " ".join(f"{pid} 0 R" for pid in page_ids)
        objects[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
        objects[1] = f"<< /Type /Pages /Kids [{kids_str}] /Count {len(page_ids)} >>".encode("latin-1")

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = [0]
        for obj_num, body in enumerate(objects, start=1):
            offsets.append(len(out))
            out.extend(f"{obj_num} 0 obj\n".encode("latin-1"))
            out.extend(body)
            out.extend(b"\nendobj\n")

        xref_pos = len(out)
        out.extend(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
        out.extend(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            out.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

        out.extend(
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
        )

        with open(filepath, "wb") as f:
            f.write(out)


# ---------- KV STYLES & LAYOUT ----------
KV = """
#:import hex kivy.utils.get_color_from_hex

# --- 1. SPLASH SCREEN UI ---
<SplashScreen>:
    canvas.before:
        Color:
            rgba: hex('#0F172A')
        Rectangle:
            pos: self.pos
            size: self.size

    BoxLayout:
        id: splash_box
        orientation: 'vertical'
        size_hint: None, None
        size: dp(260), dp(260)
        pos_hint: {'center_x': 0.5, 'center_y': 0.54}
        spacing: dp(16)
        opacity: 0

        FloatLayout:
            size_hint: None, None
            size: dp(110), dp(110)
            pos_hint: {'center_x': 0.5}
            canvas:
                Color:
                    rgba: hex('#3B82F6')
                Line:
                    circle: (self.center_x, self.center_y, dp(52))
                    width: 3.2
                Color:
                    rgba: hex('#22C55E')
                Line:
                    circle: (self.center_x, self.center_y, dp(44))
                    width: 1.6
            Label:
                text: "SC"
                font_size: sp(32)
                bold: True
                color: 1, 1, 1, 1
                pos_hint: {'center_x': 0.5, 'center_y': 0.5}

        Label:
            text: "ScrapCalc Pro"
            font_size: sp(30)
            bold: True
            color: 1, 1, 1, 1
            size_hint_y: None
            height: dp(38)

        Label:
            id: splash_sub
            text: "Loading Rates & Tokens..."
            font_size: sp(13)
            color: hex('#94A3B8')
            size_hint_y: None
            height: dp(20)

        Widget:
            size_hint: None, None
            size: dp(180), dp(5)
            pos_hint: {'center_x': 0.5}
            canvas:
                Color:
                    rgba: hex('#1E293B')
                RoundedRectangle:
                    pos: self.pos
                    size: self.size
                    radius: [3]
                Color:
                    rgba: hex('#3B82F6')
                RoundedRectangle:
                    pos: self.pos
                    size: (self.width * root.progress_val, self.height)
                    radius: [3]

# --- 2. MAIN APP UI ---
<ScrapCalcRoot>:
    canvas.before:
        Color:
            rgba: hex('#0F172A')
        Rectangle:
            pos: self.pos
            size: self.size

<StatusDot>:
    size_hint: None, None
    size: dp(16), dp(16)
    pos_hint: {'center_y': 0.5}
    canvas:
        Color:
            rgba: self.dot_color[0], self.dot_color[1], self.dot_color[2], 0.25
        Ellipse:
            pos: (self.x, self.y)
            size: (self.width, self.height)
        Color:
            rgba: self.dot_color
        Ellipse:
            pos: (self.x + dp(3), self.y + dp(3))
            size: (self.width - dp(6), self.height - dp(6))

<HeaderBar>:
    size_hint_y: None
    height: dp(60)
    padding: [dp(15), dp(6)]
    spacing: dp(8)
    canvas.before:
        Color:
            rgba: hex('#111C33')
        Rectangle:
            pos: self.pos
            size: self.size
        Color:
            rgba: hex('#1E293B')
        Rectangle:
            pos: (self.x, self.y)
            size: (self.width, dp(1.5))

<Card>:
    orientation: 'vertical'
    padding: dp(14)
    spacing: dp(10)
    canvas.before:
        Color:
            rgba: hex('#1E293B')
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [10]

<DisplayBox>:
    padding: [dp(14), dp(8)]
    canvas.before:
        Color:
            rgba: hex('#0F172A')
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [8]
        Color:
            rgba: hex('#334155')
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, 8)
            width: 1.2

<PillBadge>:
    size_hint: None, None
    height: dp(28)
    font_size: sp(12)
    bold: True
    color: hex('#E2E8F0')
    padding: [dp(10), dp(4)]
    canvas.before:
        Color:
            rgba: hex('#1E3A5F')
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [14]

<TokenPill>:
    size_hint: None, None
    size: dp(42), dp(34)
    pos_hint: {'center_y': 0.5}
    font_size: sp(13)
    bold: True
    color: 1, 1, 1, 1
    halign: 'center'
    valign: 'middle'
    text_size: self.size
    canvas.before:
        Color:
            rgba: self.pill_color
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [7]

<NiceButton>:
    background_normal: ''
    background_color: 0, 0, 0, 0
    bg_color: hex('#3B82F6')
    color: 1, 1, 1, 1
    font_size: sp(14)
    bold: True
    canvas.before:
        Color:
            rgba: self.bg_color if self.state == 'normal' else [x * 0.72 for x in self.bg_color[:3]] + [1]
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [6]

<BillSelectorButton>:
    orientation: 'horizontal'
    padding: [dp(10), dp(6), dp(26), dp(6)]
    spacing: dp(10)
    canvas.before:
        Color:
            rgba: self.bg_color if self.state == 'normal' else [x * 0.78 for x in self.bg_color[:3]] + [1]
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [8]
        Color:
            rgba: self.border_color
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, 8)
            width: 1.2
        # Right down-chevron vector icon
        Color:
            rgba: hex('#94A3B8')
        Line:
            points: (self.right - dp(19), self.center_y + dp(3), self.right - dp(14), self.center_y - dp(3), self.right - dp(9), self.center_y + dp(3))
            width: 1.8
            cap: 'round'
            joint: 'round'

<MaterialSelectorButton>:
    orientation: 'vertical'
    padding: [dp(15), dp(6), dp(28), dp(6)]
    spacing: dp(1)
    canvas.before:
        Color:
            rgba: self.bg_color if self.state == 'normal' else [x * 0.78 for x in self.bg_color[:3]] + [1]
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [8]
        Color:
            rgba: self.border_color
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, 8)
            width: 1.2
        Color:
            rgba: self.accent_color
        RoundedRectangle:
            pos: (self.x + dp(4), self.y + dp(7))
            size: (dp(4), self.height - dp(14))
            radius: [2]
        Color:
            rgba: hex('#94A3B8')
        Line:
            points: (self.right - dp(19), self.center_y + dp(3), self.right - dp(14), self.center_y - dp(3), self.right - dp(9), self.center_y + dp(3))
            width: 1.8
            cap: 'round'
            joint: 'round'

<MaterialTileBox>:
    size_hint_y: None
    height: dp(60)
    padding: [dp(10), dp(4), dp(6), dp(4)]
    spacing: dp(4)
    canvas.before:
        Color:
            rgba: self.bg_color
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [8]
        Color:
            rgba: self.border_color
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, 8)
            width: 1.1
        Color:
            rgba: self.accent_color
        RoundedRectangle:
            pos: (self.x + dp(4), self.y + dp(8))
            size: (dp(4), self.height - dp(16))
            radius: [2]

<BillCardBox>:
    size_hint_y: None
    height: dp(64)
    padding: [dp(8), dp(6)]
    spacing: dp(6)
    canvas.before:
        Color:
            rgba: self.bg_color
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [8]
        Color:
            rgba: self.border_color
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, 8)
            width: 1.15

<NumpadButton>:
    bg_color: hex('#334155')
    font_size: sp(22)

<ChipButton>:
    bg_color: hex('#283548')
    font_size: sp(12)

<DarkSpinnerOption>:
    background_normal: ''
    background_down: ''
    background_color: hex('#1E293B') if self.state == 'normal' else hex('#2563EB')
    color: 0.95, 0.97, 1, 1
    font_size: sp(14)
    bold: True
    height: dp(42)
    canvas.after:
        Color:
            rgba: hex('#334155')
        Line:
            points: (self.x + dp(8), self.y, self.right - dp(8), self.y)
            width: 1

<NiceSpinner>:
    background_normal: ''
    background_color: hex('#263449')
    color: 1, 1, 1, 1
    font_size: sp(14)
    bold: True

<NiceInput>:
    background_normal: ''
    background_active: ''
    background_color: hex('#334155')
    foreground_color: 1, 1, 1, 1
    hint_text_color: hex('#94A3B8')
    padding: [dp(10), dp(10)]
    cursor_color: hex('#3B82F6')
    font_size: sp(14)
    multiline: False
    write_tab: False
    canvas.after:
        Color:
            rgba: hex('#3B82F6') if self.focus else [0, 0, 0, 0]
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, 6)
            width: 1.2

<SectionLabel>:
    color: hex('#94A3B8')
    font_size: sp(12)
    bold: True
    text_size: self.size
    halign: 'left'
    valign: 'bottom'
    size_hint_y: None
    height: dp(22)

<PrinterIconBadge>:
    size_hint: None, None
    size: dp(36), dp(36)
    pos_hint: {'center_y': 0.5}
    canvas:
        # Soft emerald icon backdrop
        Color:
            rgba: hex('#084C37')
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [8]
        # Top paper feed sheet
        Color:
            rgba: 0.92, 0.99, 0.96, 1
        Rectangle:
            pos: (self.x + dp(11), self.y + dp(23))
            size: (dp(14), dp(6))
        # Printer body
        Color:
            rgba: 1, 1, 1, 1
        RoundedRectangle:
            pos: (self.x + dp(7), self.y + dp(13))
            size: (dp(22), dp(11))
            radius: [3]
        # Small indicator LED on printer
        Color:
            rgba: hex('#22C55E')
        Ellipse:
            pos: (self.x + dp(24), self.y + dp(19))
            size: (dp(3), dp(3))
        # Bottom receipt slip coming out
        Color:
            rgba: 0.92, 0.99, 0.96, 1
        Rectangle:
            pos: (self.x + dp(11), self.y + dp(6))
            size: (dp(14), dp(8))
        # Tiny printed lines on receipt slip
        Color:
            rgba: hex('#0C6B4D')
        Line:
            points: (self.x + dp(13), self.y + dp(11), self.x + dp(23), self.y + dp(11))
            width: 1.1
        Line:
            points: (self.x + dp(13), self.y + dp(8.5), self.x + dp(20), self.y + dp(8.5))
            width: 1.1

<BluetoothIconWidget>:
    size_hint: None, None
    size: dp(24), dp(22)
    canvas:
        # Classic vector Bluetooth symbol
        Color:
            rgba: hex('#60A5FA')
        Line:
            points: (self.center_x - dp(4), self.center_y + dp(4), self.center_x + dp(4), self.center_y - dp(4), self.center_x, self.center_y - dp(8), self.center_x, self.center_y + dp(8), self.center_x + dp(4), self.center_y + dp(4), self.center_x - dp(4), self.center_y - dp(4))
            width: 1.4
            cap: 'round'
            joint: 'round'

<ChartIconBadge>:
    size_hint: None, None
    size: dp(36), dp(36)
    pos_hint: {'center_y': 0.5}
    canvas:
        Color:
            rgba: hex('#0D3338')
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [8]
        Color:
            rgba: hex('#2DD4BF')
        RoundedRectangle:
            pos: (self.x + dp(8), self.y + dp(9))
            size: (dp(5), dp(9))
            radius: [1.5]
        RoundedRectangle:
            pos: (self.x + dp(15.5), self.y + dp(9))
            size: (dp(5), dp(14))
            radius: [1.5]
        RoundedRectangle:
            pos: (self.x + dp(23), self.y + dp(9))
            size: (dp(5), dp(19))
            radius: [1.5]

<TextIconBadge>:
    size_hint: None, None
    size: dp(36), dp(36)
    pos_hint: {'center_y': 0.5}
    font_size: sp(12)
    bold: True
    halign: 'center'
    valign: 'middle'
    text_size: self.size
    canvas.before:
        Color:
            rgba: self.badge_bg
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [8]

<HeroPrintButton>:
    orientation: 'horizontal'
    padding: [dp(12), dp(8), dp(12), dp(8)]
    spacing: dp(10)
    canvas.before:
        Color:
            rgba: self.bg_color if self.state == 'normal' else [x * 0.78 for x in self.bg_color[:3]] + [1]
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [10]
        Color:
            rgba: self.border_color
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, 10)
            width: 1.25

<BTSetupButton>:
    orientation: 'vertical'
    padding: [dp(6), dp(7), dp(6), dp(7)]
    spacing: dp(2)
    canvas.before:
        Color:
            rgba: self.bg_color if self.state == 'normal' else [x * 0.76 for x in self.bg_color[:3]] + [1]
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [10]
        Color:
            rgba: self.border_color
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, 10)
            width: 1.15
        # Live printer configured indicator dot (top-right corner)
        Color:
            rgba: self.dot_color
        Ellipse:
            pos: (self.right - dp(12), self.top - dp(12))
            size: (dp(6), dp(6))

<ProActionTile>:
    orientation: 'horizontal'
    padding: [dp(10), dp(8), dp(8), dp(8)]
    spacing: dp(9)
    canvas.before:
        Color:
            rgba: self.bg_color if self.state == 'normal' else [x * 0.78 for x in self.bg_color[:3]] + [1]
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [10]
        Color:
            rgba: self.border_color
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, 10)
            width: 1.1

<CloseDayBanner>:
    orientation: 'horizontal'
    padding: [dp(15), dp(8), dp(24), dp(8)]
    spacing: dp(8)
    canvas.before:
        Color:
            rgba: self.bg_color if self.state == 'normal' else [x * 0.78 for x in self.bg_color[:3]] + [1]
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [10]
        Color:
            rgba: self.border_color
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, 10)
            width: 1.2
        # Left violet accent pill
        Color:
            rgba: hex('#A855F7')
        RoundedRectangle:
            pos: (self.x + dp(4), self.y + dp(9))
            size: (dp(4), self.height - dp(18))
            radius: [2]
        # Right arrow chevron vector
        Color:
            rgba: hex('#C4B5FD')
        Line:
            points: (self.right - dp(14), self.center_y + dp(4), self.right - dp(9), self.center_y, self.right - dp(14), self.center_y - dp(4))
            width: 1.8
            cap: 'round'
            joint: 'round'

<FormatPill>:
    size_hint: None, None
    size: dp(92), dp(24)
    pos_hint: {'center_y': 0.5}
    font_size: sp(10)
    bold: True
    color: hex('#DDD6FE')
    halign: 'center'
    valign: 'middle'
    text_size: self.size
    canvas.before:
        Color:
            rgba: hex('#312361')
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [12]

<ThermalPaperBox>:
    orientation: 'vertical'
    padding: [dp(12), dp(10)]
    canvas.before:
        Color:
            rgba: hex('#F8FAFC')
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [6]
        Color:
            rgba: hex('#CBD5E1')
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, 6)
            width: 1.2

<PopupContent>:
    orientation: 'vertical'
    padding: dp(14)
    spacing: dp(10)
    canvas.before:
        Color:
            rgba: hex('#0F172A')
        Rectangle:
            pos: self.pos
            size: self.size
"""


# --- HELPER CLASSES ---
class StatusDot(Widget):
    dot_color = ListProperty([0.2, 0.85, 0.45, 1])


class HeaderBar(BoxLayout):
    pass


class Card(BoxLayout):
    pass


class DisplayBox(BoxLayout):
    pass


class PillBadge(Label):
    pass


class TokenPill(Label):
    pill_color = ListProperty([0.15, 0.39, 0.92, 1])


class NiceButton(Button):
    bg_color = ListProperty([0.23, 0.51, 0.96, 1])


class BillSelectorButton(ButtonBehavior, BoxLayout):
    bg_color = ListProperty([0.15, 0.20, 0.29, 1])
    border_color = ListProperty([0.23, 0.51, 0.96, 1])

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.token_pill = TokenPill(text="#1")
        self.add_widget(self.token_pill)

        text_col = BoxLayout(orientation='vertical', spacing=dp(2))
        self.name_lbl = Label(
            text="Bill 1",
            font_size=sp(15),
            bold=True,
            color=(1, 1, 1, 1),
            halign='left',
            valign='bottom',
            shorten=True,
            shorten_from='right'
        )
        self.name_lbl.bind(size=lambda w, s: setattr(w, 'text_size', (s[0], s[1])))

        self.sub_lbl = Label(
            text="0 items | 0 kg | ₹0.00",
            font_size=sp(11),
            markup=True,
            color=(0.58, 0.64, 0.72, 1),
            halign='left',
            valign='top',
            shorten=True,
            shorten_from='right'
        )
        self.sub_lbl.bind(size=lambda w, s: setattr(w, 'text_size', (s[0], s[1])))

        text_col.add_widget(self.name_lbl)
        text_col.add_widget(self.sub_lbl)
        self.add_widget(text_col)


class MaterialSelectorButton(ButtonBehavior, BoxLayout):
    bg_color = ListProperty([0.15, 0.20, 0.29, 1])
    border_color = ListProperty([0.25, 0.35, 0.48, 1])
    accent_color = ListProperty([0.38, 0.65, 0.98, 1])

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name_lbl = Label(
            text="Select Material",
            font_size=sp(15),
            bold=True,
            color=(1, 1, 1, 1),
            halign='left',
            valign='bottom',
            shorten=True,
            shorten_from='right'
        )
        self.name_lbl.bind(size=lambda w, s: setattr(w, 'text_size', (s[0], s[1])))

        self.sub_lbl = Label(
            text="Tap to browse categories or search",
            font_size=sp(11),
            color=(0.58, 0.64, 0.72, 1),
            halign='left',
            valign='top',
            shorten=True,
            shorten_from='right'
        )
        self.sub_lbl.bind(size=lambda w, s: setattr(w, 'text_size', (s[0], s[1])))

        self.add_widget(self.name_lbl)
        self.add_widget(self.sub_lbl)


class MaterialTileBox(BoxLayout):
    bg_color = ListProperty([0.14, 0.20, 0.28, 1])
    accent_color = ListProperty([0.23, 0.51, 0.96, 1])
    border_color = ListProperty([0.20, 0.25, 0.33, 1])


class BillCardBox(BoxLayout):
    bg_color = ListProperty([0.14, 0.20, 0.28, 1])
    border_color = ListProperty([0.20, 0.25, 0.33, 1])


class NumpadButton(NiceButton):
    bg_color = ListProperty([0.20, 0.25, 0.33, 1])


class ChipButton(NiceButton):
    bg_color = ListProperty([0.16, 0.21, 0.28, 1])


class DarkSpinnerOption(SpinnerOption):
    pass


Factory.register('DarkSpinnerOption', cls=DarkSpinnerOption)


class NiceSpinner(Spinner):
    def __init__(self, **kwargs):
        kwargs.setdefault('option_cls', DarkSpinnerOption)
        super().__init__(**kwargs)


class NiceInput(TextInput):
    pass


class PrinterIconBadge(Widget):
    pass


class BluetoothIconWidget(Widget):
    pass


class ChartIconBadge(Widget):
    pass


class TextIconBadge(Label):
    badge_bg = ListProperty([0.14, 0.22, 0.34, 1])


class FormatPill(Label):
    pass


class HeroPrintButton(ButtonBehavior, BoxLayout):
    bg_color = ListProperty([0.05, 0.42, 0.30, 1])
    border_color = ListProperty([0.13, 0.77, 0.45, 1])

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.add_widget(PrinterIconBadge())
        col = BoxLayout(orientation='vertical', spacing=dp(1))
        self.title_lbl = Label(
            text="Print 58mm Receipt",
            font_size=sp(15),
            bold=True,
            color=(1, 1, 1, 1),
            halign='left',
            valign='bottom',
            shorten=True,
            shorten_from='right'
        )
        self.title_lbl.bind(size=lambda w, s: setattr(w, 'text_size', (s[0], s[1])))
        self.sub_lbl = Label(
            text="Tap to preview & print",
            font_size=sp(11),
            color=(0.65, 0.95, 0.82, 1),
            halign='left',
            valign='top',
            shorten=True,
            shorten_from='right'
        )
        self.sub_lbl.bind(size=lambda w, s: setattr(w, 'text_size', (s[0], s[1])))
        col.add_widget(self.title_lbl)
        col.add_widget(self.sub_lbl)
        self.add_widget(col)


class BTSetupButton(ButtonBehavior, BoxLayout):
    bg_color = ListProperty([0.09, 0.14, 0.22, 1])
    border_color = ListProperty([0.20, 0.27, 0.38, 1])
    dot_color = ListProperty([0.96, 0.62, 0.04, 1])

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        icon_holder = BoxLayout(size_hint_y=0.58)
        icon_holder.add_widget(Widget())
        icon_holder.add_widget(BluetoothIconWidget())
        icon_holder.add_widget(Widget())
        self.add_widget(icon_holder)

        lbl = Label(
            text="BT Setup",
            font_size=sp(11.5),
            bold=True,
            color=(0.88, 0.92, 0.98, 1),
            size_hint_y=0.42,
            halign='center',
            valign='top'
        )
        lbl.bind(size=lambda w, s: setattr(w, 'text_size', (s[0], s[1])))
        self.add_widget(lbl)


class ProActionTile(ButtonBehavior, BoxLayout):
    bg_color = ListProperty([0.08, 0.13, 0.20, 1])
    border_color = ListProperty([0.17, 0.24, 0.35, 1])

    def __init__(self, title="", subtitle="", badge_text="", badge_bg=None, badge_fg=None, use_chart_icon=False, **kwargs):
        super().__init__(**kwargs)
        if use_chart_icon:
            self.add_widget(ChartIconBadge())
        else:
            badge = TextIconBadge(
                text=badge_text,
                color=badge_fg or [0.95, 0.97, 1, 1],
                badge_bg=badge_bg or [0.16, 0.24, 0.36, 1],
                font_size=sp(16) if len(badge_text) == 1 else sp(11)
            )
            self.add_widget(badge)

        col = BoxLayout(orientation='vertical', spacing=dp(1))
        self.title_lbl = Label(
            text=title,
            font_size=sp(13.5),
            bold=True,
            color=(0.95, 0.97, 1, 1),
            halign='left',
            valign='bottom',
            shorten=True,
            shorten_from='right'
        )
        self.title_lbl.bind(size=lambda w, s: setattr(w, 'text_size', (s[0], s[1])))
        self.sub_lbl = Label(
            text=subtitle,
            font_size=sp(10.5),
            color=(0.56, 0.64, 0.74, 1),
            halign='left',
            valign='top',
            shorten=True,
            shorten_from='right'
        )
        self.sub_lbl.bind(size=lambda w, s: setattr(w, 'text_size', (s[0], s[1])))
        col.add_widget(self.title_lbl)
        col.add_widget(self.sub_lbl)
        self.add_widget(col)


class CloseDayBanner(ButtonBehavior, BoxLayout):
    bg_color = ListProperty([0.13, 0.10, 0.25, 1])
    border_color = ListProperty([0.48, 0.24, 0.92, 1])

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        col = BoxLayout(orientation='vertical', spacing=dp(1))
        self.title_lbl = Label(
            text="Close Day & Export",
            font_size=sp(14.5),
            bold=True,
            color=(1, 1, 1, 1),
            halign='left',
            valign='bottom',
            shorten=True,
            shorten_from='right'
        )
        self.title_lbl.bind(size=lambda w, s: setattr(w, 'text_size', (s[0], s[1])))
        self.sub_lbl = Label(
            text="Daily report & full backup",
            font_size=sp(11),
            color=(0.77, 0.71, 0.99, 1),
            halign='left',
            valign='top',
            shorten=True,
            shorten_from='right'
        )
        self.sub_lbl.bind(size=lambda w, s: setattr(w, 'text_size', (s[0], s[1])))
        col.add_widget(self.title_lbl)
        col.add_widget(self.sub_lbl)
        self.add_widget(col)
        self.add_widget(FormatPill(text="PDF / CSV / TXT"))


class ThermalPaperBox(BoxLayout):
    pass


class PopupContent(BoxLayout):
    pass


class SectionLabel(Label):
    pass


def make_popup(title, content, size_hint=(0.94, 0.78)):
    return Popup(
        title=title,
        content=content,
        size_hint=size_hint,
        title_color=(0.95, 0.97, 1, 1),
        title_size=sp(16),
        separator_color=(0.23, 0.51, 0.96, 1),
        background_color=(0.06, 0.09, 0.16, 0.98)
    )


def safe_filename(text):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", str(text).strip()) or "Bill"


# --- SPLASH SCREEN LOGIC ---
class SplashScreen(Screen):
    progress_val = NumericProperty(0.0)

    def on_enter(self):
        self.progress_val = 0.0
        box = self.ids.splash_box
        box.opacity = 0
        Animation(opacity=1, duration=0.5, t='out_quad').start(box)
        anim = Animation(progress_val=1.0, duration=1.5, t='in_out_cubic')
        anim.bind(on_complete=self._on_ready)
        anim.start(self)

    def _on_ready(self, *args):
        self.ids.splash_sub.text = "System Ready"
        Clock.schedule_once(self.switch_to_main, 0.25)

    def switch_to_main(self, dt):
        if self.manager:
            self.manager.current = 'dashboard'


# --- MAIN APP LOGIC ---
class ScrapCalcRoot(BoxLayout):
    current_bill_id = StringProperty("")
    selected_material = StringProperty("")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"

        # Persistent State (v4 Token-Based Schema)
        self.settings = DEFAULT_SETTINGS.copy()
        self.materials = DEFAULT_MATERIALS.copy()
        # bills: bill_id -> {"id", "token", "name", "date", "customer", "adjustment", "paid", "entries"}
        self.bills = {}
        self.daily_token_counters = {}  # YYYY-MM-DD -> last issued token int
        self.material_usage = {}

        # Transient Calculator State
        self.weight_str = ""
        self.tare_weight = 0.0
        self.custom_rate = None
        self.last_removed = None
        self.title_tap_count = 0
        self.day_date = datetime.now().strftime("%Y-%m-%d")

        self._load_data()
        self._ensure_initial_bill()

        # ================= HEADER =================
        header = HeaderBar()
        self.title_btn = Button(
            text=self.settings.get("shop_name", "ScrapCalc Pro"),
            font_size=sp(19),
            bold=True,
            color=(1, 1, 1, 1),
            halign='left',
            valign='middle',
            background_normal='',
            background_color=(0, 0, 0, 0)
        )
        self.title_btn.bind(size=lambda x, y: x.setter('text_size')(x, (x.width, None)))
        self.title_btn.bind(on_press=self._on_title_tap)

        self.today_pill = PillBadge(text="Today: ₹0", width=dp(120))
        self.today_pill.pos_hint = {'center_y': 0.5}

        self.admin_btn = NiceButton(
            text="Admin",
            size_hint=(None, None),
            size=(dp(62), dp(34)),
            pos_hint={'center_y': 0.5},
            bg_color=(0.25, 0.32, 0.44, 1),
            font_size=sp(12)
        )
        self.admin_btn.bind(on_press=lambda *_: self.request_admin_access(self.popup_admin_hub))

        self.status_dot = StatusDot()

        header.add_widget(self.title_btn)
        header.add_widget(self.today_pill)
        header.add_widget(self.admin_btn)
        header.add_widget(self.status_dot)
        self.add_widget(header)

        # ================= SCROLLABLE DASHBOARD =================
        self.main_scroll = ScrollView()
        self.content = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(12),
            padding=[dp(14), dp(8), dp(14), dp(18)]
        )
        self.content.bind(minimum_height=self.content.setter("height"))
        self.main_scroll.add_widget(self.content)
        self.add_widget(self.main_scroll)

        # --- 1. ACTIVE BILL & TOKEN CARD ---
        self.content.add_widget(SectionLabel(text="ACTIVE BILL & TOKEN"))
        card_tab = Card(size_hint_y=None, height=dp(128))

        row_tab = BoxLayout(size_hint_y=None, height=dp(54), spacing=dp(8))
        self.bill_selector_btn = BillSelectorButton(size_hint_x=0.73)
        self.bill_selector_btn.bind(on_press=self.popup_bill_switcher)

        new_tab_btn = NiceButton(
            text="+ New Bill",
            size_hint_x=0.27,
            bg_color=(0.13, 0.65, 0.42, 1),
            font_size=sp(13)
        )
        new_tab_btn.bind(on_press=self.new_bill)

        row_tab.add_widget(self.bill_selector_btn)
        row_tab.add_widget(new_tab_btn)

        # Customer note + Round ₹ button
        row_cust = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(8))
        self.customer_in = NiceInput(
            hint_text="Customer / Vehicle / Note",
            text=self._active_bill().get("customer", ""),
            size_hint_x=0.73
        )
        self.customer_in.bind(text=self._on_customer_change)
        round_btn = NiceButton(text="Round ₹", size_hint_x=0.27, bg_color=(0.30, 0.38, 0.52, 1), font_size=sp(13))
        round_btn.bind(on_press=self.popup_adjustment)
        row_cust.add_widget(self.customer_in)
        row_cust.add_widget(round_btn)

        card_tab.add_widget(row_tab)
        card_tab.add_widget(row_cust)
        self.content.add_widget(card_tab)

        # --- 2. MATERIAL & DIGITAL SCALE CALCULATOR ---
        self.content.add_widget(SectionLabel(text="WEIGHING & CALCULATOR"))
        card_calc = Card(size_hint_y=None, height=dp(520))

        row_mat = BoxLayout(size_hint_y=None, height=dp(54), spacing=dp(8))
        self.mat_selector_btn = MaterialSelectorButton(size_hint_x=0.73)
        self.mat_selector_btn.bind(on_press=self.popup_material_picker)

        self.rate_btn = NiceButton(
            text="₹0/kg",
            size_hint_x=0.27,
            bg_color=(0.16, 0.28, 0.45, 1),
            font_size=sp(14)
        )
        self.rate_btn.bind(on_press=self.popup_custom_rate)
        row_mat.add_widget(self.mat_selector_btn)
        row_mat.add_widget(self.rate_btn)
        card_calc.add_widget(row_mat)

        # Quick-Access Favorite Material Chips (2 rows x 3 cols)
        self.fav_grid = GridLayout(cols=3, spacing=dp(6), size_hint_y=None, height=dp(68))
        card_calc.add_widget(self.fav_grid)
        self._rebuild_favorite_chips()

        # Digital Scale Display (Gross/Net + Tare + Live Estimate)
        disp_box = DisplayBox(size_hint_y=None, height=dp(66), spacing=dp(8))
        left_disp = BoxLayout(orientation='vertical', spacing=dp(2))
        self.weight_lbl = Label(
            text="Weight: 0 kg",
            font_size=sp(20),
            bold=True,
            color=(1, 1, 1, 1),
            halign='left',
            valign='middle'
        )
        self.weight_lbl.bind(size=lambda x, y: x.setter('text_size')(x, (x.width, None)))
        self.tare_sub_lbl = Label(
            text="Tare: 0 kg  |  Tap Tare to deduct sack",
            font_size=sp(11),
            color=(0.58, 0.64, 0.72, 1),
            halign='left',
            valign='middle',
            size_hint_y=None,
            height=dp(16)
        )
        self.tare_sub_lbl.bind(size=lambda x, y: x.setter('text_size')(x, (x.width, None)))
        left_disp.add_widget(self.weight_lbl)
        left_disp.add_widget(self.tare_sub_lbl)

        self.preview_lbl = Label(
            text="₹0.00",
            font_size=sp(21),
            bold=True,
            color=(0.25, 0.85, 0.50, 1),
            halign='right',
            valign='middle',
            size_hint_x=0.42
        )
        self.preview_lbl.bind(size=lambda x, y: x.setter('text_size')(x, (x.width, None)))
        disp_box.add_widget(left_disp)
        disp_box.add_widget(self.preview_lbl)
        card_calc.add_widget(disp_box)

        # Quick Weight / Tare Helpers Row
        quick_row = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(6))
        for q_txt, q_val in [("+0.5", 0.5), ("+1", 1.0), ("+5", 5.0), ("+10", 10.0)]:
            qb = ChipButton(text=q_txt)
            qb.bind(on_press=lambda inst, v=q_val: self.quick_add_weight(v))
            quick_row.add_widget(qb)
        self.tare_btn = NiceButton(text="Tare", bg_color=(0.35, 0.40, 0.48, 1), font_size=sp(12))
        self.tare_btn.bind(on_press=self.popup_tare)
        quick_row.add_widget(self.tare_btn)
        card_calc.add_widget(quick_row)

        # Numpad Grid
        numpad = GridLayout(cols=3, spacing=dp(7), size_hint_y=None, height=dp(196))
        for digit in ['7', '8', '9', '4', '5', '6', '1', '2', '3', '00', '0', '.']:
            btn = NumpadButton(text=digit)
            btn.bind(on_press=self.numpad_input)
            numpad.add_widget(btn)
        card_calc.add_widget(numpad)

        # Control Buttons Row
        ctrl_row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        clear_btn = NiceButton(text="Clear", bg_color=(0.82, 0.24, 0.24, 1), size_hint_x=0.26)
        clear_btn.bind(on_press=self.clear_input)
        back_btn = NiceButton(text="DEL", bg_color=(0.35, 0.40, 0.48, 1), size_hint_x=0.22, font_size=sp(14))
        back_btn.bind(on_press=self.backspace)
        add_btn = NiceButton(text="ADD ITEM", bg_color=(0.13, 0.65, 0.42, 1), size_hint_x=0.52)
        add_btn.bind(on_press=self.add_item)
        ctrl_row.add_widget(clear_btn)
        ctrl_row.add_widget(back_btn)
        ctrl_row.add_widget(add_btn)
        card_calc.add_widget(ctrl_row)

        self.content.add_widget(card_calc)

        # --- 3. CURRENT BILL ITEMS CARD ---
        row_bill_head = BoxLayout(size_hint_y=None, height=dp(28), spacing=dp(6))
        self.bill_head_lbl = SectionLabel(text="BILL ITEMS (0)")
        self.total_lbl = Label(
            text="Total: ₹0.00",
            font_size=sp(15),
            bold=True,
            color=(0.25, 0.85, 0.50, 1),
            halign='right',
            valign='bottom'
        )
        self.total_lbl.bind(size=lambda x, y: x.setter('text_size')(x, (x.width, None)))
        row_bill_head.add_widget(self.bill_head_lbl)
        row_bill_head.add_widget(self.total_lbl)
        self.content.add_widget(row_bill_head)

        card_bill = Card(size_hint_y=None, height=dp(250))
        bill_bar = BoxLayout(size_hint_y=None, height=dp(32), spacing=dp(6))
        self.bill_wt_lbl = Label(
            text="Weight: 0.00 kg",
            font_size=sp(12),
            color=(0.58, 0.64, 0.72, 1),
            halign='left',
            valign='middle'
        )
        self.bill_wt_lbl.bind(size=lambda x, y: x.setter('text_size')(x, (x.width, None)))

        self.paid_toggle_btn = NiceButton(
            text="OPEN",
            size_hint_x=None,
            width=dp(60),
            bg_color=(0.55, 0.36, 0.14, 1),
            font_size=sp(11)
        )
        self.paid_toggle_btn.bind(on_press=self.toggle_active_bill_paid)

        undo_btn = NiceButton(text="Undo", size_hint_x=None, width=dp(52), bg_color=(0.30, 0.38, 0.52, 1), font_size=sp(12))
        undo_btn.bind(on_press=self.undo_last_delete)
        clr_bill_btn = NiceButton(text="Clear", size_hint_x=None, width=dp(54), bg_color=(0.65, 0.20, 0.22, 1), font_size=sp(12))
        clr_bill_btn.bind(on_press=self.confirm_clear_bill)

        bill_bar.add_widget(self.bill_wt_lbl)
        bill_bar.add_widget(self.paid_toggle_btn)
        bill_bar.add_widget(undo_btn)
        bill_bar.add_widget(clr_bill_btn)
        card_bill.add_widget(bill_bar)

        self.bill_scroll = ScrollView()
        self.bill_list = GridLayout(cols=1, spacing=dp(6), size_hint_y=None)
        self.bill_list.bind(minimum_height=self.bill_list.setter('height'))
        self.bill_scroll.add_widget(self.bill_list)
        card_bill.add_widget(self.bill_scroll)
        self.content.add_widget(card_bill)

        # --- 4. BLUETOOTH PRINT, EXPORT & TOOLS (SLEEK PRO ACTION DOCK) ---
        self.content.add_widget(SectionLabel(text="PRINT, EXPORT & TOOLS"))
        card_actions = Card(size_hint_y=None, spacing=dp(10), padding=dp(12))
        card_actions.bind(minimum_height=card_actions.setter('height'))

        # Row 1: Hero Thermal Print Card + Compact Bluetooth Setup Tile
        act_row0 = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(58))
        self.print_bt_btn = HeroPrintButton(size_hint_x=0.74)
        self.print_bt_btn.bind(on_press=self.on_print_bt_press)
        self.bt_setup_btn = BTSetupButton(size_hint_x=0.26)
        self.bt_setup_btn.bind(on_press=self.popup_printer_setup)
        act_row0.add_widget(self.print_bt_btn)
        act_row0.add_widget(self.bt_setup_btn)

        # Row 2 & 3: Unified Dark 2x2 Pro Tool Tiles with Jewel-Toned Icon Badges
        act_row1 = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(60))
        pdf_tile = ProActionTile(
            title="PDF Receipt",
            subtitle="Formatted slip",
            badge_text="PDF",
            badge_bg=[0.24, 0.09, 0.15, 1],
            badge_fg=[0.98, 0.44, 0.52, 1]
        )
        pdf_tile.bind(on_press=self.export_bill_pdf)
        txt_tile = ProActionTile(
            title="Save TXT",
            subtitle="Plain text bill",
            badge_text="TXT",
            badge_bg=[0.08, 0.17, 0.30, 1],
            badge_fg=[0.38, 0.65, 0.98, 1]
        )
        txt_tile.bind(on_press=self.save_bill_txt)
        act_row1.add_widget(pdf_tile)
        act_row1.add_widget(txt_tile)

        act_row2 = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(60))
        self.rates_tile = ProActionTile(
            title="Edit Rates",
            subtitle=f"{len(self.materials)} materials",
            badge_text="₹",
            badge_bg=[0.24, 0.16, 0.06, 1],
            badge_fg=[0.98, 0.75, 0.14, 1]
        )
        self.rates_tile.bind(on_press=lambda *_: self.request_rate_access(self.popup_edit_rates))
        analytics_tile = ProActionTile(
            title="Analytics",
            subtitle="Today's stats",
            use_chart_icon=True
        )
        analytics_tile.bind(on_press=self.popup_day_analytics)
        act_row2.add_widget(self.rates_tile)
        act_row2.add_widget(analytics_tile)

        # Row 4: Executive Midnight-Violet Close Day Banner
        act_row3 = BoxLayout(size_hint_y=None, height=dp(58))
        close_banner = CloseDayBanner()
        close_banner.bind(on_press=self.show_summary_and_export)
        act_row3.add_widget(close_banner)

        card_actions.add_widget(act_row0)
        card_actions.add_widget(act_row1)
        card_actions.add_widget(act_row2)
        card_actions.add_widget(act_row3)
        self.content.add_widget(card_actions)

        self._refresh_print_button_label()

        # --- FOOTER STATUS ---
        self.status_lbl = Label(
            text="Ready  |  Every bill keeps a permanent Token # even if renamed",
            size_hint_y=None,
            height=dp(26),
            color=(0.58, 0.64, 0.72, 1),
            font_size=sp(11)
        )
        self.content.add_widget(self.status_lbl)

        self._refresh_bill_view()
        self._refresh_today_pill()

    # ================= TOKEN & BILL DATA MANAGEMENT =================
    def _next_token_for_date(self, date_str):
        current = int(self.daily_token_counters.get(date_str, 0))
        # Also verify against any existing bills on that date
        for b in self.bills.values():
            if b.get("date") == date_str:
                current = max(current, int(b.get("token", 0)))
        nxt = current + 1
        self.daily_token_counters[date_str] = nxt
        return nxt

    def _create_bill_record(self, name=None, date_str=None):
        d_str = date_str or datetime.now().strftime("%Y-%m-%d")
        token_num = self._next_token_for_date(d_str)
        bill_name = name.strip() if (name and name.strip()) else f"Bill {token_num}"
        bill_id = f"{d_str}_T{token_num}"
        while bill_id in self.bills:
            token_num = self._next_token_for_date(d_str)
            bill_id = f"{d_str}_T{token_num}"
            if not name:
                bill_name = f"Bill {token_num}"
        self.bills[bill_id] = {
            "id": bill_id,
            "token": token_num,
            "name": bill_name,
            "date": d_str,
            "customer": "",
            "adjustment": 0.0,
            "paid": False,
            "entries": []
        }
        return bill_id

    def _active_bill(self):
        if self.current_bill_id not in self.bills:
            self._ensure_initial_bill()
        return self.bills[self.current_bill_id]

    def _load_data(self):
        source_file = DATA_FILE if os.path.exists(DATA_FILE) else None
        is_legacy = False
        if not source_file:
            for legacy in LEGACY_DATA_FILES:
                if os.path.exists(legacy):
                    source_file = legacy
                    is_legacy = True
                    break
        if not source_file:
            return

        try:
            with open(source_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            if isinstance(data.get("settings"), dict):
                merged = DEFAULT_SETTINGS.copy()
                merged.update(data["settings"])
                self.settings = merged
            if isinstance(data.get("materials"), dict) and data["materials"]:
                self.materials = {k: float(v) for k, v in data["materials"].items()}
            if isinstance(data.get("material_usage"), dict):
                self.material_usage = data["material_usage"]

            if data.get("schema_version") in (4, 5) and isinstance(data.get("bills"), dict):
                self.bills = data["bills"]
                self.daily_token_counters = data.get("daily_token_counters", {})
                # Ensure all required keys exist on loaded bills
                for bid, b in self.bills.items():
                    b.setdefault("id", bid)
                    b.setdefault("token", 1)
                    b.setdefault("name", f"Bill {b['token']}")
                    b.setdefault("date", self.day_date)
                    b.setdefault("customer", "")
                    b.setdefault("adjustment", 0.0)
                    b.setdefault("paid", False)
                    b.setdefault("entries", [])
            elif isinstance(data.get("bills"), dict):
                # Seamlessly migrate v1/v2/v3 bills to v4 Token schema!
                old_bills = data["bills"]
                old_dates = data.get("tab_dates", {})
                old_meta = data.get("tab_meta", {})
                for old_name, old_entries in old_bills.items():
                    d_str = old_dates.get(old_name, self.day_date)
                    # Convert legacy "Day-YYYY-MM-DD" names cleanly to "Bill 1", etc.
                    clean_name = None if old_name.startswith("Day-") else old_name
                    bid = self._create_bill_record(name=clean_name, date_str=d_str)
                    meta = old_meta.get(old_name, {}) if isinstance(old_meta.get(old_name), dict) else {}
                    self.bills[bid]["customer"] = meta.get("customer", "")
                    self.bills[bid]["adjustment"] = float(meta.get("adjustment", 0.0))
                    # Keep structured dict entries
                    valid_entries = [e for e in old_entries if isinstance(e, dict)]
                    self.bills[bid]["entries"] = valid_entries
                self._save_data()
        except Exception:
            self.materials = DEFAULT_MATERIALS.copy()

    def _save_data(self):
        try:
            payload = {
                "schema_version": 5,
                "settings": self.settings,
                "materials": self.materials,
                "bills": self.bills,
                "daily_token_counters": self.daily_token_counters,
                "material_usage": self.material_usage
            }
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=4, ensure_ascii=False)
        except Exception:
            pass

    def _ensure_initial_bill(self):
        today = datetime.now().strftime("%Y-%m-%d")
        self.day_date = today
        today_ids = [bid for bid, b in self.bills.items() if b.get("date") == today]
        if not today_ids:
            new_id = self._create_bill_record(date_str=today)  # Automatically "Bill 1" with Token #1!
            self._save_data()
            self.current_bill_id = new_id
        elif not self.current_bill_id or self.current_bill_id not in self.bills:
            self.current_bill_id = today_ids[-1]

    # ================= UI HELPERS =================
    def set_status(self, txt, error=False):
        self.status_lbl.text = txt
        color = [0.94, 0.35, 0.35, 1] if error else [0.25, 0.85, 0.50, 1]
        self.status_lbl.color = color
        self.status_dot.dot_color = color

    def _get_active_rate(self):
        if self.custom_rate is not None:
            return self.custom_rate
        return self.materials.get(self.selected_material, 0.0)

    def _compute_bill_totals(self, bill_id):
        bill = self.bills.get(bill_id)
        if not bill:
            return 0.0, 0.0, 0.0, 0.0
        entries = bill.get("entries", [])
        subtotal = sum(float(e.get("price", 0.0)) for e in entries if isinstance(e, dict))
        total_wt = sum(float(e.get("weight", 0.0)) for e in entries if isinstance(e, dict))
        adj = float(bill.get("adjustment", 0.0))
        grand = round(subtotal + adj, 2)
        return round(subtotal, 2), round(total_wt, 2), round(adj, 2), grand

    def _refresh_bill_selector_button(self):
        bill = self._active_bill()
        token = bill.get("token", 1)
        bname = bill.get("name", f"Bill {token}")
        is_paid = bool(bill.get("paid", False))
        entries = bill.get("entries", [])
        _, wt, _, grand = self._compute_bill_totals(self.current_bill_id)

        self.bill_selector_btn.token_pill.text = f"#{token}"
        self.bill_selector_btn.token_pill.pill_color = [0.13, 0.65, 0.42, 1] if is_paid else [0.15, 0.39, 0.92, 1]
        self.bill_selector_btn.border_color = [0.13, 0.65, 0.42, 1] if is_paid else [0.23, 0.51, 0.96, 1]

        paid_tag = " [PAID]" if is_paid else ""
        self.bill_selector_btn.name_lbl.text = f"{bname}{paid_tag}"
        self.bill_selector_btn.sub_lbl.text = (
            f"{len(entries)} items | {wt:g}kg | [color=#4ADE80][b]₹{grand:,.2f}[/b][/color]"
        )

        # Update bill paid toggle button
        if is_paid:
            self.paid_toggle_btn.text = "PAID"
            self.paid_toggle_btn.bg_color = (0.13, 0.65, 0.42, 1)
        else:
            self.paid_toggle_btn.text = "OPEN"
            self.paid_toggle_btn.bg_color = (0.55, 0.36, 0.14, 1)

    def _refresh_material_selector_button(self):
        mat = self.selected_material
        if mat in self.materials:
            cat = get_material_category(mat)
            cat_col = CATEGORY_COLORS.get(cat, [0.23, 0.51, 0.96, 1])
            self.mat_selector_btn.accent_color = cat_col
            self.mat_selector_btn.border_color = cat_col
            self.mat_selector_btn.name_lbl.text = mat
            self.mat_selector_btn.sub_lbl.text = f"{cat} | Tap to change material"
            rt = self._get_active_rate()
            if self.custom_rate is not None:
                self.rate_btn.text = f"₹{rt:g}*"
                self.rate_btn.bg_color = (0.78, 0.45, 0.12, 1)
            else:
                self.rate_btn.text = f"₹{rt:g}/kg"
                self.rate_btn.bg_color = (0.16, 0.28, 0.45, 1)
        else:
            self.mat_selector_btn.accent_color = [0.38, 0.65, 0.98, 1]
            self.mat_selector_btn.border_color = [0.25, 0.35, 0.48, 1]
            self.mat_selector_btn.name_lbl.text = "Select Material"
            self.mat_selector_btn.sub_lbl.text = "Tap to browse categories or search"
            self.rate_btn.text = "₹0/kg"
            self.rate_btn.bg_color = (0.16, 0.28, 0.45, 1)

    def _refresh_today_pill(self):
        today = datetime.now().strftime("%Y-%m-%d")
        day_total = 0.0
        for bid, bill in self.bills.items():
            if bill.get("date") == today:
                _, _, _, grand = self._compute_bill_totals(bid)
                day_total += grand
        self.today_pill.text = f"Today: ₹{day_total:,.0f}"

    def _rebuild_favorite_chips(self):
        self.fav_grid.clear_widgets()
        favs = [m for m in self.settings.get("favorites", []) if m in self.materials]
        ranked = sorted(self.materials.keys(), key=lambda m: -self.material_usage.get(m, 0))
        for m in ranked:
            if len(favs) >= 6:
                break
            if m not in favs:
                favs.append(m)
        for mat in favs[:6]:
            rt = self.materials[mat]
            is_sel = (mat == self.selected_material)
            btn = ChipButton(
                text=f"{mat} (₹{rt:g})",
                bg_color=(0.15, 0.39, 0.92, 1) if is_sel else (0.16, 0.21, 0.28, 1)
            )
            btn.bind(on_press=lambda inst, name=mat: self._select_material(name))
            self.fav_grid.add_widget(btn)

    def _toggle_favorite_material(self, mat_name):
        favs = [m for m in self.settings.get("favorites", []) if m in self.materials]
        if mat_name in favs:
            favs.remove(mat_name)
            self.set_status(f"Unpinned {mat_name} from quick chips")
        else:
            if len(favs) >= 6:
                favs.pop()
            favs.insert(0, mat_name)
            self.set_status(f"Pinned {mat_name} to quick chips")
        self.settings["favorites"] = favs
        self._save_data()
        self._rebuild_favorite_chips()

    def _select_material(self, mat_name):
        if mat_name in self.materials:
            self.selected_material = mat_name
            self.custom_rate = None
            self._refresh_material_selector_button()
            self._rebuild_favorite_chips()
            self._update_weight_display()
            self.set_status(f"Selected {mat_name} (₹{self.materials[mat_name]:g}/kg)")

    def _update_weight_display(self):
        gross = 0.0
        if self.weight_str:
            try:
                gross = float(self.weight_str)
            except ValueError:
                gross = 0.0
        net = max(0.0, round(gross - self.tare_weight, 3))
        if self.tare_weight > 0:
            self.weight_lbl.text = f"Net: {net:g} kg"
            self.tare_sub_lbl.text = f"Gross: {gross:g} kg  -  Tare: {self.tare_weight:g} kg"
            self.tare_btn.bg_color = (0.85, 0.45, 0.10, 1)
        else:
            w_text = self.weight_str if self.weight_str else "0"
            self.weight_lbl.text = f"Weight: {w_text} kg"
            self.tare_sub_lbl.text = "Tare: 0 kg  |  Tap Tare to deduct sack"
            self.tare_btn.bg_color = (0.35, 0.40, 0.48, 1)

        if self.selected_material in self.materials and net > 0:
            est = round(net * self._get_active_rate(), 2)
            self.preview_lbl.text = f"₹{est:.2f}"
        else:
            self.preview_lbl.text = "₹0.00"

    def _format_entry(self, item):
        if isinstance(item, dict):
            return f"{item['material']}: {item['weight']:.2f}kg x ₹{item['rate']:g} = ₹{item['price']:.2f}"
        return str(item)

    def _refresh_bill_view(self):
        self.bill_list.clear_widgets()
        bill = self._active_bill()
        entries = bill.get("entries", [])
        subtotal, total_wt, adj, grand = self._compute_bill_totals(self.current_bill_id)

        self.bill_head_lbl.text = f"TOKEN #{bill['token']} ITEMS ({len(entries)})"
        self.bill_wt_lbl.text = f"Weight: {total_wt:.2f} kg"
        if adj != 0:
            sign = "+" if adj > 0 else "-"
            self.total_lbl.text = f"Total: ₹{grand:.2f} ({sign}₹{abs(adj):g})"
        else:
            self.total_lbl.text = f"Total: ₹{grand:.2f}"

        self._refresh_bill_selector_button()
        self._refresh_today_pill()

        if not entries:
            self.bill_list.add_widget(Label(
                text="No items in this bill yet.",
                color=(0.58, 0.64, 0.72, 1),
                font_size=sp(13),
                size_hint_y=None,
                height=dp(44)
            ))
            return

        for idx, item in enumerate(entries):
            row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
            lbl = Label(
                text=f"{idx + 1}. {self._format_entry(item)}",
                color=(0.92, 0.94, 0.96, 1),
                font_size=sp(13),
                halign='left',
                valign='middle'
            )
            lbl.bind(size=lambda x, y: x.setter('text_size')(x, (x.width, None)))
            del_btn = NiceButton(
                text="X",
                size_hint_x=None,
                width=dp(32),
                bg_color=(0.75, 0.22, 0.22, 1),
                font_size=sp(13)
            )
            del_btn.bind(on_press=lambda inst, i=idx: self.delete_item(i))
            row.add_widget(lbl)
            row.add_widget(del_btn)
            self.bill_list.add_widget(row)

    # ================= MATERIAL PICKER WITH FAVORITE PINNING =================
    def popup_material_picker(self, instance):
        content = PopupContent(padding=dp(12), spacing=dp(10))

        search_row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        search_in = NiceInput(hint_text="Search material (Copper, Paper, Plastic...)")
        clr_search = NiceButton(text="Clear", size_hint_x=None, width=dp(58), bg_color=(0.30, 0.36, 0.46, 1), font_size=sp(12))
        search_row.add_widget(search_in)
        search_row.add_widget(clr_search)
        content.add_widget(search_row)

        categories = ["All", "Metals", "Plastic", "Paper", "E-Waste", "Other"]
        active_cat = ["All"]
        cat_grid = GridLayout(cols=3, spacing=dp(6), size_hint_y=None, height=dp(68))
        cat_buttons = {}
        content.add_widget(cat_grid)

        scroll = ScrollView()
        tile_grid = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, padding=[0, dp(2)])
        tile_grid.bind(minimum_height=tile_grid.setter('height'))
        scroll.add_widget(tile_grid)
        content.add_widget(scroll)

        foot = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        edit_rt_btn = NiceButton(text="Edit / Add Rates", bg_color=(0.82, 0.52, 0.16, 1), font_size=sp(13))
        close_btn = NiceButton(text="Close", size_hint_x=0.45, bg_color=(0.35, 0.40, 0.48, 1), font_size=sp(13))
        foot.add_widget(edit_rt_btn)
        foot.add_widget(close_btn)
        content.add_widget(foot)

        popup = make_popup("Select Material (Tap Pin to Favorite)", content, size_hint=(0.95, 0.86))
        close_btn.bind(on_press=popup.dismiss)
        edit_rt_btn.bind(on_press=lambda *_: (popup.dismiss(), self.request_rate_access(self.popup_edit_rates)))

        def refresh_cat_buttons():
            for cname, btn in cat_buttons.items():
                if cname == active_cat[0]:
                    btn.bg_color = CATEGORY_COLORS.get(cname, [0.23, 0.51, 0.96, 1]) if cname != "All" else [0.23, 0.51, 0.96, 1]
                else:
                    btn.bg_color = [0.16, 0.21, 0.28, 1]

        def populate_tiles(*_):
            tile_grid.clear_widgets()
            q = search_in.text.strip().lower()
            cat_filter = active_cat[0]
            favs = set(self.settings.get("favorites", []))
            matches = []
            for m_name, m_rate in self.materials.items():
                m_cat = get_material_category(m_name)
                if cat_filter != "All" and m_cat != cat_filter:
                    continue
                if q and q not in m_name.lower() and q not in m_cat.lower():
                    continue
                matches.append((m_name, m_rate, m_cat))

            if not matches:
                tile_grid.add_widget(Label(
                    text="No materials found",
                    size_hint_y=None,
                    height=dp(44),
                    color=(0.6, 0.65, 0.72, 1)
                ))
                return

            for m_name, m_rate, m_cat in matches:
                is_sel = (m_name == self.selected_material)
                is_fav = (m_name in favs)
                accent = CATEGORY_COLORS.get(m_cat, [0.23, 0.51, 0.96, 1])

                box = MaterialTileBox(
                    bg_color=[0.14, 0.29, 0.55, 1] if is_sel else [0.14, 0.20, 0.28, 1],
                    border_color=[0.38, 0.65, 0.98, 1] if is_sel else [0.22, 0.28, 0.37, 1],
                    accent_color=accent
                )
                pick_btn = Button(
                    text=f"[b]{m_name}[/b]\n[size=11sp][color=#4ADE80]₹{m_rate:g}/kg[/color] [color=#94A3B8]({m_cat})[/color][/size]",
                    markup=True,
                    halign='left',
                    valign='middle',
                    shorten=True,
                    shorten_from='right',
                    background_normal='',
                    background_color=(0, 0, 0, 0),
                    color=(1, 1, 1, 1)
                )
                pick_btn.bind(size=lambda w, s: setattr(w, 'text_size', (s[0], s[1])))
                pick_btn.bind(on_press=lambda inst, nm=m_name: (self._select_material(nm), popup.dismiss()))

                pin_btn = NiceButton(
                    text="PIN" if is_fav else "+",
                    size_hint=(None, None),
                    size=(dp(32), dp(26)),
                    pos_hint={'center_y': 0.5},
                    bg_color=(0.85, 0.55, 0.08, 1) if is_fav else (0.22, 0.28, 0.38, 1),
                    font_size=sp(10)
                )
                pin_btn.bind(on_press=lambda inst, nm=m_name: (self._toggle_favorite_material(nm), populate_tiles()))

                box.add_widget(pick_btn)
                box.add_widget(pin_btn)
                tile_grid.add_widget(box)

        for cname in categories:
            cbtn = ChipButton(text=cname, font_size=sp(12))
            cbtn.bind(on_press=lambda inst, c=cname: (active_cat.__setitem__(0, c), refresh_cat_buttons(), populate_tiles()))
            cat_buttons[cname] = cbtn
            cat_grid.add_widget(cbtn)

        search_in.bind(text=populate_tiles)
        clr_search.bind(on_press=lambda *_: setattr(search_in, 'text', ""))
        refresh_cat_buttons()
        populate_tiles()
        popup.open()

    # ================= TOKEN BILL SWITCHER & MANAGER MODAL =================
    def popup_bill_switcher(self, instance):
        content = PopupContent(padding=dp(12), spacing=dp(8))

        # 1. Quick Create Bill Bar
        create_row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        new_name_in = NiceInput(hint_text="New bill name (blank = Bill #)")
        create_btn = NiceButton(text="+ Create", size_hint_x=None, width=dp(84), bg_color=(0.13, 0.65, 0.42, 1), font_size=sp(13))
        create_row.add_widget(new_name_in)
        create_row.add_widget(create_btn)
        content.add_widget(create_row)

        # 2. Search + Filter Bar (Search by Token # or Name)
        search_in = NiceInput(hint_text="Search by Token # (e.g. 2) or Bill/Customer name...", size_hint_y=None, height=dp(38))
        content.add_widget(search_in)

        filter_mode = ["today"]
        filt_row = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(6))
        btn_today = ChipButton(text="Today", bg_color=(0.23, 0.51, 0.96, 1))
        btn_unpaid = ChipButton(text="Open / Unpaid", bg_color=(0.16, 0.21, 0.28, 1))
        btn_all = ChipButton(text="All Bills", bg_color=(0.16, 0.21, 0.28, 1))
        filt_row.add_widget(btn_today)
        filt_row.add_widget(btn_unpaid)
        filt_row.add_widget(btn_all)
        content.add_widget(filt_row)

        # 3. Rich Token Bill Cards
        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=dp(8), size_hint_y=None, padding=[0, dp(2)])
        grid.bind(minimum_height=grid.setter('height'))
        scroll.add_widget(grid)
        content.add_widget(scroll)

        close_btn = NiceButton(text="Close", size_hint_y=None, height=dp(40), bg_color=(0.35, 0.40, 0.48, 1))
        content.add_widget(close_btn)

        popup = make_popup("Bills & Token Numbers", content, size_hint=(0.95, 0.86))
        close_btn.bind(on_press=popup.dismiss)

        def refresh_bills(*_):
            grid.clear_widgets()
            today = datetime.now().strftime("%Y-%m-%d")
            q = search_in.text.strip().lower().lstrip("#")

            btn_today.bg_color = [0.23, 0.51, 0.96, 1] if filter_mode[0] == "today" else [0.16, 0.21, 0.28, 1]
            btn_unpaid.bg_color = [0.85, 0.50, 0.12, 1] if filter_mode[0] == "unpaid" else [0.16, 0.21, 0.28, 1]
            btn_all.bg_color = [0.23, 0.51, 0.96, 1] if filter_mode[0] == "all" else [0.16, 0.21, 0.28, 1]

            # Sort newest date first, then highest token number first
            ordered_ids = sorted(
                self.bills.keys(),
                key=lambda bid: (self.bills[bid].get("date", ""), int(self.bills[bid].get("token", 0))),
                reverse=True
            )

            shown = 0
            for bid in ordered_ids:
                b = self.bills[bid]
                b_date = b.get("date", today)
                b_token = b.get("token", 1)
                b_name = b.get("name", f"Bill {b_token}")
                b_cust = b.get("customer", "")
                is_paid = bool(b.get("paid", False))

                if filter_mode[0] == "today" and b_date != today:
                    continue
                if filter_mode[0] == "unpaid" and is_paid:
                    continue
                if q:
                    haystack = f"{b_token} {b_name} {b_cust} {b_date}".lower()
                    if q not in haystack:
                        continue

                shown += 1
                is_active = (bid == self.current_bill_id)
                _, wt, _, grand = self._compute_bill_totals(bid)
                cnt = len(b.get("entries", []))
                date_badge = "Today" if b_date == today else b_date
                status_str = "[color=#4ADE80]PAID[/color]" if is_paid else "[color=#FBBF24]OPEN[/color]"

                sub_parts = [status_str, date_badge, f"{cnt} items", f"{wt:g}kg"]
                if b_cust:
                    sub_parts.insert(1, b_cust)
                sub_line = " | ".join(sub_parts)

                card = BillCardBox(
                    bg_color=[0.13, 0.26, 0.48, 1] if is_active else [0.14, 0.20, 0.28, 1],
                    border_color=[0.38, 0.65, 0.98, 1] if is_active else [0.22, 0.28, 0.37, 1]
                )

                tok_pill = TokenPill(
                    text=f"#{b_token}",
                    pill_color=[0.13, 0.65, 0.42, 1] if is_paid else [0.15, 0.39, 0.92, 1]
                )

                info_btn = Button(
                    text=(
                        f"[b]{b_name}[/b]  [color=#4ADE80][b]₹{grand:,.2f}[/b][/color]\n"
                        f"[size=11sp][color=#94A3B8]{sub_line}[/color][/size]"
                    ),
                    markup=True,
                    halign='left',
                    valign='middle',
                    shorten=True,
                    shorten_from='right',
                    background_normal='',
                    background_color=(0, 0, 0, 0),
                    color=(1, 1, 1, 1)
                )
                info_btn.bind(size=lambda w, s: setattr(w, 'text_size', (s[0], s[1])))
                info_btn.bind(on_press=lambda inst, target_id=bid: (self.switch_bill(target_id), popup.dismiss()))

                ren_btn = NiceButton(
                    text="Edit",
                    size_hint_x=None,
                    width=dp(44),
                    bg_color=(0.28, 0.36, 0.50, 1),
                    font_size=sp(11)
                )
                ren_btn.bind(on_press=lambda inst, target_id=bid: self.popup_rename_bill(target_id, on_done=refresh_bills))

                del_btn = NiceButton(
                    text="X",
                    size_hint_x=None,
                    width=dp(34),
                    bg_color=(0.76, 0.22, 0.22, 1),
                    font_size=sp(12)
                )
                del_btn.bind(on_press=lambda inst, target_id=bid: delete_bill(target_id))

                card.add_widget(tok_pill)
                card.add_widget(info_btn)
                card.add_widget(ren_btn)
                card.add_widget(del_btn)
                grid.add_widget(card)

            if shown == 0:
                grid.add_widget(Label(
                    text="No matching bills found.",
                    size_hint_y=None,
                    height=dp(42),
                    color=(0.6, 0.65, 0.72, 1)
                ))

        def create_custom(_):
            nm = new_name_in.text.strip()
            new_id = self._create_bill_record(name=nm if nm else None)
            self._save_data()
            self.switch_bill(new_id)
            new_name_in.text = ""
            b = self.bills[new_id]
            self.set_status(f"Created Token #{b['token']} - {b['name']}")
            refresh_bills()

        def delete_bill(bid):
            if len(self.bills) <= 1:
                self.set_status("Cannot delete the last bill", error=True)
                return
            if bid in self.bills:
                removed = self.bills.pop(bid)
                self._save_data()
                if self.current_bill_id == bid:
                    fallback = list(self.bills.keys())[-1]
                    self.switch_bill(fallback)
                refresh_bills()
                self.set_status(f"Deleted Token #{removed.get('token')} ({removed.get('name')})")

        btn_today.bind(on_press=lambda *_: (filter_mode.__setitem__(0, "today"), refresh_bills()))
        btn_unpaid.bind(on_press=lambda *_: (filter_mode.__setitem__(0, "unpaid"), refresh_bills()))
        btn_all.bind(on_press=lambda *_: (filter_mode.__setitem__(0, "all"), refresh_bills()))
        search_in.bind(text=refresh_bills)
        create_btn.bind(on_press=create_custom)
        refresh_bills()
        popup.open()

    def popup_rename_bill(self, bill_id, on_done=None):
        bill = self.bills.get(bill_id)
        if not bill:
            return
        token = bill.get("token", 1)
        old_name = bill.get("name", f"Bill {token}")

        content = PopupContent(padding=dp(16), spacing=dp(10))
        content.add_widget(Label(
            text=f"Rename Token #{token} (Token #{token} stays locked):",
            size_hint_y=None,
            height=dp(26),
            color=(0.92, 0.95, 1, 1)
        ))
        ren_in = NiceInput(text=old_name, hint_text="e.g. Ram's Bill", size_hint_y=None, height=dp(42))
        btn_row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        save_btn = NiceButton(text="Save Name", bg_color=(0.23, 0.51, 0.96, 1))
        reset_btn = NiceButton(text=f"Reset Bill {token}", bg_color=(0.35, 0.40, 0.48, 1))
        btn_row.add_widget(save_btn)
        btn_row.add_widget(reset_btn)
        content.add_widget(ren_in)
        content.add_widget(btn_row)

        popup = make_popup(f"Rename Token #{token}", content, size_hint=(0.88, 0.34))

        def do_save(_):
            new_name = ren_in.text.strip() or f"Bill {token}"
            bill["name"] = new_name
            self._save_data()
            self._refresh_bill_view()
            self.set_status(f"Token #{token} renamed to '{new_name}'")
            popup.dismiss()
            if on_done:
                on_done()

        def do_reset(_):
            bill["name"] = f"Bill {token}"
            self._save_data()
            self._refresh_bill_view()
            self.set_status(f"Token #{token} reset to 'Bill {token}'")
            popup.dismiss()
            if on_done:
                on_done()

        save_btn.bind(on_press=do_save)
        reset_btn.bind(on_press=do_reset)
        popup.open()

    # ================= UPGRADED ROUND ₹ & ADJUSTMENT MODAL =================
    def popup_adjustment(self, instance):
        bill = self._active_bill()
        subtotal, _, current_adj, _ = self._compute_bill_totals(self.current_bill_id)

        content = PopupContent(padding=dp(14), spacing=dp(10))

        # Live Calculation Preview Card
        preview_box = DisplayBox(orientation='vertical', size_hint_y=None, height=dp(72), spacing=dp(2))
        sub_lbl = Label(
            text=f"Subtotal: ₹{subtotal:.2f}",
            font_size=sp(13),
            color=(0.75, 0.80, 0.88, 1),
            halign='center',
            valign='middle'
        )
        final_lbl = Label(
            text=f"Final Payable: ₹{subtotal + current_adj:.2f}",
            font_size=sp(18),
            bold=True,
            color=(0.25, 0.85, 0.50, 1),
            halign='center',
            valign='middle'
        )
        preview_box.add_widget(sub_lbl)
        preview_box.add_widget(final_lbl)
        content.add_widget(preview_box)

        # Manual Adjustment Input
        adj_in = NiceInput(
            text=f"{current_adj:g}" if current_adj != 0 else "0",
            hint_text="Adjustment (+ or - ₹)",
            size_hint_y=None,
            height=dp(42)
        )
        content.add_widget(adj_in)

        def update_preview(*_):
            try:
                val = float(adj_in.text) if adj_in.text.strip() not in ("", "-", "+") else 0.0
            except ValueError:
                val = 0.0
            final_val = round(subtotal + val, 2)
            sign = "+" if val >= 0 else "-"
            sub_lbl.text = f"Subtotal: ₹{subtotal:.2f}  |  Adj: {sign}₹{abs(val):.2f}"
            final_lbl.text = f"Final Payable: ₹{final_val:.2f}"

        adj_in.bind(text=update_preview)

        # Section 1: Exact Target Rounding (2x2 Grid showing exact resulting ₹!)
        content.add_widget(SectionLabel(text="SMART ROUNDING (TO NEAREST ₹5 OR ₹10)"))
        t_d5, d_d5 = compute_round_target(subtotal, 5, "down")
        t_u5, d_u5 = compute_round_target(subtotal, 5, "up")
        t_d10, d_d10 = compute_round_target(subtotal, 10, "down")
        t_u10, d_u10 = compute_round_target(subtotal, 10, "up")

        round_grid = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(96))
        round_defs = [
            (f"Down ₹5 -> ₹{t_d5:g} ({d_d5:+g})", d_d5, (0.20, 0.30, 0.44, 1)),
            (f"Up ₹5 -> ₹{t_u5:g} ({d_u5:+g})", d_u5, (0.16, 0.36, 0.34, 1)),
            (f"Down ₹10 -> ₹{t_d10:g} ({d_d10:+g})", d_d10, (0.20, 0.30, 0.44, 1)),
            (f"Up ₹10 -> ₹{t_u10:g} ({d_u10:+g})", d_u10, (0.16, 0.36, 0.34, 1)),
        ]
        for label_txt, diff_val, col in round_defs:
            rb = NiceButton(text=label_txt, bg_color=col, font_size=sp(12))
            rb.bind(on_press=lambda inst, dv=diff_val: setattr(adj_in, 'text', f"{dv:g}"))
            round_grid.add_widget(rb)
        content.add_widget(round_grid)

        # Section 2: Quick Flat +/- Rupee Adjustments
        content.add_widget(SectionLabel(text="QUICK +/- ADJUSTMENT"))
        flat_row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))

        def nudge_adj(delta):
            try:
                cur = float(adj_in.text) if adj_in.text.strip() not in ("", "-", "+") else 0.0
            except ValueError:
                cur = 0.0
            adj_in.text = f"{round(cur + delta, 2):g}"

        for f_txt, f_delta, f_col in [
            ("-₹10", -10, (0.58, 0.22, 0.24, 1)),
            ("-₹5", -5, (0.58, 0.22, 0.24, 1)),
            ("+₹5", 5, (0.16, 0.45, 0.32, 1)),
            ("+₹10", 10, (0.16, 0.45, 0.32, 1)),
        ]:
            fb = NiceButton(text=f_txt, bg_color=f_col, font_size=sp(12))
            fb.bind(on_press=lambda inst, d=f_delta: nudge_adj(d))
            flat_row.add_widget(fb)
        reset_btn = ChipButton(text="Reset")
        reset_btn.bind(on_press=lambda *_: setattr(adj_in, 'text', "0"))
        flat_row.add_widget(reset_btn)
        content.add_widget(flat_row)

        # Apply / Cancel Row
        act_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        save_btn = NiceButton(text="Apply Adjustment", bg_color=(0.13, 0.65, 0.42, 1), size_hint_x=0.68)
        cancel_btn = NiceButton(text="Cancel", bg_color=(0.35, 0.40, 0.48, 1), size_hint_x=0.32)
        act_row.add_widget(save_btn)
        act_row.add_widget(cancel_btn)
        content.add_widget(act_row)

        popup = make_popup(f"Round / Adjust Token #{bill['token']}", content, size_hint=(0.94, 0.72))
        cancel_btn.bind(on_press=popup.dismiss)

        def do_save(_):
            try:
                raw = adj_in.text.strip()
                val = float(raw) if raw not in ("", "-", "+") else 0.0
                bill["adjustment"] = round(val, 2)
                self._save_data()
                self._refresh_bill_view()
                self.set_status(f"Token #{bill['token']} adjusted by ₹{val:+.2f} (Final: ₹{subtotal + val:.2f})")
                popup.dismiss()
            except ValueError:
                self.set_status("Invalid adjustment amount", error=True)

        save_btn.bind(on_press=do_save)
        update_preview()
        popup.open()

    # ================= CALCULATOR CALLBACKS =================
    def numpad_input(self, instance):
        ch = instance.text
        if ch == "." and "." in self.weight_str:
            return
        if ch == "." and not self.weight_str:
            self.weight_str = "0."
        elif ch == "00" and not self.weight_str:
            return
        else:
            self.weight_str += ch
        self._update_weight_display()

    def quick_add_weight(self, amount):
        try:
            current = float(self.weight_str) if self.weight_str else 0.0
        except ValueError:
            current = 0.0
        updated = round(current + amount, 3)
        self.weight_str = f"{updated:g}"
        self._update_weight_display()

    def clear_input(self, instance):
        self.weight_str = ""
        self._update_weight_display()

    def backspace(self, instance):
        self.weight_str = self.weight_str[:-1]
        self._update_weight_display()

    def popup_tare(self, instance):
        content = PopupContent(padding=dp(16), spacing=dp(10))
        content.add_widget(Label(
            text="Deduct sack / container weight (kg):",
            size_hint_y=None,
            height=dp(26),
            color=(0.9, 0.93, 0.98, 1)
        ))
        tare_in = NiceInput(
            text=f"{self.tare_weight:g}" if self.tare_weight > 0 else "",
            hint_text="e.g. 0.5 or 1.2",
            input_filter='float',
            size_hint_y=None,
            height=dp(42)
        )
        preset_row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
        for val in [0.0, 0.2, 0.5, 1.0, 2.0]:
            pb = ChipButton(text=f"{val:g}kg")
            pb.bind(on_press=lambda inst, v=val: setattr(tare_in, 'text', f"{v:g}"))
            preset_row.add_widget(pb)

        btn_row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        apply_btn = NiceButton(text="Apply Tare", bg_color=(0.13, 0.65, 0.42, 1))
        reset_btn = NiceButton(text="Reset (0)", bg_color=(0.75, 0.22, 0.22, 1))
        btn_row.add_widget(apply_btn)
        btn_row.add_widget(reset_btn)

        content.add_widget(tare_in)
        content.add_widget(preset_row)
        content.add_widget(btn_row)

        popup = make_popup("Tare Weight Deduction", content, size_hint=(0.88, 0.40))

        def do_apply(_):
            try:
                val = float(tare_in.text) if tare_in.text.strip() else 0.0
                self.tare_weight = max(0.0, round(val, 3))
                self._update_weight_display()
                self.set_status(f"Tare weight set to {self.tare_weight:g} kg")
                popup.dismiss()
            except ValueError:
                self.set_status("Invalid tare value", error=True)

        def do_reset(_):
            self.tare_weight = 0.0
            self._update_weight_display()
            self.set_status("Tare weight cleared")
            popup.dismiss()

        apply_btn.bind(on_press=do_apply)
        reset_btn.bind(on_press=do_reset)
        popup.open()

    def popup_custom_rate(self, instance):
        mat = self.selected_material
        if mat not in self.materials:
            self.set_status("Select a material first to override rate", error=True)
            return
        content = PopupContent(padding=dp(16), spacing=dp(10))
        default_rt = self.materials[mat]
        content.add_widget(Label(
            text=f"One-time rate override for {mat}\n(Standard rate: ₹{default_rt:g}/kg)",
            size_hint_y=None,
            height=dp(44),
            halign='center',
            color=(0.9, 0.93, 0.98, 1)
        ))
        rt_in = NiceInput(
            text=f"{self._get_active_rate():g}",
            hint_text="Custom ₹/kg for this entry",
            input_filter='float',
            size_hint_y=None,
            height=dp(42)
        )
        btn_row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        set_btn = NiceButton(text="Use Rate", bg_color=(0.23, 0.51, 0.96, 1))
        std_btn = NiceButton(text="Standard", bg_color=(0.35, 0.40, 0.48, 1))
        btn_row.add_widget(set_btn)
        btn_row.add_widget(std_btn)
        content.add_widget(rt_in)
        content.add_widget(btn_row)

        popup = make_popup("Quick Rate Override", content, size_hint=(0.86, 0.36))

        def apply_custom(_):
            try:
                val = float(rt_in.text)
                if val < 0:
                    raise ValueError
                self.custom_rate = val
                self._refresh_material_selector_button()
                self._update_weight_display()
                self.set_status(f"One-time rate ₹{val:g}/kg active for {mat}")
                popup.dismiss()
            except ValueError:
                self.set_status("Invalid custom rate", error=True)

        def restore_std(_):
            self.custom_rate = None
            self._refresh_material_selector_button()
            self._update_weight_display()
            self.set_status(f"Restored standard rate for {mat}")
            popup.dismiss()

        set_btn.bind(on_press=apply_custom)
        std_btn.bind(on_press=restore_std)
        popup.open()

    def add_item(self, instance):
        # If calendar day changed while app stayed open, start fresh Day Token #1
        current_date = datetime.now().strftime("%Y-%m-%d")
        if current_date != self.day_date:
            self.day_date = current_date
            if not any(b.get("date") == current_date for b in self.bills.values()):
                self._create_bill_record(date_str=current_date)

        material = self.selected_material
        if material not in self.materials:
            self.set_status("Please select a material first", error=True)
            return

        if not self.weight_str:
            self.set_status("Enter weight first", error=True)
            return

        try:
            gross = float(self.weight_str)
            weight = round(gross - self.tare_weight, 3)
            if weight <= 0:
                self.set_status("Net weight must be greater than 0", error=True)
                return
            rate = self._get_active_rate()
            price = round(rate * weight, 2)
            entry = {
                "material": material,
                "weight": weight,
                "gross": gross,
                "tare": self.tare_weight,
                "rate": rate,
                "price": price,
                "time": datetime.now().strftime("%H:%M")
            }
            bill = self._active_bill()
            bill["entries"].append(entry)
            self.material_usage[material] = self.material_usage.get(material, 0) + 1
            self._save_data()
            self._refresh_bill_view()
            self.clear_input(None)
            if self.custom_rate is not None:
                self.custom_rate = None
                self._refresh_material_selector_button()
            self.set_status(f"Added to #{bill['token']}: {material} ({weight:g}kg x ₹{rate:g}) = ₹{price:.2f}")
        except ValueError:
            self.set_status("Invalid weight input", error=True)

    def delete_item(self, index):
        bill = self._active_bill()
        entries = bill.get("entries", [])
        if 0 <= index < len(entries):
            removed = entries.pop(index)
            self.last_removed = (self.current_bill_id, index, removed)
            self._save_data()
            self._refresh_bill_view()
            name = removed["material"] if isinstance(removed, dict) else "Item"
            self.set_status(f"Removed {name} (Tap Undo to restore)")

    def undo_last_delete(self, instance):
        if not self.last_removed:
            self.set_status("Nothing to undo", error=True)
            return
        bid, idx, item = self.last_removed
        if bid in self.bills:
            entries = self.bills[bid]["entries"]
            entries.insert(min(idx, len(entries)), item)
            self.last_removed = None
            self._save_data()
            if bid == self.current_bill_id:
                self._refresh_bill_view()
            self.set_status(f"Restored {item.get('material', 'item')}")

    def toggle_active_bill_paid(self, instance):
        bill = self._active_bill()
        bill["paid"] = not bool(bill.get("paid", False))
        self._save_data()
        self._refresh_bill_selector_button()
        state_txt = "PAID" if bill["paid"] else "OPEN"
        self.set_status(f"Token #{bill['token']} ({bill['name']}) marked as {state_txt}")

    def confirm_clear_bill(self, instance):
        bill = self._active_bill()
        entries = bill.get("entries", [])
        if not entries:
            self.set_status("Bill is already empty", error=True)
            return
        content = PopupContent(padding=dp(16), spacing=dp(12))
        content.add_widget(Label(
            text=f"Clear all {len(entries)} items from Token #{bill['token']} ({bill['name']})?",
            color=(1, 1, 1, 1),
            halign='center'
        ))
        row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        yes_btn = NiceButton(text="Yes, Clear", bg_color=(0.82, 0.22, 0.22, 1))
        no_btn = NiceButton(text="Cancel", bg_color=(0.35, 0.40, 0.48, 1))
        row.add_widget(yes_btn)
        row.add_widget(no_btn)
        content.add_widget(row)

        popup = make_popup("Confirm Clear Bill", content, size_hint=(0.86, 0.30))
        no_btn.bind(on_press=popup.dismiss)

        def do_clear(_):
            bill["entries"] = []
            bill["adjustment"] = 0.0
            bill["paid"] = False
            self._save_data()
            self._refresh_bill_view()
            self.set_status(f"Cleared Token #{bill['token']} ({bill['name']})")
            popup.dismiss()

        yes_btn.bind(on_press=do_clear)
        popup.open()

    # ================= BILL SWITCHING & CREATION =================
    def _on_customer_change(self, instance, value):
        self._active_bill()["customer"] = value.strip()
        self._save_data()

    def switch_bill(self, bill_id):
        if bill_id in self.bills:
            self.current_bill_id = bill_id
            bill = self.bills[bill_id]
            self.customer_in.text = bill.get("customer", "")
            self._refresh_bill_view()
            self.set_status(f"Active: Token #{bill['token']} - {bill['name']}")

    def new_bill(self, instance):
        new_id = self._create_bill_record()
        self._save_data()
        self.switch_bill(new_id)
        b = self.bills[new_id]
        self.set_status(f"Created Token #{b['token']} - {b['name']}")

    # ================= ADMIN SECURITY =================
    def _on_title_tap(self, instance):
        self.title_tap_count += 1
        if self.title_tap_count >= 3:
            self.title_tap_count = 0
            self.request_admin_access(self.popup_admin_hub)
            return
        Clock.schedule_once(lambda dt: setattr(self, 'title_tap_count', 0), 1.0)

    def request_rate_access(self, callback):
        if self.settings.get("pin_lock_rates", True):
            self.request_admin_access(callback)
        else:
            callback()

    def request_admin_access(self, on_success):
        content = PopupContent(padding=dp(18), spacing=dp(10))
        content.add_widget(Label(
            text="Enter Admin PIN",
            size_hint_y=None,
            height=dp(26),
            color=(0.92, 0.95, 1, 1),
            bold=True
        ))
        pin_in = NiceInput(password=True, input_filter='int', hint_text="4-digit PIN", size_hint_y=None, height=dp(42))
        err_lbl = Label(text="", size_hint_y=None, height=dp(20), color=(0.94, 0.35, 0.35, 1), font_size=sp(12))
        btn_row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        unlock_btn = NiceButton(text="Unlock", bg_color=(0.23, 0.51, 0.96, 1))
        cancel_btn = NiceButton(text="Cancel", bg_color=(0.35, 0.40, 0.48, 1))
        btn_row.add_widget(unlock_btn)
        btn_row.add_widget(cancel_btn)

        content.add_widget(pin_in)
        content.add_widget(err_lbl)
        content.add_widget(btn_row)

        popup = make_popup("Admin Security", content, size_hint=(0.82, 0.36))
        cancel_btn.bind(on_press=popup.dismiss)

        def verify(_):
            if pin_in.text == str(self.settings.get("admin_pin", DEFAULT_PIN)):
                popup.dismiss()
                on_success()
            else:
                err_lbl.text = "Incorrect PIN. Try again."
                pin_in.text = ""

        unlock_btn.bind(on_press=verify)
        popup.open()

    def popup_admin_hub(self):
        outer = PopupContent(padding=dp(14), spacing=dp(8))
        scroll = ScrollView()
        content = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(8), padding=[0, dp(2)])
        content.bind(minimum_height=content.setter('height'))
        scroll.add_widget(content)
        outer.add_widget(scroll)

        content.add_widget(SectionLabel(text="SHOP BRANDING (SHOWN ON RECEIPTS)"))
        shop_in = NiceInput(text=self.settings.get("shop_name", "ScrapCalc Pro"), hint_text="Shop Name", size_hint_y=None, height=dp(40))
        sub_in = NiceInput(text=self.settings.get("shop_subtitle", ""), hint_text="Tagline / Address", size_hint_y=None, height=dp(40))
        phone_in = NiceInput(text=self.settings.get("shop_phone", ""), hint_text="Shop Phone Number", size_hint_y=None, height=dp(40))
        content.add_widget(shop_in)
        content.add_widget(sub_in)
        content.add_widget(phone_in)

        content.add_widget(SectionLabel(text="SECURITY SETTINGS"))
        pin_in = NiceInput(text=str(self.settings.get("admin_pin", DEFAULT_PIN)), hint_text="Admin PIN", input_filter='int', size_hint_y=None, height=dp(40))
        lock_state = [bool(self.settings.get("pin_lock_rates", True))]
        lock_btn = NiceButton(
            text=f"Rate Editor PIN Lock: {'ON' if lock_state[0] else 'OFF'}",
            size_hint_y=None,
            height=dp(40),
            bg_color=(0.13, 0.65, 0.42, 1) if lock_state[0] else (0.55, 0.35, 0.15, 1)
        )

        def toggle_lock(_):
            lock_state[0] = not lock_state[0]
            lock_btn.text = f"Rate Editor PIN Lock: {'ON' if lock_state[0] else 'OFF'}"
            lock_btn.bg_color = (0.13, 0.65, 0.42, 1) if lock_state[0] else (0.55, 0.35, 0.15, 1)

        lock_btn.bind(on_press=toggle_lock)
        content.add_widget(pin_in)
        content.add_widget(lock_btn)

        row_tools = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        rates_btn = NiceButton(text="Manage Rates", bg_color=(0.82, 0.52, 0.16, 1))
        reset_btn = NiceButton(text="Reset Default Rates", bg_color=(0.75, 0.22, 0.22, 1))
        row_tools.add_widget(rates_btn)
        row_tools.add_widget(reset_btn)
        content.add_widget(row_tools)

        row_save = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        save_btn = NiceButton(text="Save Settings", bg_color=(0.23, 0.51, 0.96, 1))
        close_btn = NiceButton(text="Close", bg_color=(0.35, 0.40, 0.48, 1))
        row_save.add_widget(save_btn)
        row_save.add_widget(close_btn)
        outer.add_widget(row_save)

        popup = make_popup("Admin Control Center", outer, size_hint=(0.92, 0.84))
        close_btn.bind(on_press=popup.dismiss)
        rates_btn.bind(on_press=lambda *_: (popup.dismiss(), self.popup_edit_rates()))

        def reset_defaults(_):
            self.materials = DEFAULT_MATERIALS.copy()
            self._save_data()
            self._refresh_material_selector_button()
            self._rebuild_favorite_chips()
            self.rates_tile.sub_lbl.text = f"{len(self.materials)} materials"
            self.set_status("Restored all 39 default material rates")

        def save_settings(_):
            sname = shop_in.text.strip() or "ScrapCalc Pro"
            new_pin = pin_in.text.strip() or DEFAULT_PIN
            self.settings["shop_name"] = sname
            self.settings["shop_subtitle"] = sub_in.text.strip()
            self.settings["shop_phone"] = phone_in.text.strip()
            self.settings["admin_pin"] = new_pin
            self.settings["pin_lock_rates"] = lock_state[0]
            self.title_btn.text = sname
            self._save_data()
            self.set_status("Admin settings saved")
            popup.dismiss()

        reset_btn.bind(on_press=reset_defaults)
        save_btn.bind(on_press=save_settings)
        popup.open()

    # ================= RATE EDITOR POPUP =================
    def popup_edit_rates(self):
        outer = PopupContent(padding=dp(14), spacing=dp(8))
        scroll = ScrollView()
        content = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(8), padding=[0, dp(2)])
        content.bind(minimum_height=content.setter('height'))
        scroll.add_widget(content)
        outer.add_widget(scroll)

        content.add_widget(SectionLabel(text="UPDATE / DELETE EXISTING MATERIAL"))
        mat_keys = list(self.materials.keys())
        default_sel = self.selected_material if self.selected_material in self.materials else mat_keys[0]
        mat_spinner = NiceSpinner(text=default_sel, values=mat_keys, size_hint_y=None, height=dp(42))
        rate_input = NiceInput(
            text=f"{self.materials.get(default_sel, 0):g}",
            hint_text="New Rate (₹/kg)",
            input_filter='float',
            size_hint_y=None,
            height=dp(42)
        )
        mat_spinner.bind(text=lambda spn, val: setattr(rate_input, 'text', f"{self.materials.get(val, 0):g}"))

        row_upd = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        update_btn = NiceButton(text="Save Rate", bg_color=(0.13, 0.65, 0.42, 1), size_hint_x=0.65)
        del_mat_btn = NiceButton(text="Delete", bg_color=(0.78, 0.22, 0.22, 1), size_hint_x=0.35)
        row_upd.add_widget(update_btn)
        row_upd.add_widget(del_mat_btn)

        content.add_widget(mat_spinner)
        content.add_widget(rate_input)
        content.add_widget(row_upd)

        content.add_widget(SectionLabel(text="ADD NEW MATERIAL"))
        add_row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        new_name_in = NiceInput(hint_text="Material Name", size_hint_x=0.60)
        new_rate_in = NiceInput(hint_text="Rate", input_filter='float', size_hint_x=0.40)
        add_row.add_widget(new_name_in)
        add_row.add_widget(new_rate_in)
        add_mat_btn = NiceButton(text="Add Material", size_hint_y=None, height=dp(42), bg_color=(0.23, 0.51, 0.96, 1))

        content.add_widget(add_row)
        content.add_widget(add_mat_btn)

        close_btn = NiceButton(text="Close", size_hint_y=None, height=dp(40), bg_color=(0.35, 0.40, 0.48, 1))
        outer.add_widget(close_btn)

        popup = make_popup("Manage Material Rates", outer, size_hint=(0.92, 0.82))
        close_btn.bind(on_press=popup.dismiss)

        def save_rate(_):
            try:
                new_rate = float(rate_input.text)
                mat = mat_spinner.text
                self.materials[mat] = new_rate
                self._save_data()
                self._rebuild_favorite_chips()
                if self.selected_material == mat:
                    self._refresh_material_selector_button()
                    self._update_weight_display()
                self.set_status(f"Updated {mat} to ₹{new_rate:g}/kg")
                popup.dismiss()
            except ValueError:
                self.set_status("Invalid rate value", error=True)

        def delete_material(_):
            if len(self.materials) <= 1:
                self.set_status("Cannot delete the last material", error=True)
                return
            mat = mat_spinner.text
            if mat in self.materials:
                del self.materials[mat]
                self._save_data()
                keys = list(self.materials.keys())
                mat_spinner.values = keys
                mat_spinner.text = keys[0]
                if self.selected_material == mat:
                    self.selected_material = ""
                    self._refresh_material_selector_button()
                    self._update_weight_display()
                self._rebuild_favorite_chips()
                self.rates_tile.sub_lbl.text = f"{len(self.materials)} materials"
                self.set_status(f"Deleted material: {mat}")

        def add_material(_):
            nm = new_name_in.text.strip()
            try:
                rt = float(new_rate_in.text)
                if not nm:
                    self.set_status("Enter a material name", error=True)
                    return
                self.materials[nm] = rt
                self._save_data()
                keys = list(self.materials.keys())
                mat_spinner.values = keys
                self._select_material(nm)
                self.rates_tile.sub_lbl.text = f"{len(self.materials)} materials"
                self.set_status(f"Added {nm} at ₹{rt:g}/kg")
                popup.dismiss()
            except ValueError:
                self.set_status("Invalid rate for new material", error=True)

        update_btn.bind(on_press=save_rate)
        del_mat_btn.bind(on_press=delete_material)
        add_mat_btn.bind(on_press=add_material)
        popup.open()

    # ================= 58MM BLUETOOTH ESC/POS PRINTING =================
    def _refresh_print_button_label(self):
        pw = "58mm" if int(self.settings.get("printer_width", 32)) == 32 else "80mm"
        mode_map = {"android_bt": "Direct BT", "rawbt": "RawBT", "serial": "Serial"}
        mode = self.settings.get("printer_mode", "android_bt")
        m_lbl = mode_map.get(mode, "Direct BT")
        pname = self.settings.get("printer_name", "").strip()
        paddr = self.settings.get("printer_address", "").strip()
        copies = int(self.settings.get("printer_copies", 1))
        is_ready = bool(pname or paddr or mode == "rawbt")

        self.print_bt_btn.title_lbl.text = f"Print {pw} Receipt"
        if pname:
            self.print_bt_btn.sub_lbl.text = f"{pname} | {copies}x | {m_lbl}"
        elif mode == "rawbt":
            self.print_bt_btn.sub_lbl.text = f"RawBT Service | {copies}x"
        elif paddr:
            self.print_bt_btn.sub_lbl.text = f"{paddr} | {copies}x | {m_lbl}"
        else:
            self.print_bt_btn.sub_lbl.text = "Tap to preview & print"

        self.bt_setup_btn.dot_color = [0.13, 0.77, 0.45, 1] if is_ready else [0.96, 0.62, 0.04, 1]

    def _run_print_async(self, raw_bytes, job_label="Receipt", on_done=None):
        self.set_status(f"Printing {job_label}...")

        def worker():
            ok, msg = BluetoothPrinterManager.send_bytes(raw_bytes, self.settings)

            def finish(_dt):
                self.set_status(msg, error=(not ok))
                if on_done:
                    on_done(ok, msg)

            Clock.schedule_once(finish, 0)

        threading.Thread(target=worker, daemon=True).start()

    def on_print_bt_press(self, instance):
        bill = self._active_bill()
        if not bill.get("entries"):
            self.set_status("Add at least 1 item before printing", error=True)
            return

        if self.settings.get("printer_direct_print", False):
            subtotal, total_wt, adj, grand = self._compute_bill_totals(self.current_bill_id)
            raw_bytes, _ = ThermalESCPOSFormatter.build_receipt_payload(
                bill, self.settings, subtotal, total_wt, adj, grand,
                copies=self.settings.get("printer_copies", 1)
            )
            self._run_print_async(raw_bytes, f"Token #{bill['token']}")
        else:
            self.popup_thermal_preview()

    def popup_thermal_preview(self):
        bill = self._active_bill()
        subtotal, total_wt, adj, grand = self._compute_bill_totals(self.current_bill_id)
        copies = int(self.settings.get("printer_copies", 1))
        raw_bytes, preview_txt = ThermalESCPOSFormatter.build_receipt_payload(
            bill, self.settings, subtotal, total_wt, adj, grand, copies=copies
        )

        content = PopupContent(padding=dp(12), spacing=dp(8))

        # Active Printer Status Strip
        mode_map = {"android_bt": "Direct BT", "rawbt": "RawBT App", "serial": "Serial/COM"}
        m_label = mode_map.get(self.settings.get("printer_mode", "android_bt"), "Direct BT")
        p_target = self.settings.get("printer_name") or self.settings.get("printer_address") or "Not Selected"
        pw = "58mm (32ch)" if int(self.settings.get("printer_width", 32)) == 32 else "80mm (48ch)"
        info_bar = DisplayBox(size_hint_y=None, height=dp(44))
        info_lbl = Label(
            text=f"Printer: {p_target}  |  {m_label}  |  {pw}  |  {copies}x",
            font_size=sp(11),
            bold=True,
            color=(0.56, 0.78, 0.98, 1),
            halign='center',
            valign='middle',
            shorten=True,
            shorten_from='right'
        )
        info_lbl.bind(size=lambda w, s: setattr(w, 'text_size', (s[0], s[1])))
        info_bar.add_widget(info_lbl)
        content.add_widget(info_bar)

        # Realistic Thermal Paper Slip Preview
        paper_box = ThermalPaperBox()
        scroll = ScrollView()
        mono_font = get_mono_font_name()
        lbl_kwargs = {
            "text": preview_txt,
            "font_size": sp(12),
            "color": (0.06, 0.09, 0.16, 1),
            "halign": "left",
            "valign": "top",
            "size_hint_y": None
        }
        if mono_font:
            lbl_kwargs["font_name"] = mono_font
        preview_lbl = Label(**lbl_kwargs)
        preview_lbl.bind(texture_size=lambda w, ts: setattr(w, 'height', max(ts[1] + dp(16), dp(140))))
        preview_lbl.bind(width=lambda w, val: setattr(w, 'text_size', (val, None)))
        scroll.add_widget(preview_lbl)
        paper_box.add_widget(scroll)
        content.add_widget(paper_box)

        # Inline feedback label
        fb_lbl = Label(text="", size_hint_y=None, height=dp(20), font_size=sp(11), color=(0.25, 0.85, 0.50, 1))
        content.add_widget(fb_lbl)

        # Primary Print Row
        row_main = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        print_now_btn = NiceButton(text="PRINT NOW", bg_color=(0.06, 0.65, 0.48, 1), size_hint_x=0.62, font_size=sp(15))
        setup_btn = NiceButton(text="BT Setup", bg_color=(0.25, 0.35, 0.50, 1), size_hint_x=0.38, font_size=sp(13))
        row_main.add_widget(print_now_btn)
        row_main.add_widget(setup_btn)
        content.add_widget(row_main)

        # Secondary Utility Row (Copy for WhatsApp / Save 58mm / Close)
        row_sub = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        copy_btn = NiceButton(text="Copy Text", bg_color=(0.20, 0.44, 0.82, 1), font_size=sp(12))
        save_slip_btn = NiceButton(text="Save 58mm", bg_color=(0.30, 0.38, 0.50, 1), font_size=sp(12))
        close_btn = NiceButton(text="Close", bg_color=(0.35, 0.40, 0.48, 1), font_size=sp(12))
        row_sub.add_widget(copy_btn)
        row_sub.add_widget(save_slip_btn)
        row_sub.add_widget(close_btn)
        content.add_widget(row_sub)

        popup = make_popup(f"Thermal Receipt - Token #{bill['token']}", content, size_hint=(0.95, 0.88))
        close_btn.bind(on_press=popup.dismiss)
        setup_btn.bind(on_press=lambda *_: (popup.dismiss(), self.popup_printer_setup(None)))

        def do_print(_):
            print_now_btn.disabled = True
            print_now_btn.text = "Printing..."
            fb_lbl.color = (0.56, 0.78, 0.98, 1)
            fb_lbl.text = "Connecting to Bluetooth printer..."

            def on_done(ok, msg):
                print_now_btn.disabled = False
                print_now_btn.text = "PRINT NOW"
                fb_lbl.color = (0.25, 0.85, 0.50, 1) if ok else (0.94, 0.35, 0.35, 1)
                fb_lbl.text = msg

            self._run_print_async(raw_bytes, f"Token #{bill['token']}", on_done=on_done)

        def do_copy(_):
            try:
                Clipboard.copy(preview_txt.replace("Rs.", "₹"))
                fb_lbl.color = (0.25, 0.85, 0.50, 1)
                fb_lbl.text = "Receipt text copied! Ready to paste in WhatsApp."
                self.set_status("Copied receipt text to clipboard")
            except Exception as e:
                fb_lbl.color = (0.94, 0.35, 0.35, 1)
                fb_lbl.text = f"Copy failed: {e}"

        def do_save_slip(_):
            fname = f"ScrapSlip58mm_T{bill['token']}_{safe_filename(bill['name'])}.txt"
            try:
                with open(fname, "w", encoding="utf-8") as f:
                    f.write(preview_txt + "\n")
                fb_lbl.color = (0.25, 0.85, 0.50, 1)
                fb_lbl.text = f"Saved 58mm slip: {fname}"
                self.set_status(f"Saved 58mm slip: {fname}")
            except Exception as e:
                fb_lbl.color = (0.94, 0.35, 0.35, 1)
                fb_lbl.text = f"Save failed: {e}"

        print_now_btn.bind(on_press=do_print)
        copy_btn.bind(on_press=do_copy)
        save_slip_btn.bind(on_press=do_save_slip)
        popup.open()

    def popup_printer_setup(self, instance):
        outer = PopupContent(padding=dp(12), spacing=dp(8))
        scroll = ScrollView()
        content = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(8), padding=[0, dp(2)])
        content.bind(minimum_height=content.setter('height'))
        scroll.add_widget(content)
        outer.add_widget(scroll)

        # 1. Connection Mode Selector
        content.add_widget(SectionLabel(text="CONNECTION MODE"))
        mode_state = [self.settings.get("printer_mode", "android_bt")]
        mode_row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        m_btns = {}
        for m_key, m_txt in [("android_bt", "Direct BT"), ("rawbt", "RawBT App"), ("serial", "Serial / COM")]:
            mb = ChipButton(text=m_txt, font_size=sp(12))
            m_btns[m_key] = mb
            mode_row.add_widget(mb)
        content.add_widget(mode_row)

        mode_hint = Label(
            text="Direct BT connects to paired printers (Helett H58i). Use RawBT App if running in Pydroid.",
            size_hint_y=None,
            height=dp(30),
            font_size=sp(11),
            color=(0.62, 0.70, 0.80, 1),
            halign='left',
            valign='middle'
        )
        mode_hint.bind(size=lambda w, s: setattr(w, 'text_size', (s[0], None)))
        content.add_widget(mode_hint)

        # 2. Scan Paired Bluetooth / Serial Devices
        scan_row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        scan_btn = NiceButton(text="Scan Paired Devices", bg_color=(0.23, 0.51, 0.96, 1), font_size=sp(13))
        scan_row.add_widget(scan_btn)
        content.add_widget(scan_row)

        dev_status = Label(
            text="Tap 'Scan Paired Devices' or enter MAC / COM port below.",
            size_hint_y=None,
            height=dp(26),
            font_size=sp(11),
            color=(0.65, 0.72, 0.80, 1),
            halign='left',
            valign='middle'
        )
        dev_status.bind(size=lambda w, s: setattr(w, 'text_size', (s[0], None)))
        content.add_widget(dev_status)

        dev_grid = GridLayout(cols=1, spacing=dp(6), size_hint_y=None)
        dev_grid.bind(minimum_height=dev_grid.setter('height'))
        content.add_widget(dev_grid)

        # 3. Selected Printer Name & Address Inputs
        content.add_widget(SectionLabel(text="SELECTED PRINTER"))
        pname_in = NiceInput(
            text=self.settings.get("printer_name", ""),
            hint_text="Printer Name (e.g. Helett H58i)",
            size_hint_y=None,
            height=dp(40)
        )
        paddr_in = NiceInput(
            text=self.settings.get("printer_address", ""),
            hint_text="MAC (DC:0D:30:XX:XX:XX) or Port (COM5)",
            size_hint_y=None,
            height=dp(40)
        )
        content.add_widget(pname_in)
        content.add_widget(paddr_in)

        # 4. Paper Width, Copies, Feed Lines & Direct Print Options
        content.add_widget(SectionLabel(text="PAPER & PRINT OPTIONS"))
        width_state = [int(self.settings.get("printer_width", 32))]
        copies_state = [int(self.settings.get("printer_copies", 1))]
        feed_state = [int(self.settings.get("printer_feed_lines", 4))]
        direct_state = [bool(self.settings.get("printer_direct_print", False))]

        opt_row1 = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        w58_btn = ChipButton(text="58mm (32 ch)")
        w80_btn = ChipButton(text="80mm (48 ch)")
        opt_row1.add_widget(w58_btn)
        opt_row1.add_widget(w80_btn)
        content.add_widget(opt_row1)

        opt_row2 = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        c1_btn = ChipButton(text="1 Copy")
        c2_btn = ChipButton(text="2 Copies")
        feed_btn = ChipButton(text=f"Tear Feed: {feed_state[0]} lines")
        opt_row2.add_widget(c1_btn)
        opt_row2.add_widget(c2_btn)
        opt_row2.add_widget(feed_btn)
        content.add_widget(opt_row2)

        direct_btn = NiceButton(
            text=f"1-Tap Direct Print (Skip Preview): {'ON' if direct_state[0] else 'OFF'}",
            size_hint_y=None,
            height=dp(38),
            font_size=sp(12)
        )
        content.add_widget(direct_btn)

        # Bottom Fixed Action Bar
        bot_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        test_btn = NiceButton(text="Test Print", bg_color=(0.82, 0.52, 0.16, 1), size_hint_x=0.33, font_size=sp(13))
        save_btn = NiceButton(text="Save", bg_color=(0.13, 0.65, 0.42, 1), size_hint_x=0.37, font_size=sp(13))
        close_btn = NiceButton(text="Close", bg_color=(0.35, 0.40, 0.48, 1), size_hint_x=0.30, font_size=sp(13))
        bot_row.add_widget(test_btn)
        bot_row.add_widget(save_btn)
        bot_row.add_widget(close_btn)
        outer.add_widget(bot_row)

        popup = make_popup("58mm Bluetooth Printer Setup", outer, size_hint=(0.95, 0.88))
        close_btn.bind(on_press=popup.dismiss)

        def refresh_toggles():
            for mk, mb in m_btns.items():
                mb.bg_color = [0.23, 0.51, 0.96, 1] if mk == mode_state[0] else [0.16, 0.21, 0.28, 1]
            w58_btn.bg_color = [0.13, 0.65, 0.42, 1] if width_state[0] == 32 else [0.16, 0.21, 0.28, 1]
            w80_btn.bg_color = [0.13, 0.65, 0.42, 1] if width_state[0] == 48 else [0.16, 0.21, 0.28, 1]
            c1_btn.bg_color = [0.23, 0.51, 0.96, 1] if copies_state[0] == 1 else [0.16, 0.21, 0.28, 1]
            c2_btn.bg_color = [0.23, 0.51, 0.96, 1] if copies_state[0] == 2 else [0.16, 0.21, 0.28, 1]
            feed_btn.text = f"Tear Feed: {feed_state[0]} lines"
            direct_btn.text = f"1-Tap Direct Print (Skip Preview): {'ON' if direct_state[0] else 'OFF'}"
            direct_btn.bg_color = [0.13, 0.65, 0.42, 1] if direct_state[0] else [0.24, 0.30, 0.40, 1]

        def do_scan(_):
            dev_grid.clear_widgets()
            ok, devices, msg = BluetoothPrinterManager.list_devices(mode_state[0])
            dev_status.color = (0.25, 0.85, 0.50, 1) if ok else (0.94, 0.55, 0.35, 1)
            dev_status.text = msg
            for d_name, d_addr in devices:
                is_cur = (d_addr == paddr_in.text.strip())
                dbtn = NiceButton(
                    text=f"{d_name}   [{d_addr}]",
                    size_hint_y=None,
                    height=dp(40),
                    bg_color=(0.15, 0.39, 0.92, 1) if is_cur else (0.18, 0.24, 0.34, 1),
                    font_size=sp(12)
                )

                def pick_dev(_inst, nm=d_name, ad=d_addr):
                    pname_in.text = nm
                    paddr_in.text = ad
                    dev_status.color = (0.25, 0.85, 0.50, 1)
                    dev_status.text = f"Selected: {nm} ({ad})"

                dbtn.bind(on_press=pick_dev)
                dev_grid.add_widget(dbtn)

        def apply_settings_to_state():
            self.settings["printer_mode"] = mode_state[0]
            self.settings["printer_name"] = pname_in.text.strip()
            self.settings["printer_address"] = paddr_in.text.strip()
            self.settings["printer_width"] = width_state[0]
            self.settings["printer_copies"] = copies_state[0]
            self.settings["printer_feed_lines"] = feed_state[0]
            self.settings["printer_direct_print"] = direct_state[0]
            self._save_data()
            self._refresh_print_button_label()

        def do_save(_):
            apply_settings_to_state()
            self.set_status(f"Printer saved: {self.settings['printer_name'] or self.settings['printer_mode']}")
            popup.dismiss()

        def do_test_print(_):
            apply_settings_to_state()
            raw_test, _ = ThermalESCPOSFormatter.build_test_payload(self.settings)
            dev_status.color = (0.56, 0.78, 0.98, 1)
            dev_status.text = "Sending 58mm test print..."

            def on_done(ok, msg):
                dev_status.color = (0.25, 0.85, 0.50, 1) if ok else (0.94, 0.35, 0.35, 1)
                dev_status.text = msg

            self._run_print_async(raw_test, "Test Slip", on_done=on_done)

        for mk, mb in m_btns.items():
            mb.bind(on_press=lambda inst, k=mk: (mode_state.__setitem__(0, k), refresh_toggles()))
        w58_btn.bind(on_press=lambda *_: (width_state.__setitem__(0, 32), refresh_toggles()))
        w80_btn.bind(on_press=lambda *_: (width_state.__setitem__(0, 48), refresh_toggles()))
        c1_btn.bind(on_press=lambda *_: (copies_state.__setitem__(0, 1), refresh_toggles()))
        c2_btn.bind(on_press=lambda *_: (copies_state.__setitem__(0, 2), refresh_toggles()))
        feed_btn.bind(on_press=lambda *_: (feed_state.__setitem__(0, 3 if feed_state[0] >= 5 else feed_state[0] + 1), refresh_toggles()))
        direct_btn.bind(on_press=lambda *_: (direct_state.__setitem__(0, not direct_state[0]), refresh_toggles()))
        scan_btn.bind(on_press=do_scan)
        save_btn.bind(on_press=do_save)
        test_btn.bind(on_press=do_test_print)

        refresh_toggles()
        popup.open()

    # ================= ANALYTICS & EXPORTS =================
    def _build_bill_receipt_lines(self, bill_id):
        bill = self.bills[bill_id]
        entries = bill.get("entries", [])
        subtotal, total_wt, adj, grand = self._compute_bill_totals(bill_id)

        shop = self.settings.get("shop_name", "ScrapCalc Pro")
        sub = self.settings.get("shop_subtitle", "")
        phone = self.settings.get("shop_phone", "")
        status_txt = "PAID" if bill.get("paid") else "OPEN"

        lines = [f"##{shop}"]
        if sub:
            lines.append(sub)
        if phone:
            lines.append(f"Phone: {phone}")
        lines.append("=" * 64)
        lines.append(f"**Token #  : #{bill['token']}   |   Bill: {bill['name']}   ({status_txt})")
        if bill.get("customer"):
            lines.append(f"Customer : {bill['customer']}")
        lines.append(f"Date/Time: {bill.get('date', self.day_date)}  {datetime.now().strftime('%H:%M:%S')}")
        lines.append("-" * 64)
        lines.append(f"**{'#':<3} {'Material':<20} {'Weight':>9} {'Rate':>10} {'Amount':>14}")
        lines.append("-" * 64)

        for idx, e in enumerate(entries, start=1):
            mat = str(e.get("material", ""))[:20]
            wt = f"{e.get('weight', 0):.2f}kg"
            rt = f"Rs.{e.get('rate', 0):g}"
            amt = f"Rs.{e.get('price', 0):.2f}"
            lines.append(f"{idx:<3} {mat:<20} {wt:>9} {rt:>10} {amt:>14}")

        lines.append("-" * 64)
        lines.append(f"Total Items  : {len(entries)}")
        lines.append(f"Total Weight : {total_wt:.2f} kg")
        lines.append(f"Subtotal     : Rs.{subtotal:.2f}")
        if adj != 0:
            lines.append(f"Adjustment   : Rs.{adj:+.2f}")
        lines.append(f"**GRAND TOTAL  : Rs.{grand:.2f}")
        lines.append("=" * 64)
        lines.append("Thank you for recycling with us!")
        return lines

    def export_bill_pdf(self, instance):
        bill = self._active_bill()
        if not bill.get("entries"):
            self.set_status("No items to export in this bill", error=True)
            return
        fname = f"ScrapReceipt_T{bill['token']}_{safe_filename(bill['name'])}.pdf"
        try:
            lines = self._build_bill_receipt_lines(self.current_bill_id)
            SimplePDFWriter.write_lines(fname, f"Token #{bill['token']} - {bill['name']}", lines)
            self.set_status(f"PDF Receipt saved: {fname}")
        except Exception as e:
            self.set_status(f"PDF export failed: {e}", error=True)

    def save_bill_txt(self, instance):
        bill = self._active_bill()
        if not bill.get("entries"):
            self.set_status("No items to save in this bill", error=True)
            return
        fname = f"ScrapBill_T{bill['token']}_{safe_filename(bill['name'])}.txt"
        try:
            lines = [ln.lstrip("#*") for ln in self._build_bill_receipt_lines(self.current_bill_id)]
            with open(fname, "w", encoding="utf-8") as f:
                f.write("\n".join(lines).replace("Rs.", "₹") + "\n")
            self.set_status(f"Saved TXT bill: {fname}")
        except Exception as e:
            self.set_status(f"TXT save failed: {e}", error=True)

    def _gather_today_stats(self):
        today = datetime.now().strftime("%Y-%m-%d")
        active_bills = []
        total_items = 0
        total_weight = 0.0
        total_cost = 0.0
        paid_cost = 0.0
        by_material = {}

        ordered = sorted(
            [b for b in self.bills.values() if b.get("date") == today],
            key=lambda b: int(b.get("token", 0))
        )
        for b in ordered:
            entries = b.get("entries", [])
            if entries:
                sub, wt, adj, grand = self._compute_bill_totals(b["id"])
                active_bills.append((b, sub, wt, adj, grand))
                total_items += len(entries)
                total_weight += wt
                total_cost += grand
                if b.get("paid"):
                    paid_cost += grand
                for e in entries:
                    m = e.get("material", "Unknown")
                    stat = by_material.setdefault(m, {"weight": 0.0, "price": 0.0, "count": 0})
                    stat["weight"] += float(e.get("weight", 0.0))
                    stat["price"] += float(e.get("price", 0.0))
                    stat["count"] += 1

        ranked_mats = sorted(by_material.items(), key=lambda kv: -kv[1]["price"])
        return {
            "today": today,
            "bills": active_bills,
            "total_items": total_items,
            "total_weight": round(total_weight, 2),
            "total_cost": round(total_cost, 2),
            "paid_cost": round(paid_cost, 2),
            "open_cost": round(total_cost - paid_cost, 2),
            "ranked_materials": ranked_mats
        }

    def popup_day_analytics(self, instance):
        stats = self._gather_today_stats()
        content = PopupContent(padding=dp(16), spacing=dp(10))

        summary_card = DisplayBox(size_hint_y=None, height=dp(88))
        summary_card.add_widget(Label(
            text=(
                f"Date: {stats['today']}   |   Tokens: {len(stats['bills'])}\n"
                f"Items: {stats['total_items']}   |   Weight: {stats['total_weight']:.2f} kg\n"
                f"Total: ₹{stats['total_cost']:.2f}  (Paid: ₹{stats['paid_cost']:.0f} | Open: ₹{stats['open_cost']:.0f})"
            ),
            font_size=sp(12),
            bold=True,
            color=(0.25, 0.85, 0.50, 1),
            halign='center',
            valign='middle'
        ))
        content.add_widget(summary_card)
        content.add_widget(SectionLabel(text="TOP MATERIALS TODAY (BY VALUE)"))

        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=dp(6), size_hint_y=None)
        grid.bind(minimum_height=grid.setter('height'))
        scroll.add_widget(grid)
        content.add_widget(scroll)

        if not stats["ranked_materials"]:
            grid.add_widget(Label(text="No sales recorded today yet.", size_hint_y=None, height=dp(40), color=(0.6, 0.65, 0.72, 1)))
        else:
            for mat, info in stats["ranked_materials"]:
                lbl = Label(
                    text=f"{mat}   -   {info['weight']:.2f} kg ({info['count']}x)   |   ₹{info['price']:.2f}",
                    size_hint_y=None,
                    height=dp(32),
                    halign='left',
                    valign='middle',
                    color=(0.92, 0.95, 0.98, 1),
                    font_size=sp(13)
                )
                lbl.bind(size=lambda x, y: x.setter('text_size')(x, (x.width, None)))
                grid.add_widget(lbl)

        close_btn = NiceButton(text="Close", size_hint_y=None, height=dp(40), bg_color=(0.35, 0.40, 0.48, 1))
        content.add_widget(close_btn)
        popup = make_popup("Today's Analytics", content, size_hint=(0.92, 0.74))
        close_btn.bind(on_press=popup.dismiss)
        popup.open()

    def show_summary_and_export(self, instance):
        stats = self._gather_today_stats()
        today = stats["today"]

        if stats["total_items"] > 0:
            txt_file = f"ScrapDay_{today}.txt"
            csv_file = f"ScrapDay_{today}.csv"
            pdf_file = f"ScrapDay_{today}.pdf"

            shop = self.settings.get("shop_name", "ScrapCalc Pro")
            report_lines = [
                f"##{shop} - Daily Closing Report",
                f"Date     : {today}",
                f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                "=" * 64,
                f"**Tokens: {len(stats['bills'])}  |  Items: {stats['total_items']}  |  Weight: {stats['total_weight']:.2f}kg  |  Total: Rs.{stats['total_cost']:.2f}",
                f"Paid: Rs.{stats['paid_cost']:.2f}   |   Open: Rs.{stats['open_cost']:.2f}",
                "=" * 64,
                ""
            ]

            for b, sub, wt, adj, grand in stats["bills"]:
                cust_tag = f" ({b['customer']})" if b.get("customer") else ""
                st_tag = "PAID" if b.get("paid") else "OPEN"
                report_lines.append(f"**--- Token #{b['token']} : {b['name']}{cust_tag} [{st_tag}] ---")
                for e in b["entries"]:
                    report_lines.append(
                        f"  {e['material']:<20} {e['weight']:>7.2f}kg x Rs.{e['rate']:<6g} = Rs.{e['price']:.2f}"
                    )
                if adj != 0:
                    report_lines.append(f"  Adjustment: Rs.{adj:+.2f}")
                report_lines.append(f"  Bill Total: {wt:.2f}kg  |  Rs.{grand:.2f}")
                report_lines.append("")

                indiv_file = f"ScrapBill_T{b['token']}_{safe_filename(b['name'])}.txt"
                indiv_lines = [ln.lstrip("#*") for ln in self._build_bill_receipt_lines(b["id"])]
                with open(indiv_file, "w", encoding="utf-8") as f:
                    f.write("\n".join(indiv_lines).replace("Rs.", "₹") + "\n")

            report_lines.append("**--- MATERIAL BREAKDOWN ---")
            for mat, info in stats["ranked_materials"]:
                report_lines.append(
                    f"  {mat:<20} {info['weight']:>8.2f}kg  ({info['count']} entries)  Rs.{info['price']:.2f}"
                )

            with open(txt_file, "w", encoding="utf-8") as f:
                f.write("\n".join(ln.lstrip("#*") for ln in report_lines).replace("Rs.", "₹") + "\n")

            SimplePDFWriter.write_lines(pdf_file, f"Daily Report {today}", report_lines)

            with open(csv_file, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["Date", "Token #", "Bill Name", "Status", "Customer", "Time", "Material", "Gross (kg)", "Tare (kg)", "Net (kg)", "Rate (INR)", "Amount (INR)"])
                for b, _, _, _, _ in stats["bills"]:
                    st_tag = "PAID" if b.get("paid") else "OPEN"
                    for e in b["entries"]:
                        writer.writerow([
                            today, f"#{b['token']}", b["name"], st_tag, b.get("customer", ""),
                            e.get("time", ""), e.get("material", ""),
                            e.get("gross", e.get("weight", 0)), e.get("tare", 0),
                            e.get("weight", 0), e.get("rate", 0), e.get("price", 0)
                        ])

            saved_msg = f"Exported:\n- {pdf_file}\n- {csv_file}\n- {txt_file}"
            self.set_status(f"Day Closed! Saved {pdf_file}, {csv_file}, {txt_file}")
        else:
            saved_msg = "No items recorded today to export."
            self.set_status(saved_msg, error=True)

        content = PopupContent(padding=dp(18), spacing=dp(12))
        summary_lbl = Label(
            text=(
                f"Date: {today}\n"
                f"Total Tokens: {len(stats['bills'])}   |   Items: {stats['total_items']}\n"
                f"Total Weight: {stats['total_weight']:.2f} kg\n"
                f"Total Value: ₹{stats['total_cost']:.2f}\n\n"
                f"{saved_msg}"
            ),
            font_size=sp(14),
            color=(1, 1, 1, 1),
            halign='center',
            valign='middle'
        )
        summary_lbl.bind(size=lambda x, y: x.setter('text_size')(x, (x.width, None)))
        ok_btn = NiceButton(text="Done", size_hint_y=None, height=dp(44))
        content.add_widget(summary_lbl)
        content.add_widget(ok_btn)

        popup = make_popup("Day Closed & Exported", content, size_hint=(0.90, 0.56))
        ok_btn.bind(on_press=popup.dismiss)
        popup.open()


class ScrapCalcProApp(App):
    def build(self):
        Builder.load_string(KV)
        sm = ScreenManager(transition=FadeTransition(duration=0.45))
        sm.add_widget(SplashScreen(name='splash'))

        main_screen = Screen(name='dashboard')
        main_screen.add_widget(ScrapCalcRoot())
        sm.add_widget(main_screen)
        return sm


if __name__ == "__main__":
    ScrapCalcProApp().run()
