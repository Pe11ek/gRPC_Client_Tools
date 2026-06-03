import tkinter as tk
from tkinter import ttk
import threading
from Service import GetSWInfos

DEFAULT_DEVICE_ID = "1"
DEFAULT_DUT_POSITION = 1

class GetSWInfosTab:
    def __init__(self, notebook, get_server_func):
        self.get_server = get_server_func
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="GetSWInfos")
        self._create_widgets()

    def _create_widgets(self):
        conn_frame = ttk.LabelFrame(self.frame, text="Connection Settings", padding=5)
        conn_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(conn_frame, text="Device ID:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        self.device_id_entry = ttk.Entry(conn_frame, width=20)
        self.device_id_entry.insert(0, DEFAULT_DEVICE_ID)
        self.device_id_entry.grid(row=0, column=1, padx=5, pady=2)

        ttk.Label(conn_frame, text="DUT Position:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        self.dut_pos_entry = ttk.Entry(conn_frame, width=20)
        self.dut_pos_entry.insert(0, str(DEFAULT_DUT_POSITION))
        self.dut_pos_entry.grid(row=1, column=1, padx=5, pady=2)

        btn_frame = ttk.Frame(self.frame)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)
        self.send_btn = ttk.Button(btn_frame, text="Get SW Infos", command=self._send_request)
        self.send_btn.pack(side=tk.LEFT, padx=5)

        self.status_label = ttk.Label(self.frame, text="Ready", foreground="green")
        self.status_label.pack(fill=tk.X, padx=5, pady=2)

        output_frame = ttk.LabelFrame(self.frame, text="Response", padding=5)
        output_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.output_text = tk.Text(output_frame, height=15, wrap=tk.WORD)
        self.output_text.pack(fill=tk.BOTH, expand=True)
        scrollbar = ttk.Scrollbar(self.output_text, orient=tk.VERTICAL, command=self.output_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.output_text.config(yscrollcommand=scrollbar.set)

    def _log_message(self, msg, is_error=False):
        self.output_text.insert(tk.END, msg + "\n")
        self.output_text.see(tk.END)
        self.status_label.config(text=msg[:50], foreground="red" if is_error else "green")

    def _send_request(self):
        self.send_btn.config(state=tk.DISABLED)
        self.status_label.config(text="Sending...", foreground="orange")
        self.output_text.delete(1.0, tk.END)
        self._log_message("=== Sending GetSWInfos Request ===")

        server = self.get_server()
        if not server:
            self._log_message("Error: No server selected.", is_error=True)
            self.send_btn.config(state=tk.NORMAL)
            return

        device_id = self.device_id_entry.get().strip()
        try:
            dut_position = int(self.dut_pos_entry.get().strip())
        except ValueError:
            self._log_message("Error: DUT Position must be an integer.", is_error=True)
            self.send_btn.config(state=tk.NORMAL)
            return
        thread = threading.Thread(target=self._grpc_call,
                                  args=(server, device_id, dut_position),
                                  daemon=True)
        thread.start()

    def _grpc_call(self, server, device_id, dut_position):
        try:
            success, sw_list, msg = GetSWInfos.get_sw_infos(server, device_id, dut_position, timeout=10)
            self.frame.after(0, self._on_response, success, sw_list, msg)
        except Exception as e:
            self.frame.after(0, self._on_response, False, [], f"Unexpected error: {e}")

    def _on_response(self, success, sw_list, msg):
        self.send_btn.config(state=tk.NORMAL)
        self._log_message("=== Response ===")
        if not success:
            self._log_message(f"Failed: {msg}", is_error=True)
        else:
            self._log_message(f"Success: {msg}")
            if not sw_list:
                self._log_message("No SW info returned.")
            for idx, sw in enumerate(sw_list):
                self._log_message(f"--- SW Info #{idx+1} ---")
                self._log_message(f"  product_number : {sw.product_number}")
                self._log_message(f"  product_rstate : {sw.product_rstate}")
                self._log_message(f"  sw_name        : {sw.sw_name}")
                self._log_message(f"  comment        : {sw.comment}")