import os
import sys
import ctypes
import subprocess
import threading
import time
import queue
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import psutil
from datetime import datetime
import shutil
import webbrowser
import traceback
from ctypes import wintypes

# ============================================================
# Windows API
# ============================================================
kernel32 = ctypes.windll.kernel32
advapi32 = ctypes.windll.advapi32
shell32 = ctypes.windll.shell32
user32 = ctypes.windll.user32

# Constants
SE_PRIVILEGE_ENABLED = 0x00000002
TOKEN_ADJUST_PRIVILEGES = 0x0020
TOKEN_QUERY = 0x0008
PROCESS_QUERY_INFORMATION = 0x0400

WM_DROPFILES = 0x0233
WM_COPYDATA = 0x004A
WM_COPYGLOBALDATA = 0x0049
MSGFLT_ADD = 1
MSGFLT_ALLOW = 1
GWL_WNDPROC = -4

IS_64 = ctypes.sizeof(ctypes.c_void_p) == 8

# ============================================================
# Optional dependencies - NO auto-install
# ============================================================
HAS_ICON_SUPPORT = False
try:
    from PIL import Image, ImageTk
    import win32gui
    import win32ui
    import win32con
    HAS_ICON_SUPPORT = True
except ImportError:
    HAS_ICON_SUPPORT = False


# ============================================================
# Win32 structs
# ============================================================
class LUID(ctypes.Structure):
    _fields_ = [
        ("LowPart", ctypes.c_ulong),
        ("HighPart", ctypes.c_long)
    ]


class LUID_AND_ATTRIBUTES(ctypes.Structure):
    _fields_ = [
        ("Luid", LUID),
        ("Attributes", ctypes.c_ulong)
    ]


class TOKEN_PRIVILEGES(ctypes.Structure):
    _fields_ = [
        ("PrivilegeCount", ctypes.c_ulong),
        ("Privileges", LUID_AND_ATTRIBUTES * 1)
    ]


class CHANGEFILTERSTRUCT(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("ExtStatus", wintypes.DWORD),
    ]


class FILETIME(ctypes.Structure):
    _fields_ = [
        ("dwLowDateTime", wintypes.DWORD),
        ("dwHighDateTime", wintypes.DWORD)
    ]


class RM_UNIQUE_PROCESS(ctypes.Structure):
    _fields_ = [
        ("dwProcessId", wintypes.DWORD),
        ("ProcessStartTime", FILETIME)
    ]


class RM_PROCESS_INFO(ctypes.Structure):
    _fields_ = [
        ("Process", RM_UNIQUE_PROCESS),
        ("strAppName", wintypes.WCHAR * 256),
        ("strServiceShortName", wintypes.WCHAR * 64),
        ("ApplicationType", wintypes.ULONG),
        ("AppStatus", wintypes.ULONG),
        ("TSSessionId", wintypes.DWORD),
        ("bRestartable", wintypes.BOOL),
    ]


# ============================================================
# Icon extraction
# ============================================================
def extract_process_icon(exe_path, size=24):
    if not HAS_ICON_SUPPORT or not exe_path or not os.path.exists(exe_path):
        return None
    try:
        shell32.ExtractIconExW.argtypes = [
            wintypes.LPCWSTR, ctypes.c_int,
            ctypes.POINTER(wintypes.HANDLE),
            ctypes.POINTER(wintypes.HANDLE),
            wintypes.UINT
        ]
        shell32.ExtractIconExW.restype = wintypes.UINT

        large = (wintypes.HANDLE * 1)()
        small = (wintypes.HANDLE * 1)()
        n = shell32.ExtractIconExW(exe_path, 0, large, small, 1)
        if n == 0:
            return None
        hicon = large[0] if large[0] else small[0]
        if not hicon:
            return None

        hdc_screen = win32gui.GetDC(0)
        hdc_mem = win32gui.CreateCompatibleDC(hdc_screen)
        hbmp = win32gui.CreateCompatibleBitmap(hdc_screen, size, size)
        hbmp_old = win32gui.SelectObject(hdc_mem, hbmp)

        win32gui.DrawIconEx(
            hdc_mem, 0, 0, hicon, size, size, 0, None, win32con.DI_NORMAL
        )

        bmpinfo = win32gui.GetObject(hbmp)
        bmpstr = win32gui.GetBitmapBits(hbmp, True)

        im = Image.frombuffer(
            'RGB',
            (bmpinfo.bmWidth, bmpinfo.bmHeight),
            bmpstr, 'raw', 'BGRX', 0, 1
        )

        win32gui.SelectObject(hdc_mem, hbmp_old)
        win32gui.DeleteObject(hbmp)
        win32gui.DeleteDC(hdc_mem)
        win32gui.ReleaseDC(0, hdc_screen)

        try:
            user32.DestroyIcon.argtypes = [wintypes.HANDLE]
            user32.DestroyIcon.restype = wintypes.BOOL
            user32.DestroyIcon(hicon)
        except Exception:
            pass

        return ImageTk.PhotoImage(im)
    except Exception:
        return None


# ============================================================
# Credits window
# ============================================================
class CreditsWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Credits")
        self.window.geometry("300x150")
        self.window.resizable(False, False)
        self.window.configure(bg="#0c0c0c")

        self.window.update_idletasks()
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry(f'{width}x{height}+{x}+{y}')

        self.window.transient(parent)
        self.window.grab_set()

        self.build_ui()

    def build_ui(self):
        main_frame = tk.Frame(self.window, bg="#0c0c0c")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        tk.Label(main_frame, text="🔓 Arasswys Unlocker",
                 font=("Segoe UI", 12, "bold"),
                 bg="#0c0c0c", fg="#0078d4").pack(pady=(0, 15))

        credits_frame = tk.Frame(main_frame, bg="#0c0c0c")
        credits_frame.pack(fill=tk.X, pady=(0, 10))

        tk.Label(credits_frame, text="Developed by",
                 font=("Segoe UI", 9),
                 bg="#0c0c0c", fg="#8a8a8a").pack()

        tk.Label(credits_frame, text="youtube.com/@Slotshz",
                 font=("Segoe UI", 11, "bold"),
                 bg="#0c0c0c", fg="#ffffff").pack()

        yt_frame = tk.Frame(main_frame, bg="#0c0c0c")
        yt_frame.pack(fill=tk.X, pady=(10, 0))

        tk.Label(yt_frame, text="YouTube Channel:",
                 font=("Segoe UI", 9),
                 bg="#0c0c0c", fg="#8a8a8a").pack()

        yt_link = tk.Label(yt_frame, text="youtube.com/@Slotshz",
                           font=("Segoe UI", 10, "underline"),
                           bg="#0c0c0c", fg="#0078d4",
                           cursor="hand2")
        yt_link.pack(pady=(5, 0))
        yt_link.bind(
            "<Button-1>",
            lambda e: webbrowser.open("https://www.youtube.com/@Slotshz")
        )

        close_btn = tk.Button(main_frame, text="Close",
                              command=self.window.destroy,
                              bg="#0078d4", fg="white",
                              font=("Segoe UI", 9),
                              relief=tk.FLAT,
                              padx=20, pady=5)
        close_btn.pack(pady=(15, 0))


# ============================================================
# Main application
# ============================================================
class AdvancedUnlocker:
    def __init__(self, root):
        self.root = root
        self.root.title("⚡ Arasswys Unlocker")
        self.root.geometry("620x800")
        self.root.minsize(570, 740)
        self.root.resizable(False, False)

        self.target_paths = []
        self.is_processing = False
        self._proc_refresh_after_id = None
        self._icon_refs = []
        self._proc_icon_cache = {}

        self._drop_subs = []
        self._drop_hwnds_ready = False
        self._drop_queue = queue.Queue()

        self.bg_color = "#0c0c0c"
        self.fg_color = "#f0f0f0"
        self.accent_color = "#0078d4"
        self.delete_color = "#d13438"
        self.move_color = "#ff8c00"
        self.copy_color = "#0099bc"
        self.warning_color = "#ffb900"
        self.success_color = "#16c60c"
        self.panel_bg = "#1f1f1f"
        self.entry_bg = "#2d2d2d"

        self.root.configure(bg=self.bg_color)

        self.build_ui()
        self.root.after(100, self._poll_drop_queue)
        self.root.after(250, self._setup_drag_drop)

    # ============================================================
    # DRAG & DROP
    # ============================================================
    def _get_all_hwnds(self):
        hwnds = []
        try:
            client = self.root.winfo_id()
            if client:
                hwnds.append(int(client))
        except Exception:
            pass
        try:
            frame = self.root.wm_frame()
            if frame:
                if isinstance(frame, str):
                    try:
                        v = int(frame, 16)
                        if v:
                            hwnds.append(v)
                    except Exception:
                        try:
                            v = int(frame, 0)
                            if v:
                                hwnds.append(v)
                        except Exception:
                            pass
                else:
                    try:
                        v = int(frame)
                        if v:
                            hwnds.append(v)
                    except Exception:
                        pass
        except Exception:
            pass

        seen = set()
        result = []
        for h in hwnds:
            if h and h not in seen:
                seen.add(h)
                result.append(h)
        return result

    def _setup_drag_drop(self):
        try:
            hwnds = self._get_all_hwnds()
            if not hwnds:
                self.root.after(300, self._setup_drag_drop)
                return

            try:
                user32.ChangeWindowMessageFilter.argtypes = [
                    wintypes.UINT, wintypes.DWORD
                ]
                user32.ChangeWindowMessageFilter.restype = wintypes.BOOL
                for msg in (WM_DROPFILES, WM_COPYDATA, WM_COPYGLOBALDATA):
                    try:
                        user32.ChangeWindowMessageFilter(msg, MSGFLT_ADD)
                    except Exception:
                        pass
            except Exception:
                pass

            shell32.DragAcceptFiles.argtypes = [wintypes.HWND, wintypes.BOOL]
            shell32.DragAcceptFiles.restype = None

            shell32.DragQueryFileW.argtypes = [
                wintypes.HANDLE, wintypes.UINT,
                wintypes.LPWSTR, wintypes.UINT
            ]
            shell32.DragQueryFileW.restype = wintypes.UINT

            shell32.DragFinish.argtypes = [wintypes.HANDLE]
            shell32.DragFinish.restype = None

            try:
                user32.ChangeWindowMessageFilterEx.argtypes = [
                    wintypes.HWND, wintypes.UINT, wintypes.DWORD,
                    ctypes.POINTER(CHANGEFILTERSTRUCT)
                ]
                user32.ChangeWindowMessageFilterEx.restype = wintypes.BOOL
            except Exception:
                pass

            user32.CallWindowProcW.argtypes = [
                ctypes.c_void_p, wintypes.HWND, wintypes.UINT,
                wintypes.WPARAM, wintypes.LPARAM
            ]
            user32.CallWindowProcW.restype = ctypes.c_ssize_t

            if IS_64:
                user32.GetWindowLongPtrW.argtypes = [
                    wintypes.HWND, ctypes.c_int
                ]
                user32.GetWindowLongPtrW.restype = ctypes.c_void_p
                user32.SetWindowLongPtrW.argtypes = [
                    wintypes.HWND, ctypes.c_int, ctypes.c_void_p
                ]
                user32.SetWindowLongPtrW.restype = ctypes.c_void_p
            else:
                user32.GetWindowLongW.argtypes = [
                    wintypes.HWND, ctypes.c_int
                ]
                user32.GetWindowLongW.restype = ctypes.c_void_p
                user32.SetWindowLongW.argtypes = [
                    wintypes.HWND, ctypes.c_int, ctypes.c_void_p
                ]
                user32.SetWindowLongW.restype = ctypes.c_void_p

            success_count = 0
            for h in hwnds:
                try:
                    try:
                        cfs = CHANGEFILTERSTRUCT()
                        cfs.cbSize = ctypes.sizeof(CHANGEFILTERSTRUCT)
                        cfs.ExtStatus = 0
                        for msg in (
                            WM_DROPFILES, WM_COPYDATA, WM_COPYGLOBALDATA
                        ):
                            try:
                                user32.ChangeWindowMessageFilterEx(
                                    h, msg, MSGFLT_ALLOW, ctypes.byref(cfs)
                                )
                            except Exception:
                                pass
                    except Exception:
                        pass

                    try:
                        shell32.DragAcceptFiles(h, True)
                    except Exception:
                        pass

                    if self._subclass_wndproc(h):
                        success_count += 1
                except Exception:
                    continue

            if success_count > 0:
                self._drop_hwnds_ready = True
                self.log_message(
                    f"✅ Drag & drop enabled ({success_count} HWND)"
                )
            else:
                self.log_message("⚠️ Drag & drop could not be enabled")

        except Exception as e:
            try:
                self.log_message(f"⚠️ Drag & drop setup: {e}")
            except Exception:
                pass

    def _subclass_wndproc(self, hwnd):
        try:
            WNDPROC = ctypes.WINFUNCTYPE(
                ctypes.c_ssize_t,
                wintypes.HWND, wintypes.UINT,
                wintypes.WPARAM, wintypes.LPARAM
            )

            if IS_64:
                old_proc = user32.GetWindowLongPtrW(hwnd, GWL_WNDPROC)
            else:
                old_proc = user32.GetWindowLongW(hwnd, GWL_WNDPROC)

            if not old_proc:
                return False

            app_ref = self
            old_proc_ptr = ctypes.c_void_p(old_proc) if old_proc else None

            def wnd_proc(h, msg, wparam, lparam):
                if msg == WM_DROPFILES:
                    try:
                        paths = []
                        count = shell32.DragQueryFileW(
                            wparam, 0xFFFFFFFF, None, 0
                        )
                        for i in range(count):
                            length = shell32.DragQueryFileW(
                                wparam, i, None, 0
                            )
                            if length <= 0:
                                continue
                            buf = ctypes.create_unicode_buffer(length + 1)
                            shell32.DragQueryFileW(
                                wparam, i, buf, length + 1
                            )
                            if buf.value:
                                paths.append(buf.value)

                        try:
                            shell32.DragFinish(wparam)
                        except Exception:
                            pass

                        if paths:
                            try:
                                app_ref._drop_queue.put(paths)
                            except Exception:
                                pass
                    except Exception:
                        pass
                    return 0

                try:
                    return user32.CallWindowProcW(
                        old_proc_ptr, h, msg, wparam, lparam
                    )
                except Exception:
                    return 0

            new_proc = WNDPROC(wnd_proc)

            if IS_64:
                result = user32.SetWindowLongPtrW(
                    hwnd, GWL_WNDPROC,
                    ctypes.cast(new_proc, ctypes.c_void_p)
                )
            else:
                result = user32.SetWindowLongW(
                    hwnd, GWL_WNDPROC,
                    ctypes.cast(new_proc, ctypes.c_void_p)
                )

            self._drop_subs.append((hwnd, old_proc_ptr, new_proc))
            return True
        except Exception:
            return False

    def _poll_drop_queue(self):
        try:
            while True:
                try:
                    paths = self._drop_queue.get_nowait()
                except queue.Empty:
                    break
                if paths:
                    self.add_dropped_paths(paths)
        except Exception:
            pass
        try:
            self.root.after(120, self._poll_drop_queue)
        except Exception:
            pass

    def add_dropped_paths(self, paths):
        try:
            added = 0
            for p in paths:
                try:
                    ap = os.path.abspath(p)
                    if ap and os.path.exists(ap) and ap not in self.target_paths:
                        self.target_paths.append(ap)
                        added += 1
                except Exception:
                    continue
            if added:
                self.refresh_list()
                self.schedule_process_refresh()
                self.log_message(f"✅ Added {added} dropped item(s)")
        except Exception as e:
            self.log_message(f"❌ Drop error: {str(e)}")

    # ============================================================
    # UI
    # ============================================================
    def build_ui(self):
        main_frame = tk.Frame(self.root, bg=self.bg_color)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)

        header_frame = tk.Frame(main_frame, bg=self.bg_color)
        header_frame.pack(fill=tk.X, pady=(0, 8))

        tk.Label(header_frame, text="⚡",
                 font=("Segoe UI", 24),
                 bg=self.bg_color, fg=self.accent_color).pack()

        tk.Label(header_frame, text="ARASSWYS UNLOCKER",
                 font=("Segoe UI", 13, "bold"),
                 bg=self.bg_color, fg=self.fg_color).pack()

        tk.Label(header_frame, text="Force unlock & delete locked files",
                 font=("Segoe UI", 8),
                 bg=self.bg_color, fg="#8a8a8a").pack()

        input_frame = tk.Frame(main_frame, bg=self.panel_bg, relief=tk.FLAT)
        input_frame.pack(fill=tk.X, pady=(0, 8))

        tk.Label(input_frame, text="Targets:",
                 bg=self.panel_bg, fg=self.fg_color,
                 font=("Segoe UI", 10)).pack(anchor=tk.W, padx=12, pady=(8, 4))

        entry_frame = tk.Frame(input_frame, bg=self.panel_bg)
        entry_frame.pack(fill=tk.X, padx=12, pady=(0, 6))

        self.path_entry = tk.Entry(
            entry_frame,
            font=("Segoe UI", 10), bg=self.entry_bg, fg=self.fg_color,
            insertbackground=self.fg_color, relief=tk.FLAT
        )
        self.path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.path_entry.bind('<Return>', lambda e: self.add_from_entry())

        browse_btn = tk.Button(
            entry_frame, text="📁 Browse",
            command=self.browse_items,
            bg=self.accent_color, fg="white",
            font=("Segoe UI", 9), relief=tk.FLAT, padx=12
        )
        browse_btn.pack(side=tk.RIGHT)

        self.info_label = tk.Label(
            input_frame,
            text="No items selected - drag & drop files/folders here",
            bg=self.panel_bg, fg="#8a8a8a",
            font=("Segoe UI", 9)
        )
        self.info_label.pack(pady=(0, 4))

        list_frame = tk.Frame(input_frame, bg=self.panel_bg)
        list_frame.pack(fill=tk.X, padx=12, pady=(0, 6))

        self.target_listbox = tk.Listbox(
            list_frame, height=4,
            bg=self.entry_bg, fg=self.fg_color,
            selectbackground=self.accent_color,
            font=("Consolas", 9),
            relief=tk.FLAT, borderwidth=0
        )
        self.target_listbox.pack(side=tk.LEFT, fill=tk.X, expand=True)

        scrollbar = tk.Scrollbar(
            list_frame, orient=tk.VERTICAL,
            command=self.target_listbox.yview
        )
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.target_listbox.config(yscrollcommand=scrollbar.set)

        btn_frame_small = tk.Frame(input_frame, bg=self.panel_bg)
        btn_frame_small.pack(fill=tk.X, padx=12, pady=(0, 8))

        tk.Button(btn_frame_small, text="Remove Selected",
                  command=self.remove_selected,
                  bg="#303030", fg="#8a8a8a",
                  font=("Segoe UI", 8),
                  relief=tk.FLAT, padx=8, pady=2
                  ).pack(side=tk.LEFT)

        tk.Button(btn_frame_small, text="Clear All",
                  command=self.clear_all,
                  bg="#303030", fg="#8a8a8a",
                  font=("Segoe UI", 8),
                  relief=tk.FLAT, padx=8, pady=2
                  ).pack(side=tk.LEFT, padx=(5, 0))

        tk.Button(btn_frame_small, text="Add Folder",
                  command=self.add_folder,
                  bg="#303030", fg="#8a8a8a",
                  font=("Segoe UI", 8),
                  relief=tk.FLAT, padx=8, pady=2
                  ).pack(side=tk.LEFT, padx=(5, 0))

        # Locking processes panel
        proc_frame = tk.LabelFrame(
            main_frame,
            text=" Processes locking these files ",
            font=("Segoe UI", 9),
            bg=self.panel_bg, fg="#8a8a8a",
            relief=tk.FLAT
        )
        proc_frame.pack(fill=tk.X, pady=(0, 8))

        proc_toolbar = tk.Frame(proc_frame, bg=self.panel_bg)
        proc_toolbar.pack(fill=tk.X, padx=5, pady=(2, 0))

        self.proc_status_label = tk.Label(
            proc_toolbar,
            text="Waiting for targets...",
            bg=self.panel_bg, fg="#8a8a8a",
            font=("Segoe UI", 8)
        )
        self.proc_status_label.pack(side=tk.LEFT, padx=(3, 0))

        tk.Button(proc_toolbar, text="Refresh",
                  command=self.refresh_locking_processes,
                  bg="#303030", fg="#8a8a8a",
                  font=("Segoe UI", 8),
                  relief=tk.FLAT, padx=6, pady=0
                  ).pack(side=tk.RIGHT, padx=2)

        proc_canvas_frame = tk.Frame(proc_frame, bg=self.panel_bg)
        proc_canvas_frame.pack(fill=tk.X, padx=5, pady=(2, 5))

        self.proc_canvas = tk.Canvas(
            proc_canvas_frame, bg="#0a0a0a",
            highlightthickness=0, height=110
        )
        self.proc_canvas.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.proc_scrollbar = tk.Scrollbar(
            proc_canvas_frame, orient=tk.VERTICAL,
            command=self.proc_canvas.yview
        )
        self.proc_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.proc_canvas.configure(yscrollcommand=self.proc_scrollbar.set)

        self.proc_inner = tk.Frame(self.proc_canvas, bg="#0a0a0a")
        self._proc_window = self.proc_canvas.create_window(
            (0, 0), window=self.proc_inner, anchor='nw'
        )
        self.proc_inner.bind(
            "<Configure>",
            lambda e: self.proc_canvas.configure(
                scrollregion=self.proc_canvas.bbox("all")
            )
        )
        self.proc_canvas.bind(
            "<Configure>",
            lambda e: self.proc_canvas.itemconfig(
                self._proc_window, width=e.width
            )
        )

        self._show_proc_placeholder("Waiting for targets...")

        action_frame1 = tk.Frame(main_frame, bg=self.bg_color)
        action_frame1.pack(fill=tk.X, pady=(0, 6))

        self.unlock_btn = tk.Button(
            action_frame1, text="🔓 UNLOCK",
            command=self.unlock_file,
            bg=self.accent_color, fg="white",
            font=("Segoe UI", 11, "bold"),
            relief=tk.FLAT, padx=10, pady=9,
            cursor="hand2", state=tk.DISABLED
        )
        self.unlock_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        self.delete_btn = tk.Button(
            action_frame1, text="🗑️ FORCE DELETE",
            command=self.force_delete,
            bg=self.delete_color, fg="white",
            font=("Segoe UI", 11, "bold"),
            relief=tk.FLAT, padx=10, pady=9,
            cursor="hand2", state=tk.DISABLED
        )
        self.delete_btn.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(5, 0))

        action_frame2 = tk.Frame(main_frame, bg=self.bg_color)
        action_frame2.pack(fill=tk.X, pady=(0, 8))

        self.move_btn = tk.Button(
            action_frame2, text="📂 UNLOCK & MOVE",
            command=self.unlock_and_move,
            bg=self.move_color, fg="white",
            font=("Segoe UI", 11, "bold"),
            relief=tk.FLAT, padx=10, pady=9,
            cursor="hand2", state=tk.DISABLED
        )
        self.move_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        self.copy_btn = tk.Button(
            action_frame2, text="📋 UNLOCK & COPY",
            command=self.unlock_and_copy,
            bg=self.copy_color, fg="white",
            font=("Segoe UI", 11, "bold"),
            relief=tk.FLAT, padx=10, pady=9,
            cursor="hand2", state=tk.DISABLED
        )
        self.copy_btn.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(5, 0))

        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')

        log_frame = tk.LabelFrame(
            main_frame, text=" Operation Log ",
            font=("Segoe UI", 9),
            bg=self.panel_bg, fg="#8a8a8a",
            relief=tk.FLAT
        )
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 6))

        self.log_text = tk.Text(
            log_frame, bg="#0a0a0a", fg=self.success_color,
            font=("Consolas", 8), height=6,
            relief=tk.FLAT, borderwidth=0
        )
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        footer_frame = tk.Frame(main_frame, bg=self.bg_color)
        footer_frame.pack(fill=tk.X, pady=(3, 0))

        credits_btn = tk.Button(
            footer_frame, text="Credits",
            command=self.show_credits,
            bg="#303030", fg="#8a8a8a",
            font=("Segoe UI", 8),
            relief=tk.FLAT, padx=10, pady=2
        )
        credits_btn.pack(side=tk.RIGHT)

    # ============================================================
    # Locking processes panel
    # ============================================================
    def _show_proc_placeholder(self, text):
        for w in self.proc_inner.winfo_children():
            w.destroy()
        tk.Label(
            self.proc_inner, text=text,
            bg="#0a0a0a", fg="#8a8a8a",
            font=("Segoe UI", 9)
        ).pack(pady=15)
        self._icon_refs = []

    def schedule_process_refresh(self):
        if self._proc_refresh_after_id:
            try:
                self.root.after_cancel(self._proc_refresh_after_id)
            except Exception:
                pass
        self._proc_refresh_after_id = self.root.after(
            200, self._do_refresh_locking_processes
        )

    def refresh_locking_processes(self):
        if self._proc_refresh_after_id:
            try:
                self.root.after_cancel(self._proc_refresh_after_id)
            except Exception:
                pass
            self._proc_refresh_after_id = None
        self._do_refresh_locking_processes()

    def _do_refresh_locking_processes(self):
        self._proc_refresh_after_id = None

        if not self.target_paths:
            self.proc_status_label.config(text="Waiting for targets...")
            self._show_proc_placeholder("No targets selected")
            return

        valid = [p for p in self.target_paths if os.path.exists(p)]
        if not valid:
            self.proc_status_label.config(text="No valid targets")
            self._show_proc_placeholder("No valid paths")
            return

        self.proc_status_label.config(text="Scanning...")
        self._show_proc_placeholder("Scanning for locking processes...")

        def worker():
            try:
                procs = self.find_locking_processes_rm(valid)
                if procs is None:
                    procs = []
                    seen = set()
                    for p in valid:
                        try:
                            for pid in self.find_locking_processes_psutil(p):
                                if pid in seen:
                                    continue
                                seen.add(pid)
                                try:
                                    name = psutil.Process(pid).name()
                                except Exception:
                                    name = f"PID {pid}"
                                procs.append({"pid": pid, "name": name})
                        except Exception:
                            continue
                self.root.after(
                    0, lambda p=list(procs): self._populate_proc_list(p)
                )
            except Exception as e:
                self.root.after(
                    0, lambda err=str(e): self._proc_error(err)
                )

        threading.Thread(target=worker, daemon=True).start()

    def _proc_error(self, err):
        self.proc_status_label.config(text=f"Error: {err[:40]}")
        self._show_proc_placeholder(f"Error: {err[:60]}")

    def _populate_proc_list(self, procs):
        if not self.proc_inner.winfo_exists():
            return

        for w in self.proc_inner.winfo_children():
            w.destroy()
        self._icon_refs = []

        if not procs:
            self.proc_status_label.config(text="No locking processes found")
            self._show_proc_placeholder("No locking processes detected")
            return

        seen = set()
        uniq = []
        for p in procs:
            pid = p.get("pid")
            if pid and pid not in seen:
                seen.add(pid)
                uniq.append(p)

        self.proc_status_label.config(
            text=f"{len(uniq)} process(es) locking files"
        )

        for p in uniq:
            pid = p.get("pid")
            name = p.get("name", f"PID {pid}")

            try:
                row = tk.Frame(self.proc_inner, bg="#0a0a0a")
                row.pack(fill=tk.X, padx=3, pady=1)

                # Full icon extraction (larger size for clarity)
                icon_photo = None
                try:
                    exe_path = psutil.Process(pid).exe()
                    if exe_path:
                        cache_key = exe_path.lower()
                        if cache_key in self._proc_icon_cache:
                            icon_photo = self._proc_icon_cache[cache_key]
                        else:
                            icon_photo = extract_process_icon(exe_path, 24)
                            self._proc_icon_cache[cache_key] = icon_photo
                except Exception:
                    pass

                if icon_photo:
                    self._icon_refs.append(icon_photo)
                    icon_lbl = tk.Label(
                        row, image=icon_photo, bg="#0a0a0a"
                    )
                else:
                    icon_lbl = tk.Label(
                        row, text="⚙", bg="#0a0a0a",
                        fg=self.accent_color,
                        font=("Segoe UI", 13)
                    )
                icon_lbl.pack(side=tk.LEFT, padx=(3, 6))

                # Process name only (NO path)
                name_lbl = tk.Label(
                    row, text=name, bg="#0a0a0a",
                    fg=self.fg_color,
                    font=("Segoe UI", 9, "bold"),
                    anchor='w'
                )
                name_lbl.pack(side=tk.LEFT)

                pid_lbl = tk.Label(
                    row, text=f"PID: {pid}",
                    bg="#0a0a0a", fg="#8a8a8a",
                    font=("Consolas", 8),
                    anchor='w'
                )
                pid_lbl.pack(side=tk.LEFT, padx=(10, 5))

                kill_btn = tk.Button(
                    row, text="Kill",
                    command=lambda _p=pid: self.kill_single_process(_p),
                    bg=self.delete_color, fg="white",
                    font=("Segoe UI", 7),
                    relief=tk.FLAT, padx=6, pady=0,
                    cursor="hand2"
                )
                kill_btn.pack(side=tk.RIGHT, padx=3)
            except Exception:
                continue

        self.proc_canvas.update_idletasks()
        try:
            self.proc_canvas.configure(
                scrollregion=self.proc_canvas.bbox("all")
            )
        except Exception:
            pass

    def kill_single_process(self, pid):
        """Kill ONLY this specific PID - never kill parent tree (like iObit)."""
        try:
            killed = False
            # Method 1: Direct TerminateProcess - kills only this process
            try:
                handle = kernel32.OpenProcess(0x0001, False, pid)
                if handle:
                    kernel32.TerminateProcess(handle, 0)
                    kernel32.CloseHandle(handle)
                    killed = True
            except Exception:
                pass

            # Method 2: taskkill without /T (no tree kill)
            if not killed:
                try:
                    result = self.run_command_safe(
                        f'taskkill /F /PID {pid}', timeout=5
                    )
                    if result and result.returncode == 0:
                        killed = True
                except Exception:
                    pass

            if killed:
                self.log_message(
                    f"✅ Killed PID {pid} (single process, not tree)"
                )
            else:
                self.log_message(f"⚠️ Could not kill PID {pid}")

            time.sleep(0.3)
            self.schedule_process_refresh()
        except Exception as e:
            self.log_message(f"❌ Kill {pid} failed: {e}")

    # ============================================================
    # Target management
    # ============================================================
    def browse_items(self):
        try:
            paths = filedialog.askopenfilenames(
                parent=self.root,
                title="Select files (hold Ctrl for multiple)",
                filetypes=[("All Files", "*.*")],
            )
            if paths:
                added = 0
                for p in paths:
                    try:
                        ap = os.path.abspath(p)
                        if ap not in self.target_paths:
                            self.target_paths.append(ap)
                            added += 1
                    except Exception:
                        continue
                if added:
                    self.refresh_list()
                    self.schedule_process_refresh()
        except Exception as e:
            self.log_message(f"❌ Browse error: {str(e)}")

    def add_folder(self):
        try:
            folder = filedialog.askdirectory(
                parent=self.root, title="Select folder to add"
            )
            if folder:
                ap = os.path.abspath(folder)
                if ap not in self.target_paths:
                    self.target_paths.append(ap)
                    self.refresh_list()
                    self.schedule_process_refresh()
        except Exception as e:
            self.log_message(f"❌ Folder browse error: {str(e)}")

    def add_from_entry(self):
        try:
            raw = self.path_entry.get().strip()
            if not raw:
                return
            raw = raw.strip('"').strip("'")
            if ';' in raw and not os.path.exists(raw):
                parts = [
                    x.strip().strip('"').strip("'")
                    for x in raw.split(';') if x.strip()
                ]
            else:
                parts = [raw]

            added = 0
            for p in parts:
                try:
                    ap = os.path.abspath(p)
                    if os.path.exists(ap) and ap not in self.target_paths:
                        self.target_paths.append(ap)
                        added += 1
                except Exception:
                    continue

            if added:
                self.refresh_list()
                self.schedule_process_refresh()
                self.path_entry.delete(0, tk.END)
            else:
                messagebox.showerror("Error", f"Path(s) do not exist:\n{raw}")
        except Exception as e:
            self.log_message(f"❌ Add error: {str(e)}")

    def remove_selected(self):
        try:
            selected = self.target_listbox.curselection()
            for idx in reversed(selected):
                if 0 <= idx < len(self.target_paths):
                    del self.target_paths[idx]
            self.refresh_list()
            self.schedule_process_refresh()
        except Exception as e:
            self.log_message(f"❌ Remove error: {str(e)}")

    def clear_all(self):
        self.target_paths.clear()
        self.refresh_list()
        self.schedule_process_refresh()

    def refresh_list(self):
        try:
            self.target_listbox.delete(0, tk.END)
            for p in self.target_paths:
                try:
                    if os.path.isdir(p):
                        self.target_listbox.insert(tk.END, f"📁 {p}")
                    else:
                        self.target_listbox.insert(tk.END, f"📄 {p}")
                except Exception:
                    self.target_listbox.insert(tk.END, f"?  {p}")

            count = len(self.target_paths)
            if count == 0:
                self.info_label.config(
                    text="No items selected - drag & drop files/folders here",
                    fg="#8a8a8a"
                )
                self.unlock_btn.config(state=tk.DISABLED)
                self.delete_btn.config(state=tk.DISABLED)
                self.move_btn.config(state=tk.DISABLED)
                self.copy_btn.config(state=tk.DISABLED)
            else:
                self.info_label.config(
                    text=f"{count} item(s) selected",
                    fg=self.success_color
                )
                self.unlock_btn.config(state=tk.NORMAL)
                self.delete_btn.config(state=tk.NORMAL)
                self.move_btn.config(state=tk.NORMAL)
                self.copy_btn.config(state=tk.NORMAL)
        except Exception as e:
            self.log_message(f"❌ Refresh error: {str(e)}")

    def show_credits(self):
        CreditsWindow(self.root)

    def log_message(self, message):
        try:
            timestamp = datetime.now().strftime("%H:%M:%S")
            log_line = f"[{timestamp}] {message}\n"
            self.log_text.insert(tk.END, log_line)
            self.log_text.see(tk.END)
        except Exception:
            pass

    def start_processing(self, text="Processing..."):
        try:
            self.is_processing = True
            self.unlock_btn.config(state=tk.DISABLED, text=text)
            self.delete_btn.config(state=tk.DISABLED)
            self.move_btn.config(state=tk.DISABLED)
            self.copy_btn.config(state=tk.DISABLED)
            self.progress.pack(fill=tk.X, pady=4)
            self.progress.start()
        except Exception as e:
            self.log_message(f"❌ UI update error: {str(e)}")

    def stop_processing(self):
        try:
            self.is_processing = False
            self.unlock_btn.config(state=tk.NORMAL, text="🔓 UNLOCK")
            self.delete_btn.config(state=tk.NORMAL, text="🗑️ FORCE DELETE")
            self.move_btn.config(state=tk.NORMAL, text="📂 UNLOCK & MOVE")
            self.copy_btn.config(state=tk.NORMAL, text="📋 UNLOCK & COPY")
            self.progress.stop()
            self.progress.pack_forget()
        except Exception:
            pass

    def validate_paths(self):
        if not self.target_paths:
            messagebox.showwarning(
                "Warning", "Please select at least one file or folder!"
            )
            return False

        valid = []
        for p in self.target_paths:
            if os.path.exists(p):
                valid.append(p)
            else:
                self.log_message(f"⚠️ Path does not exist, skipping: {p}")

        if not valid:
            messagebox.showerror(
                "Error", "None of the selected paths exist!"
            )
            return False

        self.target_paths = valid
        self.refresh_list()
        return True

    def unlock_file(self):
        try:
            if not self.validate_paths():
                return
            self.start_processing("UNLOCKING...")
            self.log_text.delete(1.0, tk.END)
            self.log_message("=== Starting Unlock Operation ===")
            threading.Thread(
                target=self.perform_unlock_operation, args=(False,), daemon=True
            ).start()
        except Exception as e:
            self.log_message(f"❌ Unlock error: {str(e)}")
            self.stop_processing()

    def force_delete(self):
        try:
            if not self.validate_paths():
                return
            count = len(self.target_paths)
            confirm = messagebox.askyesno(
                "⚠️ CONFIRM FORCE DELETE",
                f"WARNING: This will FORCE DELETE {count} item(s)!\n\n"
                f"• Will terminate ONLY the process that holds the lock\n"
                f"• Will take ownership and set permissions\n"
                f"• Will permanently DELETE\n\n"
                f"Are you absolutely sure?",
                icon='warning'
            )
            if not confirm:
                return
            self.start_processing("FORCE DELETING...")
            self.log_text.delete(1.0, tk.END)
            self.log_message("=== Starting Force Delete Operation ===")
            threading.Thread(
                target=self.perform_unlock_operation, args=(True,), daemon=True
            ).start()
        except Exception as e:
            self.log_message(f"❌ Force delete error: {str(e)}")
            self.stop_processing()

    def unlock_and_move(self):
        try:
            if not self.validate_paths():
                return
            dest_dir = filedialog.askdirectory(
                title="Select destination folder to MOVE to"
            )
            if not dest_dir:
                return
            count = len(self.target_paths)
            confirm = messagebox.askyesno(
                "⚠️ CONFIRM UNLOCK & MOVE",
                f"This will UNLOCK and MOVE {count} item(s)!\n\n"
                f"Destination: {dest_dir}\n\n"
                f"• Only the specific locking process will be terminated\n\n"
                f"Continue?",
                icon='question'
            )
            if not confirm:
                return
            self.start_processing("UNLOCK & MOVING...")
            self.log_text.delete(1.0, tk.END)
            self.log_message("=== Starting Unlock & Move Operation ===")
            threading.Thread(
                target=self.perform_unlock_and_move,
                args=(dest_dir,), daemon=True
            ).start()
        except Exception as e:
            self.log_message(f"❌ Unlock & Move error: {str(e)}")
            self.stop_processing()

    def unlock_and_copy(self):
        try:
            if not self.validate_paths():
                return
            dest_dir = filedialog.askdirectory(
                title="Select destination folder to COPY to"
            )
            if not dest_dir:
                return
            count = len(self.target_paths)
            confirm = messagebox.askyesno(
                "⚠️ CONFIRM UNLOCK & COPY",
                f"This will UNLOCK and COPY {count} item(s)!\n\n"
                f"Destination: {dest_dir}\n\n"
                f"• Only the specific locking process will be terminated\n\n"
                f"Continue?",
                icon='question'
            )
            if not confirm:
                return
            self.start_processing("UNLOCK & COPYING...")
            self.log_text.delete(1.0, tk.END)
            self.log_message("=== Starting Unlock & Copy Operation ===")
            threading.Thread(
                target=self.perform_unlock_and_copy,
                args=(dest_dir,), daemon=True
            ).start()
        except Exception as e:
            self.log_message(f"❌ Unlock & Copy error: {str(e)}")
            self.stop_processing()

    # ============================================================
    # Helpers
    # ============================================================
    def run_command_safe(self, cmd, timeout=10):
        try:
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = subprocess.SW_HIDE
            return subprocess.run(
                cmd, shell=True, capture_output=True, timeout=timeout,
                startupinfo=startupinfo,
                encoding='utf-8', errors='ignore'
            )
        except subprocess.TimeoutExpired:
            return None
        except Exception as e:
            self.log_message(f"⚠️ Command error: {str(e)}")
            return None

    def enable_privilege(self, privilege_name):
        try:
            process_id = kernel32.GetCurrentProcessId()
            process_handle = kernel32.OpenProcess(
                PROCESS_QUERY_INFORMATION, False, process_id
            )
            if not process_handle:
                return False

            token = ctypes.c_void_p()
            if not advapi32.OpenProcessToken(
                process_handle,
                TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY,
                ctypes.byref(token)
            ):
                kernel32.CloseHandle(process_handle)
                return False

            luid = LUID()
            if not advapi32.LookupPrivilegeValueW(
                None, ctypes.c_wchar_p(privilege_name), ctypes.byref(luid)
            ):
                kernel32.CloseHandle(process_handle)
                kernel32.CloseHandle(token)
                return False

            tp = TOKEN_PRIVILEGES()
            tp.PrivilegeCount = 1
            tp.Privileges[0].Luid = luid
            tp.Privileges[0].Attributes = SE_PRIVILEGE_ENABLED

            prev = TOKEN_PRIVILEGES()
            ret_len = ctypes.c_ulong()

            if not advapi32.AdjustTokenPrivileges(
                token, False, ctypes.byref(tp), ctypes.sizeof(tp),
                ctypes.byref(prev), ctypes.byref(ret_len)
            ):
                kernel32.CloseHandle(process_handle)
                kernel32.CloseHandle(token)
                return False

            err = kernel32.GetLastError()
            kernel32.CloseHandle(process_handle)
            kernel32.CloseHandle(token)
            return err == 0
        except Exception:
            return False

    def enable_all_privileges(self):
        privs = [
            "SeDebugPrivilege",
            "SeTakeOwnershipPrivilege",
            "SeBackupPrivilege",
            "SeRestorePrivilege",
        ]
        enabled = 0
        for p in privs:
            if self.enable_privilege(p):
                enabled += 1
        self.log_message(f"Attempted enable: {enabled}/{len(privs)} privileges")

        # Real verification via whoami /priv (short summary)
        self.verify_privileges_active()
        return enabled > 0

    def verify_privileges_active(self):
        """Use PowerShell (fallback: whoami /priv) to verify the 4 privileges
        are actually enabled in the current token. Logs short summary."""
        try:
            # Primary: PowerShell with filter
            ps_cmd = (
                'powershell -NoProfile -Command "'
                'whoami /priv | Select-String -Pattern '
                'SeDebugPrivilege|SeTakeOwnershipPrivilege|'
                'SeBackupPrivilege|SeRestorePrivilege'
                '"'
            )
            result = self.run_command_safe(ps_cmd, timeout=8)

            output = ''
            if result and result.returncode == 0 and result.stdout:
                output = result.stdout
            else:
                # Fallback: direct whoami
                result = self.run_command_safe('whoami /priv', timeout=5)
                if result and result.stdout:
                    output = result.stdout

            if not output:
                self.log_message("⚠️ Privilege verification: no output")
                return {}

            priv_map = {
                'sedebugprivilege': 'Debug',
                'setakeownershipprivilege': 'TakeOwn',
                'sebackupprivilege': 'Backup',
                'serestoreprivilege': 'Restore',
            }
            results = {}
            for line in output.splitlines():
                ll = line.lower()
                for priv_key, short_name in priv_map.items():
                    if priv_key in ll:
                        if 'enabled' in ll:
                            results[short_name] = True
                        elif 'disabled' in ll:
                            results[short_name] = False
                        break

            if results:
                parts = []
                for short in ['Debug', 'TakeOwn', 'Backup', 'Restore']:
                    if short in results:
                        mark = '✓' if results[short] else '✗'
                        parts.append(f"{short}={mark}")
                    else:
                        parts.append(f"{short}=?")
                self.log_message(f"Privilege check: {' | '.join(parts)}")
                return results

            self.log_message("⚠️ Privilege check: could not parse output")
            return {}
        except Exception as e:
            self.log_message(f"⚠️ Privilege verify failed: {e}")
            return {}

    def verify_admin_status(self):
        try:
            is_admin = ctypes.windll.shell32.IsUserAnAdmin() != 0
            self.log_message(
                "✅ Running as Administrator"
                if is_admin else "❌ NOT running as Administrator"
            )
            return is_admin
        except Exception:
            return False

    # ============================================================
    # Locking process detection
    # ============================================================
    def find_locking_processes_rm(self, paths):
        try:
            rstrtmgr = ctypes.WinDLL('rstrtmgr')
        except OSError:
            return None

        try:
            rstrtmgr.RmStartSession.restype = wintypes.DWORD
            rstrtmgr.RmStartSession.argtypes = [
                ctypes.POINTER(wintypes.DWORD),
                wintypes.DWORD,
                wintypes.LPWSTR,
            ]
            rstrtmgr.RmRegisterResources.restype = wintypes.DWORD
            rstrtmgr.RmRegisterResources.argtypes = [
                wintypes.DWORD,
                wintypes.UINT,
                ctypes.POINTER(wintypes.LPCWSTR),
                wintypes.UINT,
                ctypes.c_void_p,
                wintypes.UINT,
                ctypes.POINTER(wintypes.LPCWSTR),
            ]
            rstrtmgr.RmGetList.restype = wintypes.DWORD
            rstrtmgr.RmGetList.argtypes = [
                wintypes.DWORD,
                ctypes.POINTER(wintypes.UINT),
                ctypes.POINTER(wintypes.UINT),
                ctypes.POINTER(RM_PROCESS_INFO),
                ctypes.POINTER(wintypes.DWORD),
            ]
            rstrtmgr.RmEndSession.restype = wintypes.DWORD
            rstrtmgr.RmEndSession.argtypes = [wintypes.DWORD]

            session_handle = wintypes.DWORD()
            session_key = ctypes.create_unicode_buffer(256)

            ret = rstrtmgr.RmStartSession(
                ctypes.byref(session_handle), 0, session_key
            )
            if ret != 0:
                return None

            try:
                path_array = (wintypes.LPCWSTR * len(paths))(
                    *[ctypes.c_wchar_p(p) for p in paths]
                )
                ret = rstrtmgr.RmRegisterResources(
                    session_handle.value,
                    len(paths), path_array,
                    0, None, 0, None
                )
                if ret != 0:
                    return []

                needed = wintypes.UINT(0)
                count = wintypes.UINT(0)
                reboot_reasons = wintypes.DWORD(0)

                rstrtmgr.RmGetList(
                    session_handle.value,
                    ctypes.byref(needed),
                    ctypes.byref(count),
                    None,
                    ctypes.byref(reboot_reasons)
                )

                if needed.value == 0:
                    return []

                proc_array = (RM_PROCESS_INFO * needed.value)()
                count = wintypes.UINT(needed.value)

                ret = rstrtmgr.RmGetList(
                    session_handle.value,
                    ctypes.byref(needed),
                    ctypes.byref(count),
                    proc_array,
                    ctypes.byref(reboot_reasons)
                )
                if ret != 0:
                    return []

                result = []
                seen = set()
                for i in range(count.value):
                    pi = proc_array[i]
                    pid = pi.Process.dwProcessId
                    if pid in seen or pid == 0:
                        continue
                    seen.add(pid)
                    result.append({
                        "pid": pid,
                        "name": pi.strAppName or f"PID {pid}"
                    })
                return result
            finally:
                try:
                    rstrtmgr.RmEndSession(session_handle.value)
                except Exception:
                    pass
        except Exception:
            return None

    def find_locking_processes_psutil(self, path):
        processes = []
        try:
            path_lower = os.path.abspath(path).lower()
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    for of in proc.open_files():
                        if path_lower in of.path.lower():
                            if proc.info['pid'] not in processes:
                                processes.append(proc.info['pid'])
                            break
                except (
                    psutil.NoSuchProcess, psutil.AccessDenied,
                    psutil.ZombieProcess
                ):
                    continue
                except Exception:
                    continue
        except Exception:
            pass
        return processes

    def find_locking_processes(self, path):
        try:
            procs = self.find_locking_processes_rm([path])
            if procs is not None:
                for p in procs:
                    self.log_message(
                        f"    Found: PID {p['pid']} ({p['name']})"
                    )
                return [p["pid"] for p in procs]
        except Exception:
            pass

        processes = self.find_locking_processes_psutil(path)
        for pid in processes:
            try:
                name = psutil.Process(pid).name()
            except Exception:
                name = f"PID {pid}"
            self.log_message(f"    Found: PID {pid} ({name})")
        return processes

    def kill_processes(self, pids):
        """Kill ONLY the specific PIDs. Never kill the process tree.
        This matches iObit behavior: parent menu program stays alive."""
        killed = 0
        for pid in pids:
            try:
                # Method 1: Direct TerminateProcess - kills only this process
                terminated = False
                try:
                    handle = kernel32.OpenProcess(0x0001, False, pid)
                    if handle:
                        kernel32.TerminateProcess(handle, 0)
                        kernel32.CloseHandle(handle)
                        terminated = True
                except Exception:
                    pass

                # Method 2: taskkill WITHOUT /T (no tree kill)
                if not terminated:
                    try:
                        result = self.run_command_safe(
                            f'taskkill /F /PID {pid}', timeout=5
                        )
                        if result and result.returncode == 0:
                            terminated = True
                    except Exception:
                        pass

                if terminated:
                    self.log_message(f"    Killed PID {pid} (single, no tree)")
                    killed += 1
                else:
                    self.log_message(f"    ⚠️ Could not kill PID {pid}")
            except Exception as e:
                self.log_message(
                    f"    Failed to kill PID {pid}: {str(e)}"
                )
        return killed

    # ============================================================
    # File operations
    # ============================================================
    def take_ownership(self, path):
        try:
            if os.path.isdir(path):
                cmd = f'takeown /f "{path}" /r /d y'
            else:
                cmd = f'takeown /f "{path}"'
            result = self.run_command_safe(cmd, timeout=10)
            if result:
                output = (result.stdout + result.stderr).lower()
                if result.returncode == 0 or "success" in output:
                    return True
            return False
        except Exception:
            return False

    def set_permissions(self, path):
        try:
            if os.path.isdir(path):
                cmds = [
                    f'icacls "{path}" /grant *S-1-5-32-544:F /t /c /q',
                    f'icacls "{path}" /grant *S-1-5-18:F /t /c /q',
                    f'icacls "{path}" /grant *S-1-1-0:F /t /c /q',
                ]
            else:
                cmds = [
                    f'icacls "{path}" /grant *S-1-5-32-544:F /c /q',
                    f'icacls "{path}" /grant *S-1-5-18:F /c /q',
                    f'icacls "{path}" /grant *S-1-1-0:F /c /q',
                ]
            for cmd in cmds:
                self.run_command_safe(cmd, timeout=10)
            return True
        except Exception:
            return False

    def test_access(self, path):
        try:
            if os.path.isfile(path):
                with open(path, 'rb') as f:
                    f.read(1)
            else:
                os.listdir(path)
            return True
        except Exception:
            return False

    def delete_file(self, path):
        try:
            if os.path.isfile(path):
                os.remove(path)
            else:
                shutil.rmtree(path, ignore_errors=True)
            time.sleep(0.2)
            return not os.path.exists(path)
        except Exception:
            return False

    def delete_with_cmd(self, path):
        try:
            if os.path.isfile(path):
                cmd = f'del /f /q "{path}"'
            else:
                cmd = f'rd /s /q "{path}"'
            self.run_command_safe(cmd, timeout=10)
            time.sleep(0.2)
            return not os.path.exists(path)
        except Exception:
            return False

    def delete_with_powershell(self, path):
        try:
            if os.path.isfile(path):
                cmd = (
                    f'powershell "Remove-Item -Path \'{path}\' '
                    f'-Force -ErrorAction SilentlyContinue"'
                )
            else:
                cmd = (
                    f'powershell "Remove-Item -Path \'{path}\' '
                    f'-Recurse -Force -ErrorAction SilentlyContinue"'
                )
            self.run_command_safe(cmd, timeout=10)
            time.sleep(0.2)
            return not os.path.exists(path)
        except Exception:
            return False

    def schedule_delete_on_reboot(self, path):
        try:
            MOVEFILE_DELAY_UNTIL_REBOOT = 0x4
            return bool(kernel32.MoveFileExW(
                path, None, MOVEFILE_DELAY_UNTIL_REBOOT
            ))
        except Exception:
            return False

    def move_file(self, src_path, dest_dir):
        try:
            dest_path = os.path.join(dest_dir, os.path.basename(src_path))
            counter = 1
            while os.path.exists(dest_path):
                name, ext = os.path.splitext(os.path.basename(src_path))
                if os.path.isdir(src_path):
                    dest_path = os.path.join(
                        dest_dir, f"{name} ({counter})"
                    )
                else:
                    dest_path = os.path.join(
                        dest_dir, f"{name} ({counter}){ext}"
                    )
                counter += 1
            shutil.move(src_path, dest_path)
            time.sleep(0.2)
            return dest_path, not os.path.exists(src_path)
        except Exception as e:
            self.log_message(f"⚠️ Move failed: {str(e)}")
            return None, False

    def copy_file(self, src_path, dest_dir):
        try:
            dest_path = os.path.join(dest_dir, os.path.basename(src_path))
            counter = 1
            while os.path.exists(dest_path):
                name, ext = os.path.splitext(os.path.basename(src_path))
                if os.path.isdir(src_path):
                    dest_path = os.path.join(
                        dest_dir, f"{name} ({counter})"
                    )
                else:
                    dest_path = os.path.join(
                        dest_dir, f"{name} ({counter}){ext}"
                    )
                counter += 1
            if os.path.isfile(src_path):
                shutil.copy2(src_path, dest_path)
            else:
                shutil.copytree(src_path, dest_path, dirs_exist_ok=True)
            time.sleep(0.2)
            return dest_path, os.path.exists(dest_path)
        except Exception as e:
            self.log_message(f"⚠️ Copy failed: {str(e)}")
            return None, False

    def show_admin_error(self):
        messagebox.showerror(
            "Administrator Required",
            "This program MUST run with Administrator privileges!\n\n"
            "Please:\n"
            "1. Close the program\n"
            "2. Right-click on the executable\n"
            "3. Select 'Run as administrator'"
        )

    # ============================================================
    # Operations
    # ============================================================
    def process_single_item_unlock(self, path, delete_after):
        try:
            self.log_message(
                f"\n--- Processing: {os.path.basename(path)} ---"
            )
            processes = self.find_locking_processes(path)
            if processes:
                self.log_message(
                    f"Found {len(processes)} locking process(es)"
                )
                killed = self.kill_processes(processes)
                self.log_message(f"Killed {killed} process(es) (single only)")
                time.sleep(0.3)
            else:
                self.log_message("No locking processes found")

            self.log_message("Taking ownership...")
            s1 = self.take_ownership(path)
            self.log_message(f"  Ownership: {'✓' if s1 else '✗'}")

            self.log_message("Setting permissions...")
            s2 = self.set_permissions(path)
            self.log_message(f"  Permissions: {'✓' if s2 else '✗'}")

            self.log_message("Testing access...")
            unlocked = self.test_access(path)
            self.log_message(f"  Access test: {'✓' if unlocked else '✗'}")

            if delete_after:
                if unlocked or s1 or s2:
                    deleted = self.delete_file(path)
                    if not deleted:
                        deleted = self.delete_with_cmd(path)
                    if not deleted:
                        deleted = self.delete_with_powershell(path)
                    if deleted:
                        self.log_message(
                            f"✅ Deleted: {os.path.basename(path)}"
                        )
                        return True, "deleted"
                    if self.schedule_delete_on_reboot(path):
                        self.log_message(
                            f"⚠️ Scheduled for delete on reboot: "
                            f"{os.path.basename(path)}"
                        )
                        return True, "scheduled"
                    self.log_message(
                        f"❌ Failed to delete: {os.path.basename(path)}"
                    )
                    return False, "delete_failed"
                self.log_message(
                    f"❌ Could not access: {os.path.basename(path)}"
                )
                return False, "access_failed"
            else:
                if unlocked:
                    self.log_message(
                        f"✅ Unlocked: {os.path.basename(path)}"
                    )
                    return True, "unlocked"
                elif s1 or s2:
                    self.log_message(
                        f"⚠️ Partially unlocked: {os.path.basename(path)}"
                    )
                    return True, "partial"
                self.log_message(
                    f"❌ Failed to unlock: {os.path.basename(path)}"
                )
                return False, "unlock_failed"
        except Exception as e:
            self.log_message(
                f"❌ Error processing {os.path.basename(path)}: {str(e)}"
            )
            return False, "error"

    def perform_unlock_operation(self, delete_after=False):
        try:
            self.log_message("=== Checking Administrator Status ===")
            if not self.verify_admin_status():
                self.log_message(
                    "❌ CRITICAL: Program must run as Administrator!"
                )
                self.root.after(0, self.show_admin_error)
                return

            self.log_message("=== Enabling Required Privileges ===")
            self.enable_all_privileges()

            results = []
            for path in list(self.target_paths):
                results.append(
                    self.process_single_item_unlock(path, delete_after)
                )

            success_count = sum(1 for s, _ in results if s)
            total = len(results)
            self.log_message(
                f"\n=== SUMMARY: {success_count}/{total} successful ==="
            )

            if delete_after:
                if success_count == total:
                    self.root.after(0, lambda: messagebox.showinfo(
                        "Success",
                        f"✅ Successfully deleted {success_count} item(s)!"
                    ))
                elif success_count > 0:
                    self.root.after(0, lambda: messagebox.showwarning(
                        "Partial Success",
                        f"⚠️ Deleted {success_count}/{total} item(s).\n"
                        f"Check log for details."
                    ))
                else:
                    self.root.after(0, lambda: messagebox.showerror(
                        "Failed",
                        f"❌ Failed to delete all {total} item(s).\n"
                        f"Check log for details."
                    ))
                self.root.after(0, lambda: self.target_paths.clear())
                self.root.after(0, self.refresh_list)
            else:
                if success_count == total:
                    self.root.after(0, lambda: messagebox.showinfo(
                        "Success",
                        f"✅ Successfully unlocked {success_count} item(s)!"
                    ))
                elif success_count > 0:
                    self.root.after(0, lambda: messagebox.showwarning(
                        "Partial Success",
                        f"⚠️ Unlocked {success_count}/{total} item(s).\n"
                        f"Check log for details."
                    ))
                else:
                    self.root.after(0, lambda: messagebox.showerror(
                        "Failed",
                        f"❌ Failed to unlock all {total} item(s).\n"
                        f"Check log for details."
                    ))
        except Exception as e:
            self.log_message(f"❌ CRITICAL ERROR: {str(e)}")
            self.log_message(f"Traceback: {traceback.format_exc()}")
        finally:
            self.root.after(0, self.stop_processing)
            self.root.after(0, self.schedule_process_refresh)

    def process_single_item_move_copy(self, path, dest_dir, is_move):
        try:
            self.log_message(
                f"\n--- Processing: {os.path.basename(path)} ---"
            )
            processes = self.find_locking_processes(path)
            if processes:
                self.log_message(
                    f"Found {len(processes)} locking process(es)"
                )
                killed = self.kill_processes(processes)
                self.log_message(f"Killed {killed} process(es) (single only)")
                time.sleep(0.3)
            else:
                self.log_message("No locking processes found")

            self.log_message("Taking ownership...")
            s1 = self.take_ownership(path)
            self.log_message(f"  Ownership: {'✓' if s1 else '✗'}")

            self.log_message("Setting permissions...")
            s2 = self.set_permissions(path)
            self.log_message(f"  Permissions: {'✓' if s2 else '✗'}")

            self.log_message("Testing access...")
            unlocked = self.test_access(path)
            self.log_message(f"  Access test: {'✓' if unlocked else '✗'}")

            if unlocked or s1 or s2:
                if is_move:
                    self.log_message(f"Moving to: {dest_dir}")
                    dest_path, success = self.move_file(path, dest_dir)
                else:
                    self.log_message(f"Copying to: {dest_dir}")
                    dest_path, success = self.copy_file(path, dest_dir)

                if success:
                    action = "moved" if is_move else "copied"
                    self.log_message(
                        f"✅ {action.capitalize()}: "
                        f"{os.path.basename(path)} -> {dest_path}"
                    )
                    return True, action
                action = "move" if is_move else "copy"
                self.log_message(
                    f"❌ Failed to {action}: {os.path.basename(path)}"
                )
                return False, f"{action}_failed"
            else:
                self.log_message(
                    f"❌ Could not access: {os.path.basename(path)}"
                )
                return False, "access_failed"
        except Exception as e:
            self.log_message(
                f"❌ Error processing {os.path.basename(path)}: {str(e)}"
            )
            return False, "error"

    def perform_unlock_and_move(self, dest_dir):
        try:
            self.log_message("=== Checking Administrator Status ===")
            if not self.verify_admin_status():
                self.log_message(
                    "❌ CRITICAL: Program must run as Administrator!"
                )
                self.root.after(0, self.show_admin_error)
                return

            self.log_message("=== Enabling Required Privileges ===")
            self.enable_all_privileges()

            results = []
            for path in list(self.target_paths):
                results.append(
                    self.process_single_item_move_copy(
                        path, dest_dir, True
                    )
                )

            success_count = sum(1 for s, _ in results if s)
            total = len(results)
            self.log_message(
                f"\n=== SUMMARY: {success_count}/{total} moved ==="
            )

            if success_count == total:
                self.root.after(0, lambda: messagebox.showinfo(
                    "Success",
                    f"✅ Successfully moved {success_count} item(s)!"
                ))
            elif success_count > 0:
                self.root.after(0, lambda: messagebox.showwarning(
                    "Partial Success",
                    f"⚠️ Moved {success_count}/{total} item(s).\n"
                    f"Check log for details."
                ))
            else:
                self.root.after(0, lambda: messagebox.showerror(
                    "Failed",
                    f"❌ Failed to move all {total} item(s).\n"
                    f"Check log for details."
                ))

            self.root.after(0, lambda: self.target_paths.clear())
            self.root.after(0, self.refresh_list)
        except Exception as e:
            self.log_message(f"❌ CRITICAL ERROR: {str(e)}")
            self.log_message(f"Traceback: {traceback.format_exc()}")
        finally:
            self.root.after(0, self.stop_processing)
            self.root.after(0, self.schedule_process_refresh)

    def perform_unlock_and_copy(self, dest_dir):
        try:
            self.log_message("=== Checking Administrator Status ===")
            if not self.verify_admin_status():
                self.log_message(
                    "❌ CRITICAL: Program must run as Administrator!"
                )
                self.root.after(0, self.show_admin_error)
                return

            self.log_message("=== Enabling Required Privileges ===")
            self.enable_all_privileges()

            results = []
            for path in list(self.target_paths):
                results.append(
                    self.process_single_item_move_copy(
                        path, dest_dir, False
                    )
                )

            success_count = sum(1 for s, _ in results if s)
            total = len(results)
            self.log_message(
                f"\n=== SUMMARY: {success_count}/{total} copied ==="
            )

            if success_count == total:
                self.root.after(0, lambda: messagebox.showinfo(
                    "Success",
                    f"✅ Successfully copied {success_count} item(s)!"
                ))
            elif success_count > 0:
                self.root.after(0, lambda: messagebox.showwarning(
                    "Partial Success",
                    f"⚠️ Copied {success_count}/{total} item(s).\n"
                    f"Check log for details."
                ))
            else:
                self.root.after(0, lambda: messagebox.showerror(
                    "Failed",
                    f"❌ Failed to copy all {total} item(s).\n"
                    f"Check log for details."
                ))
        except Exception as e:
            self.log_message(f"❌ CRITICAL ERROR: {str(e)}")
            self.log_message(f"Traceback: {traceback.format_exc()}")
        finally:
            self.root.after(0, self.stop_processing)
            self.root.after(0, self.schedule_process_refresh)


# ============================================================
# Entry point
# ============================================================
def main():
    try:
        is_admin = ctypes.windll.shell32.IsUserAnAdmin()
    except Exception:
        is_admin = False

    if not is_admin:
        try:
            ctypes.windll.shell32.ShellExecuteW(
                None, "runas", sys.executable,
                " ".join(sys.argv), None, 1
            )
        except Exception:
            try:
                messagebox.showerror(
                    "Error",
                    "This program requires Administrator privileges!\n\n"
                    "Please right-click and select 'Run as administrator'"
                )
            except Exception:
                pass
        sys.exit(0)

    root = tk.Tk()

    try:
        if hasattr(sys, '_MEIPASS'):
            icon_path = os.path.join(sys._MEIPASS, 'icon.ico')
        else:
            icon_path = 'icon.ico'
        root.iconbitmap(default=icon_path)
    except Exception:
        pass

    app = AdvancedUnlocker(root)

    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')

    root.mainloop()


if __name__ == "__main__":
    try:
        import psutil  # noqa: F401
    except ImportError:
        try:
            ctypes.windll.user32.MessageBoxW(
                0,
                "Missing required module: psutil\n\n"
                "Please install it manually:\n"
                "  pip install psutil",
                "Arasswys Unlocker",
                0x10
            )
        except Exception:
            pass
        sys.exit(1)

    main()