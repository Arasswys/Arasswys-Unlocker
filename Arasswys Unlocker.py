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

# Windows API
kernel32 = ctypes.windll.kernel32
advapi32 = ctypes.windll.advapi32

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
        tk.Label(main_frame, text="⚡ Advanced Unlocker", 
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
        self.root.title("⚡ Advanced Unlocker")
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
        
        tk.Label(header_frame, text="ADVANCED UNLOCKER", 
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
        path = filedialog.askopenfilename(title="Select file to unlock")
        if not path:
            path = filedialog.askdirectory(title="Select folder to unlock")
        
        if path:
            self.target_path.set(path)
            
    def on_path_changed(self, *args):
        """Update UI when path changes"""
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
            
    def format_size(self, size):
        """Format file size"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"
        
    def log_message(self, message):
        """Add message to log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_line = f"[{timestamp}] {message}\n"
        
        self.log_text.insert(tk.END, log_line)
        self.log_text.see(tk.END)
        self.root.update_idletasks()
        
    def start_processing(self, text="Processing..."):
        """Start processing animation"""
        self.is_processing = True
        self.unlock_btn.config(state=tk.DISABLED, text=text)
        self.delete_btn.config(state=tk.DISABLED)
        self.progress.pack(fill=tk.X, pady=5)
        self.progress.start()
        
    def stop_processing(self):
        """Stop processing animation"""
        self.is_processing = False
        self.unlock_btn.config(state=tk.NORMAL, text="🔓 UNLOCK")
        self.delete_btn.config(state=tk.NORMAL)
        self.progress.stop()
        self.progress.pack_forget()
        
    def unlock_file(self):
        """Unlock file/folder"""
        path = self.target_path.get().strip()
        
        if not self.validate_path(path):
            return
            
        self.start_processing("UNLOCKING...")
        self.log_text.delete(1.0, tk.END)
        self.log_message("=== Starting Unlock Operation ===")
        
        thread = threading.Thread(target=self.perform_unlock_operation, args=(path, False))
        thread.daemon = True
        thread.start()
        
    def force_delete(self):
        """Force unlock and delete"""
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
        
    def validate_path(self, path):
        """Validate the target path"""
        if not path:
            messagebox.showwarning("Warning", "Please select a file or folder!")
            return False
            
        if not os.path.exists(path):
            messagebox.showerror("Error", "The specified path does not exist!")
            return False
            
        return True
        
    def perform_unlock_operation(self, target_path, delete_after=False):
        """Main unlock logic"""
        original_path = target_path  # Store original path
        
        try:
            # Step 1: Enable privileges
            self.log_message("Enabling system privileges...")
            self.enable_all_privileges()
            
            # Step 2: Find and kill processes
            self.log_message("Finding locking processes...")
            processes = self.find_locking_processes(target_path)
            
            if processes:
                self.log_message(f"Found {len(processes)} locking process(es)")
                killed = self.kill_processes(processes)
                self.log_message(f"Killed {killed} process(es)")
                time.sleep(1)  # Wait for handles to release
            
            # Step 3: Take ownership
            self.log_message("Taking ownership...")
            success1 = self.take_ownership(target_path)
            
            # Step 4: Set permissions
            self.log_message("Setting permissions...")
            success2 = self.set_permissions(target_path)
            
            # Step 5: Try to access the file
            self.log_message("Testing access...")
            unlocked = self.test_access(target_path)
            
            # Step 6: Delete if requested
            if delete_after:
                if unlocked:
                    deleted = self.delete_with_backup(target_path)
                    if deleted:
                        self.log_message("✅ Successfully deleted!")
                        self.root.after(0, self.show_success_delete, original_path)
                    else:
                        # Try alternative delete methods
                        deleted_alt = self.alternative_delete_methods(target_path)
                        if deleted_alt:
                            self.log_message("✅ Deleted with alternative method!")
                            self.root.after(0, self.show_success_delete, original_path)
                        else:
                            # Schedule for reboot
                            self.schedule_delete_on_reboot(target_path)
                            self.log_message("⚠️ Scheduled for delete on reboot")
                            self.root.after(0, self.show_scheduled_message, original_path)
                else:
                    # Still try to delete even if not fully unlocked
                    self.log_message("Attempting forced delete...")
                    deleted = self.force_delete_direct(target_path)
                    if deleted:
                        self.log_message("✅ Forced delete successful!")
                        self.root.after(0, self.show_success_delete, original_path)
                    else:
                        self.log_message("❌ Failed to delete")
                        self.root.after(0, self.show_error, "Failed to delete file")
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
                        self.root.after(0, self.show_error, "Failed to unlock file")
                        
        except Exception as e:
            self.log_message(f"❌ Error: {str(e)}")
            self.root.after(0, self.show_error, str(e))
        finally:
            self.root.after(0, self.stop_processing)
            
    def enable_all_privileges(self):
        """Enable all necessary privileges"""
        privileges = [
            ("SeDebugPrivilege", "Debug programs"),
            ("SeTakeOwnershipPrivilege", "Take ownership"),
            ("SeBackupPrivilege", "Backup privilege"),
            ("SeRestorePrivilege", "Restore privilege"),
            ("SeSecurityPrivilege", "Security privilege"),
        ]
        
        for priv_name, priv_desc in privileges:
            if self.enable_privilege(priv_name):
                self.log_message(f"  ✓ {priv_desc}")
            else:
                self.log_message(f"  ⚠️ {priv_desc}")
                
    def enable_privilege(self, privilege_name):
        """Enable a specific Windows privilege"""
        try:
            TOKEN_ADJUST_PRIVILEGES = 0x0020
            TOKEN_QUERY = 0x0008
            SE_PRIVILEGE_ENABLED = 0x00000002
            
            token = ctypes.wintypes.HANDLE()
            if not advapi32.OpenProcessToken(
                kernel32.GetCurrentProcess(), 
                TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY, 
                ctypes.byref(token)
            ):
                return False
                
            luid = ctypes.wintypes.LUID()
            if not advapi32.LookupPrivilegeValueW(None, privilege_name, ctypes.byref(luid)):
                kernel32.CloseHandle(token)
                return False
            
            class TOKEN_PRIVILEGES(ctypes.Structure):
                _fields_ = [
                    ("PrivilegeCount", ctypes.wintypes.DWORD),
                    ("Privileges", ctypes.wintypes.LUID_AND_ATTRIBUTES * 1)
                ]
            
            tp = TOKEN_PRIVILEGES()
            tp.PrivilegeCount = 1
            tp.Privileges[0].Luid = luid
            tp.Privileges[0].Attributes = SE_PRIVILEGE_ENABLED
            
            result = advapi32.AdjustTokenPrivileges(token, False, ctypes.byref(tp), 0, None, None)
            kernel32.CloseHandle(token)
            
            return result != 0
            
        except:
            return False
            
    def find_locking_processes(self, path):
        """Find processes locking the file/folder"""
        processes = []
        
        try:
            # Try using handle.exe if available
            handle_exe = self.find_handle_exe()
            if handle_exe:
                processes = self.find_with_handle(handle_exe, path)
            
            # Also use psutil as backup
            if not processes:
                processes = self.find_with_psutil(path)
                
        except Exception as e:
            self.log_message(f"  Scan error: {e}")
            
        return processes
        
    def find_handle_exe(self):
        """Find handle.exe in common locations"""
        common_paths = [
            r"C:\Sysinternals\handle64.exe",
            r"C:\Sysinternals\handle.exe",
            r"C:\Program Files\Sysinternals\handle64.exe",
            r"C:\Program Files\Sysinternals\handle.exe",
            r"handle64.exe",
            r"handle.exe",
        ]
        
        for path in common_paths:
            if os.path.exists(path):
                return path
        return None
        
    def find_with_handle(self, handle_exe, path):
        """Find processes using handle.exe"""
        processes = []
        
        try:
            cmd = f'"{handle_exe}" -accepteula -a "{path}"'
            result = subprocess.run(cmd, shell=True, capture_output=True, 
                                  text=True, timeout=10, encoding='utf-8', errors='ignore')
            
            if result.returncode == 0:
                lines = result.stdout.split('\n')
                for line in lines:
                    if 'pid:' in line.lower():
                        try:
                            parts = line.split()
                            for part in parts:
                                if 'pid:' in part.lower():
                                    pid = int(part.split(':')[1])
                                    if pid not in processes:
                                        processes.append(pid)
                                        # Get process name
                                        proc_name = parts[0] if parts else "Unknown"
                                        self.log_message(f"    Found: PID {pid} ({proc_name})")
                                    break
                        except:
                            continue
                            
        except Exception as e:
            self.log_message(f"  handle.exe error: {e}")
            
        return processes
        
    def find_with_psutil(self, path):
        """Find processes using psutil"""
        processes = []
        path_lower = os.path.abspath(path).lower()
        
        try:
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    # Check open files
                    open_files = proc.open_files()
                    for of in open_files:
                        if path_lower in of.path.lower():
                            if proc.info['pid'] not in processes:
                                processes.append(proc.info['pid'])
                                self.log_message(f"    Found: PID {proc.info['pid']} ({proc.info['name']})")
                            break
                except:
                    continue
                    
        except Exception as e:
            self.log_message(f"  psutil error: {e}")
            
        return processes
        
    def kill_processes(self, pids):
        """Kill processes by PID"""
        killed = 0
        
        for pid in pids:
            try:
                # Method 1: taskkill
                cmd = f'taskkill /F /PID {pid} /T'
                result = subprocess.run(cmd, shell=True, capture_output=True, timeout=5)
                
                if result.returncode == 0:
                    self.log_message(f"    Killed PID {pid}")
                    killed += 1
                    continue
                    
                # Method 2: Windows API
                PROCESS_TERMINATE = 0x0001
                handle = kernel32.OpenProcess(PROCESS_TERMINATE, False, pid)
                if handle:
                    kernel32.TerminateProcess(handle, 0)
                    kernel32.CloseHandle(handle)
                    self.log_message(f"    Killed PID {pid} (API)")
                    killed += 1
                    
            except Exception as e:
                self.log_message(f"    Failed to kill PID {pid}: {e}")
                
        return killed
        
    def take_ownership(self, path):
        """Take ownership of file/folder"""
        try:
            if os.path.isdir(path):
                cmd = f'takeown /f "{path}" /r /d y'
            else:
                cmd = f'takeown /f "{path}"'
            
            result = subprocess.run(cmd, shell=True, capture_output=True, timeout=10)
            return result.returncode == 0
        except:
            return False
            
    def set_permissions(self, path):
        """Set full permissions"""
        try:
            # Grant Administrators and SYSTEM full control
            if os.path.isdir(path):
                cmds = [
                    f'icacls "{path}" /grant *S-1-5-32-544:F /t /c /q',
                    f'icacls "{path}" /grant *S-1-5-18:F /t /c /q',
                ]
            else:
                cmds = [
                    f'icacls "{path}" /grant *S-1-5-32-544:F /c /q',
                    f'icacls "{path}" /grant *S-1-5-18:F /c /q',
                ]
            
            success = True
            for cmd in cmds:
                result = subprocess.run(cmd, shell=True, capture_output=True, timeout=10)
                if result.returncode != 0:
                    success = False
            
            return success
        except:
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
            self.log_message(f"  Access test failed: {e}")
            return False
            
    def delete_with_backup(self, path):
        """Delete using backup privilege"""
        try:
            # First try normal delete
            if os.path.isfile(path):
                os.remove(path)
            else:
                shutil.rmtree(path, ignore_errors=True)
            
            # Verify deletion
            time.sleep(0.5)
            return not os.path.exists(path)
        except:
            return False
            
    def alternative_delete_methods(self, path):
        """Try alternative delete methods"""
        methods = [
            self.delete_with_cmd,
            self.delete_with_powershell,
            self.delete_by_renaming,
        ]
        
        for method in methods:
            try:
                if method(path):
                    return True
            except:
                continue
                
        return False
        
    def delete_with_cmd(self, path):
        """Delete using command prompt"""
        try:
            if os.path.isfile(path):
                cmd = f'del /f /q "{path}"'
            else:
                cmd = f'rd /s /q "{path}"'
            
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10)
            time.sleep(0.5)
            return not os.path.exists(path)
        except:
            return False
            
    def delete_with_powershell(self, path):
        """Delete using PowerShell"""
        try:
            if os.path.isfile(path):
                cmd = f'powershell "Remove-Item -Path \'{path}\' -Force"'
            else:
                cmd = f'powershell "Remove-Item -Path \'{path}\' -Recurse -Force"'
            
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10)
            time.sleep(0.5)
            return not os.path.exists(path)
        except:
            return False
            
    def delete_by_renaming(self, path):
        """Delete by renaming first"""
        try:
            # Create a temporary name
            temp_dir = tempfile.gettempdir()
            temp_name = f"delete_{os.path.basename(path)}_{int(time.time())}"
            temp_path = os.path.join(temp_dir, temp_name)
            
            # Rename/move the file
            shutil.move(path, temp_path)
            
            # Now delete from temp location
            time.sleep(0.5)
            if os.path.exists(temp_path):
                if os.path.isfile(temp_path):
                    os.remove(temp_path)
                else:
                    shutil.rmtree(temp_path, ignore_errors=True)
            
            return True
        except Exception as e:
            self.log_message(f"  Rename delete failed: {e}")
            return False
            
    def force_delete_direct(self, path):
        """Force delete even if locked"""
        try:
            # Use backup semantics to open file
            FILE_FLAG_BACKUP_SEMANTICS = 0x02000000
            DELETE = 0x00010000
            FILE_SHARE_DELETE = 0x00000004
            FILE_SHARE_READ = 0x00000001
            FILE_SHARE_WRITE = 0x00000002
            OPEN_EXISTING = 3
            
            # Try to open with delete access
            handle = kernel32.CreateFileW(
                path,
                DELETE,
                FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                None,
                OPEN_EXISTING,
                FILE_FLAG_BACKUP_SEMANTICS,
                None
            )
            
            if handle != -1:
                # Mark file for deletion
                FILE_DISPOSITION_INFO = 1
                DeleteFile = 1
                
                class FILE_DISPOSITION_INFO_EX(ctypes.Structure):
                    _fields_ = [("DeleteFile", ctypes.c_byte)]
                
                fdi = FILE_DISPOSITION_INFO_EX()
                fdi.DeleteFile = DeleteFile
                
                # Set deletion info
                kernel32.SetFileInformationByHandle(
                    handle,
                    FILE_DISPOSITION_INFO,
                    ctypes.byref(fdi),
                    ctypes.sizeof(fdi)
                )
                
                kernel32.CloseHandle(handle)
                time.sleep(0.5)
                
                return not os.path.exists(path)
                
        except Exception as e:
            self.log_message(f"  Force delete failed: {e}")
            
        return False
        
    def schedule_delete_on_reboot(self, path):
        """Schedule file for deletion on reboot"""
        try:
            MOVEFILE_DELAY_UNTIL_REBOOT = 0x4
            if kernel32.MoveFileExW(path, None, MOVEFILE_DELAY_UNTIL_REBOOT):
                return True
            return False
        except:
            return False
            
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
            f"⚠️ File scheduled for deletion on reboot:\n\n"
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
        
    def show_error(self, error_msg):
        """Show error message"""
        messagebox.showerror(
            "Error",
            f"❌ Operation failed:\n\n{error_msg}"
        )

def main():
    # Check if running as administrator
    try:
        is_admin = ctypes.windll.shell32.IsUserAnAdmin()
    except:
        is_admin = False
    
    if not is_admin:
        try:
            ctypes.windll.shell32.ShellExecuteW(
                None, "runas", sys.executable, " ".join(sys.argv), None, 1
            )
        except:
            messagebox.showerror("Error", "This program requires Administrator privileges!")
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
    # Install required packages if missing
    try:
        import psutil
    except ImportError:
        print("Installing psutil...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "psutil"])
        import psutil
    
    main()