import tkinter as tk
from tkinter import ttk
import threading
from Service import DutConnection

DEFAULT_DEVICE_ID = "1"
DEFAULT_DUT_POSITION = 1

class DutConnectionServiceTab:
    def __init__(self, notebook, get_server_func):
        self.get_server = get_server_func
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="DutConnection")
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

        # 按钮（一行）
        btn_frame = ttk.LabelFrame(self.frame, text="Check Connection", padding=2)
        btn_frame.pack(fill=tk.X, padx=5, pady=2)
        self.send_btn = ttk.Button(btn_frame, text="Check DUT Connection", command=self._send_request)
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
        self._log_message("=== Sending DutConnection Request ===")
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
        threading.Thread(target=self._grpc_call, args=(server, device_id, dut_pos), daemon=True).start()

    def _grpc_call(self, server, device_id, dut_pos):
        try:
            success, connected, msg = DutConnection.dut_connection(server, device_id, dut_pos, timeout=10)
            self.frame.after(0, self._on_response, success, connected, msg)
        except Exception as e:
            self.frame.after(0, self._on_response, False, False, f"Unexpected error: {e}")

    def _on_response(self, success, connected, msg):
        self.send_btn.config(state=tk.NORMAL)
        self._log_message("=== Response ===")
        if not success:
            self._log_message(f"Failed: {msg}", is_error=True)
        else:
            self._log_message(f"DUT Connected: {connected}")
            self._log_message(f"Message: {msg}")