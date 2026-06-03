import tkinter as tk
from tkinter import ttk
import threading
from Service import ModeSelect

DEFAULT_DEVICE_ID = "1"
DEFAULT_DUT_POSITION = 1

class ModeSelectServiceTab:
    def __init__(self, notebook, get_server_func):
        self.get_server = get_server_func
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="ModeSelect")
        self._create_widgets()

    def _create_widgets(self):
        # 连接设置（一行）
        conn_frame = ttk.Frame(self.frame)
        conn_frame.pack(fill=tk.X, padx=5, pady=2)
        ttk.Label(conn_frame, text="Device ID:").pack(side=tk.LEFT, padx=2)
        self.device_id_entry = ttk.Entry(conn_frame, width=12)
        self.device_id_entry.insert(0, DEFAULT_DEVICE_ID)
        self.device_id_entry.pack(side=tk.LEFT, padx=2)
        ttk.Label(conn_frame, text="DUT Pos:").pack(side=tk.LEFT, padx=2)
        self.dut_pos_entry = ttk.Entry(conn_frame, width=4)
        self.dut_pos_entry.insert(0, str(DEFAULT_DUT_POSITION))
        self.dut_pos_entry.pack(side=tk.LEFT, padx=2)

        # 模式选择（一行）
        mode_frame = ttk.LabelFrame(self.frame, text="Boot Mode", padding=2)
        mode_frame.pack(fill=tk.X, padx=5, pady=2)
        self.mode_var = tk.StringVar(value="internal")
        ttk.Radiobutton(mode_frame, text="INTERNAL", variable=self.mode_var, value="internal").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(mode_frame, text="EXTERNAL", variable=self.mode_var, value="external").pack(side=tk.LEFT, padx=5)
        self.send_btn = ttk.Button(mode_frame, text="Select Boot Mode", command=self._send_request)
        self.send_btn.pack(side=tk.LEFT, padx=5)

        # 输出区域
        output_frame = ttk.LabelFrame(self.frame, text="Response", padding=2)
        output_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=2)
        self.output_text = tk.Text(output_frame, height=10, wrap=tk.WORD)
        self.output_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll = ttk.Scrollbar(output_frame, orient=tk.VERTICAL, command=self.output_text.yview)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.output_text.config(yscrollcommand=scroll.set)
        self.status_label = ttk.Label(self.frame, text="Ready", foreground="green")
        self.status_label.pack(fill=tk.X, padx=5, pady=2)

    def _log_message(self, msg, is_error=False):
        self.output_text.insert(tk.END, msg + "\n")
        self.output_text.see(tk.END)
        self.status_label.config(text=msg[:50], foreground="red" if is_error else "green")

    def _send_request(self):
        self.send_btn.config(state=tk.DISABLED)
        self.output_text.delete(1.0, tk.END)
        self._log_message("=== Sending ModeSelect Request ===")
        server = self.get_server()
        if not server:
            self._log_message("No server selected", is_error=True)
            self.send_btn.config(state=tk.NORMAL)
            return
        device_id = self.device_id_entry.get().strip()
        try:
            dut_pos = int(self.dut_pos_entry.get().strip())
        except:
            self._log_message("Invalid DUT position", is_error=True)
            self.send_btn.config(state=tk.NORMAL)
            return
        mode = self.mode_var.get()
        threading.Thread(target=self._grpc_call, args=(server, device_id, dut_pos, mode), daemon=True).start()

    def _grpc_call(self, server, device_id, dut_pos, mode):
        try:
            success, msg = ModeSelect.mode_select(server, device_id, dut_pos, mode, timeout=10)
            self.frame.after(0, self._on_response, success, msg)
        except Exception as e:
            self.frame.after(0, self._on_response, False, f"Unexpected error: {e}")

    def _on_response(self, success, msg):
        self.send_btn.config(state=tk.NORMAL)
        self._log_message("=== Response ===")
        if success:
            self._log_message(f"Success: {msg}")
        else:
            self._log_message(f"Failed: {msg}", is_error=True)