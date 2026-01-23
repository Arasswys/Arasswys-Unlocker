import os
import sys
import ctypes
import subprocess
import threading
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import psutil
from datetime import datetime
import shutil
import tempfile
import webbrowser
import traceback

# Windows API
kernel32 = ctypes.windll.kernel32
advapi32 = ctypes.windll.advapi32

# Windows Constants
SE_PRIVILEGE_ENABLED = 0x00000002
TOKEN_ADJUST_PRIVILEGES = 0x0020
TOKEN_QUERY = 0x0008
PROCESS_QUERY_INFORMATION = 0x0400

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

class CreditsWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Credits")
        self.window.geometry("300x150")
        self.window.resizable(False, False)
        self.window.configure(bg="#0c0c0c")
        
        # Center the window
        self.window.update_idletasks()
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry(f'{width}x{height}+{x}+{y}')
        
        # Make window stay on top
        self.window.transient(parent)
        self.window.grab_set()
        
        # Build UI
        self.build_ui()
        
    def build_ui(self):
        # Main container
        main_frame = tk.Frame(self.window, bg="#0c0c0c")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Title
        tk.Label(main_frame, text="🔓 Arasswys Unlocker", 
                font=("Segoe UI", 12, "bold"), 
                bg="#0c0c0c", fg="#0078d4").pack(pady=(0, 15))
        
        # Credits text
        credits_frame = tk.Frame(main_frame, bg="#0c0c0c")
        credits_frame.pack(fill=tk.X, pady=(0, 10))
        
        tk.Label(credits_frame, text="Developed by", 
                font=("Segoe UI", 9), 
                bg="#0c0c0c", fg="#8a8a8a").pack()
        
        tk.Label(credits_frame, text="youtube.com/@Slotshz", 
                font=("Segoe UI", 11, "bold"), 
                bg="#0c0c0c", fg="#ffffff").pack()
        
        # YouTube link
        yt_frame = tk.Frame(main_frame, bg="#0c0c0c")
        yt_frame.pack(fill=tk.X, pady=(10, 0))
        
        tk.Label(yt_frame, text="YouTube Channel:", 
                font=("Segoe UI", 9), 
                bg="#0c0c0c", fg="#8a8a8a").pack()
        
        # Clickable YouTube link
        yt_link = tk.Label(yt_frame, text="youtube.com/@Slotshz", 
                          font=("Segoe UI", 10, "underline"), 
                          bg="#0c0c0c", fg="#0078d4",
                          cursor="hand2")
        yt_link.pack(pady=(5, 0))
        yt_link.bind("<Button-1>", lambda e: webbrowser.open("https://www.youtube.com/@Slotshz"))
        
        # Close button
        close_btn = tk.Button(main_frame, text="Close",
                             command=self.window.destroy,
                             bg="#0078d4", fg="white",
                             font=("Segoe UI", 9),
                             relief=tk.FLAT,
                             padx=20, pady=5)
        close_btn.pack(pady=(15, 0))

class AdvancedUnlocker:
    def __init__(self, root):
        self.root = root
        self.root.title("⚡ Arasswys Unlocker")
        self.root.geometry("550x500")
        self.root.minsize(500, 450)
        self.root.resizable(False, False)
        
        # Variables
        self.target_path = tk.StringVar()
        self.is_processing = False
        self.handle_exe_path = None
        
        # Colors
        self.bg_color = "#0c0c0c"
        self.fg_color = "#f0f0f0"
        self.accent_color = "#0078d4"
        self.delete_color = "#d13438"
        self.warning_color = "#ffb900"
        self.success_color = "#16c60c"
        self.panel_bg = "#1f1f1f"
        self.entry_bg = "#2d2d2d"
        
        self.root.configure(bg=self.bg_color)
        
        # Build UI
        self.build_ui()
        
    def build_ui(self):
        # Main container
        main_frame = tk.Frame(self.root, bg=self.bg_color)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # Header
        header_frame = tk.Frame(main_frame, bg=self.bg_color)
        header_frame.pack(fill=tk.X, pady=(0, 15))
        
        # Logo and title
        tk.Label(header_frame, text="⚡", 
                font=("Segoe UI", 28), 
                bg=self.bg_color, fg=self.accent_color).pack()
        
        tk.Label(header_frame, text="ARASSWYS UNLOCKER", 
                font=("Segoe UI", 14, "bold"), 
                bg=self.bg_color, fg=self.fg_color).pack()
        
        tk.Label(header_frame, text="Force unlock & delete locked files", 
                font=("Segoe UI", 9), 
                bg=self.bg_color, fg="#8a8a8a").pack()
        
        # Input area
        input_frame = tk.Frame(main_frame, bg=self.panel_bg, relief=tk.FLAT)
        input_frame.pack(fill=tk.X, pady=(0, 15))
        
        # Path input
        tk.Label(input_frame, text="Target:", 
                bg=self.panel_bg, fg=self.fg_color,
                font=("Segoe UI", 10)).pack(anchor=tk.W, padx=12, pady=(10, 5))
        
        entry_frame = tk.Frame(input_frame, bg=self.panel_bg)
        entry_frame.pack(fill=tk.X, padx=12, pady=(0, 8))
        
        self.path_entry = tk.Entry(entry_frame, textvariable=self.target_path,
                                  font=("Segoe UI", 10), bg=self.entry_bg, fg=self.fg_color,
                                  insertbackground=self.fg_color,
                                  relief=tk.FLAT)
        self.path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        
        browse_btn = tk.Button(entry_frame, text="📁 Browse", 
                              command=self.browse_item,
                              bg=self.accent_color, fg="white",
                              font=("Segoe UI", 9), relief=tk.FLAT,
                              padx=12)
        browse_btn.pack(side=tk.RIGHT)
        
        # File info
        self.info_label = tk.Label(input_frame, text="No file selected", 
                                  bg=self.panel_bg, fg="#8a8a8a",
                                  font=("Segoe UI", 9))
        self.info_label.pack(pady=(0, 10))
        
        # Action buttons
        action_frame = tk.Frame(main_frame, bg=self.bg_color)
        action_frame.pack(fill=tk.X, pady=(0, 15))
        
        # UNLOCK button
        self.unlock_btn = tk.Button(action_frame, 
                                   text="🔓 UNLOCK",
                                   command=self.unlock_file,
                                   bg=self.accent_color, fg="white",
                                   font=("Segoe UI", 11, "bold"),
                                   relief=tk.FLAT,
                                   padx=25, pady=10,
                                   cursor="hand2",
                                   state=tk.DISABLED)
        self.unlock_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        # UNLOCK & DELETE button
        self.delete_btn = tk.Button(action_frame, 
                                   text="🗑️ FORCE DELETE",
                                   command=self.force_delete,
                                   bg=self.delete_color, fg="white",
                                   font=("Segoe UI", 11, "bold"),
                                   relief=tk.FLAT,
                                   padx=25, pady=10,
                                   cursor="hand2",
                                   state=tk.DISABLED)
        self.delete_btn.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(5, 0))
        
        # Progress bar
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        
        # Status log
        log_frame = tk.LabelFrame(main_frame, text=" Operation Log ",
                                 font=("Segoe UI", 9),
                                 bg=self.panel_bg, fg="#8a8a8a",
                                 relief=tk.FLAT)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        self.log_text = tk.Text(log_frame, 
                               bg="#0a0a0a", fg=self.success_color,
                               font=("Consolas", 8),
                               height=8,
                               relief=tk.FLAT, borderwidth=0)
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Footer with Credits button
        footer_frame = tk.Frame(main_frame, bg=self.bg_color)
        footer_frame.pack(fill=tk.X, pady=(5, 0))
        
        # Credits button (aligned to right)
        credits_btn = tk.Button(footer_frame, text="Credits",
                               command=self.show_credits,
                               bg="#303030", fg="#8a8a8a",
                               font=("Segoe UI", 8),
                               relief=tk.FLAT,
                               padx=10, pady=2)
        credits_btn.pack(side=tk.RIGHT)
        
        # Bind path changes
        self.target_path.trace('w', self.on_path_changed)
        
    def show_credits(self):
        """Show credits window"""
        CreditsWindow(self.root)
        
    def browse_item(self):
        """Browse for file or folder"""
        try:
            path = filedialog.askopenfilename(title="Select file to unlock")
            if not path:
                path = filedialog.askdirectory(title="Select folder to unlock")
            
            if path:
                self.target_path.set(path)
        except Exception as e:
            self.log_message(f"❌ Browse error: {str(e)}")
            
    def on_path_changed(self, *args):
        """Update UI when path changes"""
        try:
            path = self.target_path.get().strip()
            
            if not path:
                self.info_label.config(text="No file selected", fg="#8a8a8a")
                self.unlock_btn.config(state=tk.DISABLED)
                self.delete_btn.config(state=tk.DISABLED)
                return
                
            if os.path.exists(path):
                basename = os.path.basename(path)
                if os.path.isdir(path):
                    info_text = f"📁 {basename}"
                else:
                    size = os.path.getsize(path)
                    info_text = f"📄 {basename} ({self.format_size(size)})"
                
                self.info_label.config(text=info_text, fg=self.success_color)
                self.unlock_btn.config(state=tk.NORMAL)
                self.delete_btn.config(state=tk.NORMAL)
            else:
                self.info_label.config(text="✗ Path does not exist", fg=self.delete_color)
                self.unlock_btn.config(state=tk.DISABLED)
                self.delete_btn.config(state=tk.DISABLED)
        except Exception as e:
            self.log_message(f"❌ Path update error: {str(e)}")
            
    def format_size(self, size):
        """Format file size"""
        try:
            for unit in ['B', 'KB', 'MB', 'GB']:
                if size < 1024.0:
                    return f"{size:.1f} {unit}"
                size /= 1024.0
            return f"{size:.1f} TB"
        except:
            return "Unknown size"
        
    def log_message(self, message):
        """Add message to log"""
        try:
            timestamp = datetime.now().strftime("%H:%M:%S")
            log_line = f"[{timestamp}] {message}\n"
            
            self.log_text.insert(tk.END, log_line)
            self.log_text.see(tk.END)
            self.root.update_idletasks()
        except:
            pass
        
    def start_processing(self, text="Processing..."):
        """Start processing animation"""
        try:
            self.is_processing = True
            self.unlock_btn.config(state=tk.DISABLED, text=text)
            self.delete_btn.config(state=tk.DISABLED)
            self.progress.pack(fill=tk.X, pady=5)
            self.progress.start()
        except Exception as e:
            self.log_message(f"❌ UI update error: {str(e)}")
        
    def stop_processing(self):
        """Stop processing animation"""
        try:
            self.is_processing = False
            self.unlock_btn.config(state=tk.NORMAL, text="🔓 UNLOCK")
            self.delete_btn.config(state=tk.NORMAL)
            self.progress.stop()
            self.progress.pack_forget()
        except:
            pass
        
    def unlock_file(self):
        """Unlock file/folder"""
        try:
            path = self.target_path.get().strip()
            
            if not self.validate_path(path):
                return
                
            self.start_processing("UNLOCKING...")
            self.log_text.delete(1.0, tk.END)
            self.log_message("=== Starting Unlock Operation ===")
            
            thread = threading.Thread(target=self.perform_unlock_operation, args=(path, False))
            thread.daemon = True
            thread.start()
        except Exception as e:
            self.log_message(f"❌ Unlock error: {str(e)}")
            self.stop_processing()
        
    def force_delete(self):
        """Force unlock and delete"""
        try:
            path = self.target_path.get().strip()
            
            if not self.validate_path(path):
                return
                
            confirm = messagebox.askyesno(
                "⚠️ CONFIRM FORCE DELETE",
                f"WARNING: This will FORCE DELETE the file/folder!\n\n"
                f"Target: {os.path.basename(path)}\n\n"
                f"• Will terminate ALL locking processes\n"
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
            
            thread = threading.Thread(target=self.perform_unlock_operation, args=(path, True))
            thread.daemon = True
            thread.start()
        except Exception as e:
            self.log_message(f"❌ Force delete error: {str(e)}")
            self.stop_processing()
        
    def validate_path(self, path):
        """Validate the target path"""
        try:
            if not path:
                messagebox.showwarning("Warning", "Please select a file or folder!")
                return False
                
            if not os.path.exists(path):
                messagebox.showerror("Error", "The specified path does not exist!")
                return False
                
            return True
        except Exception as e:
            self.log_message(f"❌ Validation error: {str(e)}")
            return False
        
    def run_command_safe(self, cmd, timeout=10):
        """Run command safely with proper encoding handling"""
        try:
            # Create startup info to hide console window
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = subprocess.SW_HIDE
            
            # Run command with proper encoding handling
            result = subprocess.run(
                cmd,
                shell=True,
                capture_output=True,
                timeout=timeout,
                startupinfo=startupinfo,
                encoding='utf-8',
                errors='ignore'  # Ignore encoding errors
            )
            
            return result
        except subprocess.TimeoutExpired:
            self.log_message(f"⚠️ Command timeout: {cmd[:50]}...")
            return None
        except Exception as e:
            self.log_message(f"⚠️ Command error: {str(e)}")
            return None
    
    def get_last_error_message(self):
        """Get last Windows error message"""
        error_code = kernel32.GetLastError()
        if error_code:
            kernel32.FormatMessageW.restype = ctypes.c_wchar_p
            kernel32.FormatMessageW.argtypes = [
                ctypes.c_ulong,
                ctypes.c_void_p,
                ctypes.c_ulong,
                ctypes.c_ulong,
                ctypes.c_wchar_p,
                ctypes.c_ulong,
                ctypes.c_void_p
            ]
            buf = ctypes.create_unicode_buffer(1024)
            kernel32.FormatMessageW(
                0x1000,  # FORMAT_MESSAGE_FROM_SYSTEM
                None,
                error_code,
                0,
                buf,
                1024,
                None
            )
            return f"Error {error_code}: {buf.value.strip()}"
        return "No error"
    
    def enable_privilege(self, privilege_name):
        """Windows privilege'ını etkinleştir - DÜZELTİLMİŞ VERSİYON"""
        try:
            self.log_message(f"Enabling {privilege_name}...")
            
            # DÜZELTME: Doğru process handle al
            # kernel32.GetCurrentProcess() sadece pseudo handle döner
            # Gerçek bir handle almak için OpenProcess kullan
            process_id = kernel32.GetCurrentProcessId()
            
            # Gerçek process handle al
            process_handle = kernel32.OpenProcess(
                PROCESS_QUERY_INFORMATION,
                False,
                process_id
            )
            
            if not process_handle:
                error_msg = self.get_last_error_message()
                self.log_message(f"❌ OpenProcess failed: {error_msg}")
                return False
            
            # Token handle
            token = ctypes.c_void_p()
            
            # DÜZELTME: Doğru access rights
            TOKEN_RIGHTS = TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY
            if not advapi32.OpenProcessToken(
                process_handle,
                TOKEN_RIGHTS,
                ctypes.byref(token)
            ):
                error_msg = self.get_last_error_message()
                kernel32.CloseHandle(process_handle)
                self.log_message(f"❌ OpenProcessToken failed: {error_msg}")
                return False
            
            # Lookup privilege value
            luid = LUID()
            if not advapi32.LookupPrivilegeValueW(
                None,
                ctypes.c_wchar_p(privilege_name),
                ctypes.byref(luid)
            ):
                error_msg = self.get_last_error_message()
                kernel32.CloseHandle(process_handle)
                kernel32.CloseHandle(token)
                self.log_message(f"❌ LookupPrivilegeValue failed: {error_msg}")
                return False
            
            # Prepare token privileges
            tp = TOKEN_PRIVILEGES()
            tp.PrivilegeCount = 1
            tp.Privileges[0].Luid = luid
            tp.Privileges[0].Attributes = SE_PRIVILEGE_ENABLED
            
            # Adjust token privileges
            previous_state = TOKEN_PRIVILEGES()
            return_length = ctypes.c_ulong()
            
            if not advapi32.AdjustTokenPrivileges(
                token,
                False,
                ctypes.byref(tp),
                ctypes.sizeof(tp),
                ctypes.byref(previous_state),
                ctypes.byref(return_length)
            ):
                error_msg = self.get_last_error_message()
                kernel32.CloseHandle(process_handle)
                kernel32.CloseHandle(token)
                self.log_message(f"❌ AdjustTokenPrivileges failed: {error_msg}")
                return False
            
            # Check last error
            error_code = kernel32.GetLastError()
            
            # Handle'ları kapat
            kernel32.CloseHandle(process_handle)
            kernel32.CloseHandle(token)
            
            if error_code != 0:
                self.log_message(f"❌ Failed to enable {privilege_name}: Error {error_code}")
                return False
            
            self.log_message(f"✅ {privilege_name} enabled successfully")
            return True
            
        except Exception as e:
            self.log_message(f"❌ Error enabling {privilege_name}: {str(e)}")
            return False
    
    def enable_privileges_with_powershell(self):
        """PowerShell ile privilege etkinleştir - ALTERNATİF YÖNTEM"""
        try:
            self.log_message("Attempting to enable privileges via PowerShell...")
            
            # PowerShell script'i
            ps_script = """
            $privileges = @("SeDebugPrivilege", "SeTakeOwnershipPrivilege", "SeBackupPrivilege", "SeRestorePrivilege")
            
            foreach ($priv in $privileges) {
                try {
                    $definition = @"
                    using System;
                    using System.Runtime.InteropServices;
                    
                    public class AdjPriv {
                        [DllImport("advapi32.dll", ExactSpelling = true, SetLastError = true)]
                        internal static extern bool AdjustTokenPrivileges(IntPtr htok, bool disall, ref TokPriv1Luid newst, int len, IntPtr prev, IntPtr relen);
                        
                        [DllImport("advapi32.dll", ExactSpelling = true, SetLastError = true)]
                        internal static extern bool OpenProcessToken(IntPtr h, int acc, ref IntPtr phtok);
                        
                        [DllImport("advapi32.dll", SetLastError = true)]
                        internal static extern bool LookupPrivilegeValue(string host, string name, ref long pluid);
                        
                        [StructLayout(LayoutKind.Sequential, Pack = 1)]
                        internal struct TokPriv1Luid {
                            public int Count;
                            public long Luid;
                            public int Attr;
                        }
                        
                        internal const int SE_PRIVILEGE_ENABLED = 0x00000002;
                        internal const int TOKEN_QUERY = 0x00000008;
                        internal const int TOKEN_ADJUST_PRIVILEGES = 0x00000020;
                        
                        public static bool EnablePrivilege(string privilege) {
                            bool retVal;
                            TokPriv1Luid tp;
                            IntPtr hproc = System.Diagnostics.Process.GetCurrentProcess().Handle;
                            IntPtr htok = IntPtr.Zero;
                            
                            retVal = OpenProcessToken(hproc, TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY, ref htok);
                            if (!retVal) return false;
                            
                            tp.Count = 1;
                            tp.Luid = 0;
                            tp.Attr = SE_PRIVILEGE_ENABLED;
                            
                            retVal = LookupPrivilegeValue(null, privilege, ref tp.Luid);
                            if (!retVal) return false;
                            
                            retVal = AdjustTokenPrivileges(htok, false, ref tp, 0, IntPtr.Zero, IntPtr.Zero);
                            return retVal;
                        }
                    }
"@
                    
                    Add-Type -TypeDefinition $definition -Language CSharp
                    $result = [AdjPriv]::EnablePrivilege($priv)
                    if ($result) {
                        Write-Host "Enabled $priv"
                    } else {
                        Write-Host "Failed to enable $priv"
                    }
                } catch {
                    Write-Host "Error with $priv : $_"
                }
            }
            """
            
            # PowerShell'i çalıştır
            cmd = f'powershell -Command "{ps_script}"'
            result = self.run_command_safe(cmd, timeout=10)
            
            if result:
                output = result.stdout
                if "Enabled" in output:
                    self.log_message("✅ Privileges enabled via PowerShell")
                    return True
                else:
                    self.log_message(f"⚠️ PowerShell privilege enablement: {output[:200]}")
                    return False
            return False
            
        except Exception as e:
            self.log_message(f"⚠️ PowerShell privilege error: {str(e)}")
            return False
    
    def enable_all_privileges(self):
        """Tüm gerekli privilege'ları etkinleştir"""
        self.log_message("Enabling privileges with multiple methods...")
        
        privileges = [
            "SeDebugPrivilege",
            "SeTakeOwnershipPrivilege",
            "SeBackupPrivilege",
            "SeRestorePrivilege"
        ]
        
        # Yöntem 1: Windows API (düzeltilmiş)
        enabled_api = 0
        for privilege in privileges:
            if self.enable_privilege(privilege):
                enabled_api += 1
        
        # Yöntem 2: PowerShell (alternatif)
        if enabled_api < len(privileges):
            self.log_message("Trying PowerShell method...")
            if self.enable_privileges_with_powershell():
                enabled_api = len(privileges)
        
        # Yöntem 3: CMD ile (basit yöntem)
        if enabled_api < len(privileges):
            self.log_message("Trying CMD method...")
            for privilege in privileges:
                try:
                    # Bazı privilege'lar için basit CMD komutları
                    if privilege == "SeTakeOwnershipPrivilege":
                        # Test için basit bir takeown komutu
                        test_file = tempfile.NamedTemporaryFile(delete=False, suffix='.test')
                        test_path = test_file.name
                        test_file.close()
                        
                        cmd = f'takeown /f "{test_path}"'
                        result = self.run_command_safe(cmd, timeout=5)
                        
                        if result and (result.returncode == 0 or "success" in (result.stdout + result.stderr).lower()):
                            enabled_api += 1
                            self.log_message(f"✅ {privilege} is functional via CMD")
                        
                        # Temizle
                        try:
                            os.unlink(test_path)
                        except:
                            pass
                except:
                    pass
        
        self.log_message(f"Enabled {enabled_api}/{len(privileges)} privileges")
        return enabled_api > 0
    
    def check_current_privileges(self):
        """Mevcut privilege durumunu kontrol et"""
        try:
            cmd = 'whoami /priv'
            result = self.run_command_safe(cmd, timeout=5)
            
            if result and result.returncode == 0:
                lines = result.stdout.split('\n')
                self.log_message("Current privileges:")
                for line in lines:
                    line_lower = line.lower()
                    if any(priv in line_lower for priv in ['sedebugprivilege', 'setakeownershipprivilege', 'sebackupprivilege', 'serestoreprivilege']):
                        status = "Enabled" if "enabled" in line_lower else "Disabled"
                        self.log_message(f"  {line.strip()} [{status}]")
        except Exception as e:
            self.log_message(f"⚠️ Privilege check error: {str(e)}")
    
    def verify_admin_status(self):
        """Admin olup olmadığını kontrol et"""
        try:
            is_admin = ctypes.windll.shell32.IsUserAnAdmin() != 0
            
            if is_admin:
                self.log_message("✅ Running as Administrator")
                return True
            else:
                self.log_message("❌ NOT running as Administrator")
                return False
        except Exception as e:
            self.log_message(f"⚠️ Admin check warning: {str(e)}")
            return False
            
    def find_locking_processes(self, path):
        """Find processes locking the file/folder"""
        processes = []
        
        try:
            # Use psutil
            path_lower = os.path.abspath(path).lower()
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    # Check open files
                    open_files = proc.open_files()
                    for of in open_files:
                        if path_lower in of.path.lower():
                            if proc.info['pid'] not in processes:
                                processes.append(proc.info['pid'])
                                self.log_message(f"    Found: PID {proc.info['pid']} ({proc.info['name']})")
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    continue
        except Exception as e:
            self.log_message(f"⚠️ Process scan failed: {str(e)}")
            
        return processes
        
    def kill_processes(self, pids):
        """Kill processes by PID"""
        killed = 0
        
        for pid in pids:
            try:
                cmd = f'taskkill /F /PID {pid} /T'
                result = self.run_command_safe(cmd, timeout=5)
                
                if result and result.returncode == 0:
                    self.log_message(f"    Killed PID {pid}")
                    killed += 1
            except Exception as e:
                self.log_message(f"    Failed to kill PID {pid}: {str(e)}")
                
        return killed
        
    def take_ownership(self, path):
        """Take ownership of file/folder"""
        try:
            if os.path.isdir(path):
                cmd = f'takeown /f "{path}" /r /d y'
            else:
                cmd = f'takeown /f "{path}"'
            
            result = self.run_command_safe(cmd, timeout=10)
            
            if result:
                output = (result.stdout + result.stderr).lower()
                if result.returncode == 0 or "success" in output:
                    self.log_message("✅ Ownership taken successfully")
                    return True
                else:
                    self.log_message(f"    Takeown failed: {output[:200]}")
                    
                    # Alternatif yöntem
                    cmd2 = f'takeown /f "{path}"'
                    result2 = self.run_command_safe(cmd2, timeout=10)
                    if result2 and (result2.returncode == 0 or "success" in (result2.stdout + result2.stderr).lower()):
                        self.log_message("✅ Ownership taken with alternative method")
                        return True
                    
                    return False
            else:
                self.log_message("    Takeown command failed to execute")
                return False
        except Exception as e:
            self.log_message(f"⚠️ Take ownership failed: {str(e)}")
            return False
            
    def set_permissions(self, path):
        """Set full permissions"""
        try:
            # Grant Administrators and SYSTEM full control
            if os.path.isdir(path):
                cmds = [
                    f'icacls "{path}" /grant *S-1-5-32-544:F /t /c /q',
                    f'icacls "{path}" /grant *S-1-5-18:F /t /c /q',
                    f'icacls "{path}" /grant *S-1-1-0:F /t /c /q',  # Everyone
                ]
            else:
                cmds = [
                    f'icacls "{path}" /grant *S-1-5-32-544:F /c /q',
                    f'icacls "{path}" /grant *S-1-5-18:F /c /q',
                    f'icacls "{path}" /grant *S-1-1-0:F /c /q',  # Everyone
                ]
            
            success = True
            for cmd in cmds:
                result = self.run_command_safe(cmd, timeout=10)
                
                if result:
                    output = (result.stdout + result.stderr).lower()
                    if result.returncode == 0 or "success" in output:
                        self.log_message(f"✅ Permissions set: {cmd.split()[2]}")
                    else:
                        self.log_message(f"⚠️ Permission set failed: {cmd.split()[2]}")
                        success = False
                else:
                    success = False
            
            return success
        except Exception as e:
            self.log_message(f"⚠️ Set permissions failed: {str(e)}")
            return False
            
    def test_access(self, path):
        """Test if we can access the file"""
        try:
            if os.path.isfile(path):
                # Try to open file
                with open(path, 'rb') as f:
                    f.read(1)
                return True
            else:
                # For directory, try to list contents
                os.listdir(path)
                return True
        except Exception as e:
            self.log_message(f"⚠️ Access test failed: {str(e)}")
            return False
            
    def delete_file(self, path):
        """Delete file/folder"""
        try:
            if os.path.isfile(path):
                os.remove(path)
            else:
                shutil.rmtree(path, ignore_errors=True)
            
            time.sleep(0.5)
            return not os.path.exists(path)
        except Exception as e:
            self.log_message(f"⚠️ Delete failed: {str(e)}")
            return False
            
    def delete_with_cmd(self, path):
        """Delete using command prompt"""
        try:
            if os.path.isfile(path):
                cmd = f'del /f /q "{path}"'
            else:
                cmd = f'rd /s /q "{path}"'
            
            result = self.run_command_safe(cmd, timeout=10)
            
            time.sleep(0.5)
            return not os.path.exists(path)
        except Exception as e:
            self.log_message(f"⚠️ CMD delete failed: {str(e)}")
            return False
            
    def delete_with_powershell(self, path):
        """Delete using PowerShell"""
        try:
            if os.path.isfile(path):
                cmd = f'powershell "Remove-Item -Path \'{path}\' -Force -ErrorAction SilentlyContinue"'
            else:
                cmd = f'powershell "Remove-Item -Path \'{path}\' -Recurse -Force -ErrorAction SilentlyContinue"'
            
            result = self.run_command_safe(cmd, timeout=10)
            
            time.sleep(0.5)
            return not os.path.exists(path)
        except Exception as e:
            self.log_message(f"⚠️ PowerShell delete failed: {str(e)}")
            return False
        
    def schedule_delete_on_reboot(self, path):
        """It's been deleted, but I'm not sure, check folder⚠"""
        try:
            MOVEFILE_DELAY_UNTIL_REBOOT = 0x4
            if kernel32.MoveFileExW(path, None, MOVEFILE_DELAY_UNTIL_REBOOT):
                return True
            return False
        except Exception as e:
            self.log_message(f"⚠️ Schedule delete failed: {str(e)}")
            return False
    
    def show_admin_error(self):
        """Admin hatası mesajı"""
        messagebox.showerror(
            "Administrator Required",
            "This program MUST run with Administrator privileges!\n\n"
            "Please:\n"
            "1. Close the program\n"
            "2. Right-click on the executable\n"
            "3. Select 'Run as administrator'\n\n"
            "Without admin rights, file unlock/delete will not work properly."
        )
            
    def show_success_unlock(self, path):
        """Show success message for unlock"""
        messagebox.showinfo(
            "Success",
            f"✅ Successfully unlocked:\n\n{os.path.basename(path)}"
        )
        
    def show_success_delete(self, path):
        """Show success message for delete"""
        messagebox.showinfo(
            "Success",
            f"✅ Successfully deleted:\n\n{os.path.basename(path)}"
        )
        # Clear the path field
        self.root.after(0, lambda: self.target_path.set(""))
        
    def show_scheduled_message(self, path):
        """Show scheduled delete message"""
        messagebox.showwarning(
            "Scheduled",
            f"⚠️It's been deleted, but I'm not sure, check folder:\n\n"
            f"{os.path.basename(path)}\n\n"
            f"Restart your computer to complete deletion."
        )
        self.root.after(0, lambda: self.target_path.set(""))
        
    def show_partial_success(self, path):
        """Show partial success message"""
        messagebox.showwarning(
            "Partial Success",
            f"⚠️ Partially unlocked:\n\n"
            f"{os.path.basename(path)}\n\n"
            f"Some permissions were changed but file may still be in use."
        )
        
    def perform_unlock_operation(self, target_path, delete_after=False):
        """Main unlock logic - GELİŞTİRİLMİŞ"""
        original_path = target_path
        
        try:
            # ÖNCE Admin kontrolü
            self.log_message("=== Checking Administrator Status ===")
            is_admin = self.verify_admin_status()
            
            if not is_admin:
                self.log_message("❌ CRITICAL: Program must run as Administrator!")
                self.root.after(0, self.show_admin_error)
                return
            
            # Mevcut privilege durumunu göster
            self.log_message("=== Current Privilege Status ===")
            self.check_current_privileges()
            
            # Privilege'ları etkinleştir (çoklu yöntem)
            self.log_message("=== Enabling Required Privileges ===")
            if not self.enable_all_privileges():
                self.log_message("⚠️ Some privileges could not be enabled, continuing with available ones...")
            
            # Etkinleştirilmiş privilege durumunu göster
            self.log_message("=== Final Privilege Status ===")
            self.check_current_privileges()
            
            # Step 1: Find and kill processes
            self.log_message("Finding locking processes...")
            processes = self.find_locking_processes(target_path)
            
            if processes:
                self.log_message(f"Found {len(processes)} locking process(es)")
                killed = self.kill_processes(processes)
                self.log_message(f"Killed {killed} process(es)")
                time.sleep(1)
            else:
                self.log_message("No locking processes found")
            
            # Step 2: Take ownership
            self.log_message("Taking ownership...")
            success1 = self.take_ownership(target_path)
            
            # Step 3: Set permissions
            self.log_message("Setting permissions...")
            success2 = self.set_permissions(target_path)
            
            # Step 4: Try to access the file
            self.log_message("Testing access...")
            unlocked = self.test_access(target_path)
            
            # Step 5: Delete if requested
            if delete_after:
                if unlocked or success1 or success2:
                    # First try normal delete
                    deleted = self.delete_file(target_path)
                    
                    if not deleted:
                        # Try CMD delete
                        deleted = self.delete_with_cmd(target_path)
                    
                    if not deleted:
                        # Try PowerShell delete
                        deleted = self.delete_with_powershell(target_path)
                    
                    if deleted:
                        self.log_message("✅ Successfully deleted!")
                        self.root.after(0, self.show_success_delete, original_path)
                    else:
                        # Schedule for reboot
                        scheduled = self.schedule_delete_on_reboot(target_path)
                        if scheduled:
                            self.log_message("⚠️ Scheduled for delete on reboot")
                            self.root.after(0, self.show_scheduled_message, original_path)
                        else:
                            self.log_message("❌ Failed to delete")
                            self.root.after(0, lambda: messagebox.showerror(
                                "Delete Failed", 
                                f"Could not delete {os.path.basename(original_path)}"
                            ))
                else:
                    self.log_message("❌ Could not access file")
                    self.root.after(0, lambda: messagebox.showerror(
                        "Delete Failed", 
                        f"Could not access {os.path.basename(original_path)}"
                    ))
            else:
                if unlocked:
                    self.log_message("✅ Successfully unlocked!")
                    self.root.after(0, self.show_success_unlock, original_path)
                else:
                    if success1 or success2:
                        self.log_message("⚠️ Partially unlocked")
                        self.root.after(0, self.show_partial_success, original_path)
                    else:
                        self.log_message("❌ Failed to unlock")
                        self.root.after(0, lambda: messagebox.showerror(
                            "Unlock Failed", 
                            f"Could not unlock {os.path.basename(original_path)}"
                        ))
                        
        except Exception as e:
            error_msg = str(e)
            self.log_message(f"❌ CRITICAL ERROR: {error_msg}")
            self.log_message(f"Traceback: {traceback.format_exc()}")
            self.root.after(0, lambda: messagebox.showerror(
                "Operation Failed", 
                f"An error occurred: {error_msg}"
            ))
        finally:
            self.root.after(0, self.stop_processing)

def main():
    # Check if running as administrator
    try:
        is_admin = ctypes.windll.shell32.IsUserAnAdmin()
    except:
        is_admin = False
    
    if not is_admin:
        try:
            # Try to restart as admin
            ctypes.windll.shell32.ShellExecuteW(
                None, "runas", sys.executable, " ".join(sys.argv), None, 1
            )
        except:
            messagebox.showerror("Error", 
                "This program requires Administrator privileges!\n\n"
                "Please right-click and select 'Run as administrator'")
        sys.exit(0)
    
    # Create window
    root = tk.Tk()
    
    # Set window icon if available
    try:
        if hasattr(sys, '_MEIPASS'):
            icon_path = os.path.join(sys._MEIPASS, 'icon.ico')
        else:
            icon_path = 'icon.ico'
        root.iconbitmap(default=icon_path)
    except:
        pass
    
    app = AdvancedUnlocker(root)
    
    # Center window
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')
    
    root.mainloop()

if __name__ == "__main__":
    # Install psutil if missing
    try:
        import psutil
    except ImportError:
        print("Installing psutil...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "psutil"])
        import psutil
    
    main()