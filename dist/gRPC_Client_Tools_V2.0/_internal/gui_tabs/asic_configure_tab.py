import tkinter as tk
from tkinter import ttk, filedialog
import threading
from Service import AsicConfigure

DEFAULT_DEVICE_ID = "1"
DEFAULT_DUT_POSITION = 1
DEFAULT_DEVICE_ADDRESS = "0x40"

class AsicConfigurationServiceTab:
    def __init__(self, notebook, get_server_func):
        self.get_server = get_server_func
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="ASIC Config")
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

        # ASIC 参数（多行，但尽量紧凑）
        param_frame = ttk.LabelFrame(self.frame, text="ASIC Configuration", padding=2)
        param_frame.pack(fill=tk.X, padx=5, pady=2)
        # 第一行：Target Type + Device Address
        line1 = ttk.Frame(param_frame)
        line1.pack(fill=tk.X, pady=2)
        ttk.Label(line1, text="Target Type:").pack(side=tk.LEFT, padx=2)
        self.target_var = tk.StringVar(value="jtag")
        ttk.Radiobutton(line1, text="JTAG", variable=self.target_var, value="jtag").pack(side=tk.LEFT, padx=2)
        ttk.Radiobutton(line1, text="I2C", variable=self.target_var, value="i2c").pack(side=tk.LEFT, padx=2)
        ttk.Label(line1, text="Dev Address (hex):").pack(side=tk.LEFT, padx=2)
        self.address_entry = ttk.Entry(line1, width=6)
        self.address_entry.insert(0, DEFAULT_DEVICE_ADDRESS)
        self.address_entry.pack(side=tk.LEFT, padx=2)
        # 第二行：Firmware File
        line2 = ttk.Frame(param_frame)
        line2.pack(fill=tk.X, pady=2)
        ttk.Label(line2, text="Firmware File:").pack(side=tk.LEFT, padx=2)
        self.file_path_var = tk.StringVar()
        self.file_entry = ttk.Entry(line2, textvariable=self.file_path_var, width=30)
        self.file_entry.pack(side=tk.LEFT, padx=2)
        self.browse_btn = ttk.Button(line2, text="Browse", command=self._browse_file)
        self.browse_btn.pack(side=tk.LEFT, padx=2)
        self.send_btn = ttk.Button(line2, text="Apply ASIC Config", command=self._send_request)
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

    def _browse_file(self):
        filename = filedialog.askopenfilename(
            title="Select firmware file",
            filetypes=[("CSV files", "*.csv"), ("Binary files", "*.bin"), ("All files", "*.*")]
        )
        if filename:
            self.file_path_var.set(filename)

    def _log_message(self, msg, is_error=False):
        self.output_text.insert(tk.END, msg + "\n")
        self.output_text.see(tk.END)
        self.status_label.config(text=msg[:50], foreground="red" if is_error else "green")

    def _send_request(self):
        self.send_btn.config(state=tk.DISABLED)
        self.output_text.delete(1.0, tk.END)
        self._log_message("=== Sending ApplyAsicConfigure Request ===")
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
        target_type = self.target_var.get()
        addr_str = self.address_entry.get().strip()
        try:
            device_address = int(addr_str, 16)
        except:
            self._log_message("Device address must be hex", is_error=True)
            self.send_btn.config(state=tk.NORMAL)
            return
        file_path = self.file_path_var.get().strip()
        if not file_path:
            self._log_message("Select firmware file", is_error=True)
            self.send_btn.config(state=tk.NORMAL)
            return
        threading.Thread(target=self._grpc_call, args=(server, device_id, dut_pos, target_type, file_path, device_address), daemon=True).start()

    def _grpc_call(self, server, device_id, dut_pos, target_type, file_path, device_address):
        try:
            success, msg = AsicConfigure.apply_asic_configure(server, device_id, dut_pos, target_type, file_path, device_address, timeout=10)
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