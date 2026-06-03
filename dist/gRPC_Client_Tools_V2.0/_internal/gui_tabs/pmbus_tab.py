import tkinter as tk
from tkinter import ttk, filedialog
import threading
from Service import PMBus

DEFAULT_DEVICE_ID = "1"
DEFAULT_DUT_POSITION = 1

class PMBusTab:
    def __init__(self, notebook, get_server_func):
        self.get_server = get_server_func
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="PMBus")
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

        # 1. Set Control Mode（一行）
        ctrl_frame = ttk.LabelFrame(self.frame, text="Set Control Mode", padding=2)
        ctrl_frame.pack(fill=tk.X, padx=5, pady=2)
        self.ctrl_mode_var = tk.StringVar(value="programming")
        ttk.Radiobutton(ctrl_frame, text="NORMAL", variable=self.ctrl_mode_var, value="normal").pack(side=tk.LEFT, padx=2)
        ttk.Radiobutton(ctrl_frame, text="PROGRAMMING", variable=self.ctrl_mode_var, value="programming").pack(side=tk.LEFT, padx=2)
        self.ctrl_btn = ttk.Button(ctrl_frame, text="Set Control Mode", command=self._send_control)
        self.ctrl_btn.pack(side=tk.LEFT, padx=5)

        # 2. Set Clock Frequency（一行）
        clock_frame = ttk.LabelFrame(self.frame, text="Set Clock Frequency", padding=2)
        clock_frame.pack(fill=tk.X, padx=5, pady=2)
        self.clock_var = tk.StringVar(value="100khz")
        ttk.Radiobutton(clock_frame, text="100 kHz", variable=self.clock_var, value="100khz").pack(side=tk.LEFT, padx=2)
        ttk.Radiobutton(clock_frame, text="400 kHz", variable=self.clock_var, value="400khz").pack(side=tk.LEFT, padx=2)
        self.clock_btn = ttk.Button(clock_frame, text="Set Clock Frequency", command=self._send_clock)
        self.clock_btn.pack(side=tk.LEFT, padx=5)

        # 3. Load DC/DC Firmware（多行但紧凑）
        fw_frame = ttk.LabelFrame(self.frame, text="Load DC/DC Firmware", padding=2)
        fw_frame.pack(fill=tk.X, padx=5, pady=2)
        # 第一行：File Type + Target Type
        line1 = ttk.Frame(fw_frame)
        line1.pack(fill=tk.X, pady=2)
        ttk.Label(line1, text="File Type:").pack(side=tk.LEFT, padx=2)
        self.fw_type_var = tk.StringVar(value="binary")
        ttk.Radiobutton(line1, text="Config", variable=self.fw_type_var, value="config").pack(side=tk.LEFT, padx=2)
        ttk.Radiobutton(line1, text="Binary", variable=self.fw_type_var, value="binary").pack(side=tk.LEFT, padx=2)
        ttk.Label(line1, text="Target Type:").pack(side=tk.LEFT, padx=2)
        self.target_var = tk.StringVar(value="ti_tps54d24")
        target_combo = ttk.Combobox(line1, textvariable=self.target_var, values=[
            "ti_tps54d24", "adi_adp1055", "inf_xdpe15284", "ti_ucd3138128"
        ], state="readonly", width=20)
        target_combo.pack(side=tk.LEFT, padx=2)
        # 第二行：文件选择
        line2 = ttk.Frame(fw_frame)
        line2.pack(fill=tk.X, pady=2)
        ttk.Label(line2, text="Firmware File:").pack(side=tk.LEFT, padx=2)
        self.fw_file_var = tk.StringVar()
        self.fw_file_entry = ttk.Entry(line2, textvariable=self.fw_file_var, width=30)
        self.fw_file_entry.pack(side=tk.LEFT, padx=2)
        self.browse_btn = ttk.Button(line2, text="Browse", command=self._browse_file)
        self.browse_btn.pack(side=tk.LEFT, padx=2)
        self.fw_btn = ttk.Button(line2, text="Load Firmware", command=self._send_firmware)
        self.fw_btn.pack(side=tk.LEFT, padx=5)

        # 输出区域
        output_frame = ttk.LabelFrame(self.frame, text="Response", padding=2)
        output_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=2)
        self.output_text = tk.Text(output_frame, height=12, wrap=tk.WORD)
        self.output_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll = ttk.Scrollbar(output_frame, orient=tk.VERTICAL, command=self.output_text.yview)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.output_text.config(yscrollcommand=scroll.set)
        self.status_label = ttk.Label(self.frame, text="Ready", foreground="green")
        self.status_label.pack(fill=tk.X, padx=5, pady=2)

    def _browse_file(self):
        filename = filedialog.askopenfilename(title="Select firmware file", filetypes=[("Binary files", "*.bin"), ("All files", "*.*")])
        if filename:
            self.fw_file_var.set(filename)

    def _log_message(self, msg, is_error=False):
        self.output_text.insert(tk.END, msg + "\n")
        self.output_text.see(tk.END)
        self.status_label.config(text=msg[:50], foreground="red" if is_error else "green")

    def _disable_all_buttons(self):
        self.ctrl_btn.config(state=tk.DISABLED)
        self.clock_btn.config(state=tk.DISABLED)
        self.fw_btn.config(state=tk.DISABLED)

    def _enable_all_buttons(self):
        self.ctrl_btn.config(state=tk.NORMAL)
        self.clock_btn.config(state=tk.NORMAL)
        self.fw_btn.config(state=tk.NORMAL)

    def _send_control(self):
        self._disable_all_buttons()
        self.output_text.delete(1.0, tk.END)
        self._log_message("=== Sending SetControlMode ===")
        server = self.get_server()
        if not server:
            self._log_message("No server selected", is_error=True)
            self._enable_all_buttons()
            return
        device_id = self.device_id_entry.get().strip()
        try:
            dut_pos = int(self.dut_pos_entry.get().strip())
        except:
            self._log_message("Invalid DUT position", is_error=True)
            self._enable_all_buttons()
            return
        mode = self.ctrl_mode_var.get()
        threading.Thread(target=self._grpc_control, args=(server, device_id, dut_pos, mode), daemon=True).start()

    def _grpc_control(self, server, device_id, dut_pos, mode):
        try:
            success, msg = PMBus.set_control_mode(server, device_id, dut_pos, mode, timeout=10)
            self.frame.after(0, self._on_response, success, msg)
        except Exception as e:
            self.frame.after(0, self._on_response, False, f"Unexpected error: {e}")

    def _send_clock(self):
        self._disable_all_buttons()
        self.output_text.delete(1.0, tk.END)
        self._log_message("=== Sending SetClockFrequency ===")
        server = self.get_server()
        if not server:
            self._log_message("No server selected", is_error=True)
            self._enable_all_buttons()
            return
        device_id = self.device_id_entry.get().strip()
        try:
            dut_pos = int(self.dut_pos_entry.get().strip())
        except:
            self._log_message("Invalid DUT position", is_error=True)
            self._enable_all_buttons()
            return
        clock = self.clock_var.get()
        threading.Thread(target=self._grpc_clock, args=(server, device_id, dut_pos, clock), daemon=True).start()

    def _grpc_clock(self, server, device_id, dut_pos, clock):
        try:
            success, msg = PMBus.set_clock_frequency(server, device_id, dut_pos, clock, timeout=10)
            self.frame.after(0, self._on_response, success, msg)
        except Exception as e:
            self.frame.after(0, self._on_response, False, f"Unexpected error: {e}")

    def _send_firmware(self):
        self._disable_all_buttons()
        self.output_text.delete(1.0, tk.END)
        self._log_message("=== Sending LoadDcDcFirmware ===")
        server = self.get_server()
        if not server:
            self._log_message("No server selected", is_error=True)
            self._enable_all_buttons()
            return
        device_id = self.device_id_entry.get().strip()
        try:
            dut_pos = int(self.dut_pos_entry.get().strip())
        except:
            self._log_message("Invalid DUT position", is_error=True)
            self._enable_all_buttons()
            return
        file_type = self.fw_type_var.get()
        target_type = self.target_var.get()
        file_path = self.fw_file_var.get().strip()
        if not file_path:
            self._log_message("Select firmware file", is_error=True)
            self._enable_all_buttons()
            return
        threading.Thread(target=self._grpc_firmware, args=(server, device_id, dut_pos, file_type, target_type, file_path), daemon=True).start()

    def _grpc_firmware(self, server, device_id, dut_pos, file_type, target_type, file_path):
        try:
            success, msg = PMBus.load_dcdc_firmware(server, device_id, dut_pos, file_type, target_type, file_path, timeout=10)
            self.frame.after(0, self._on_response, success, msg)
        except Exception as e:
            self.frame.after(0, self._on_response, False, f"Unexpected error: {e}")

    def _on_response(self, success, msg):
        self._enable_all_buttons()
        self._log_message("=== Response ===")
        if success:
            self._log_message(f"Success: {msg}")
        else:
            self._log_message(f"Failed: {msg}", is_error=True)