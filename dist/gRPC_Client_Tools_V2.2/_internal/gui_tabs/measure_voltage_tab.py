import tkinter as tk
from tkinter import ttk
import threading
from Service import MeasureVoltage

DEFAULT_DEVICE_ID = "1"
DEFAULT_DUT_POSITION = 1

class MeasureVoltageTab:
    def __init__(self, notebook, get_server_func):
        self.get_server = get_server_func
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="Measure Voltage")
        self._create_widgets()

    def _create_widgets(self):
        # 连接设置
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

        # 测量参数
        param_frame = ttk.LabelFrame(self.frame, text="Measurement Parameters", padding=2)
        param_frame.pack(fill=tk.X, padx=5, pady=2)
        ttk.Label(param_frame, text="Alias:").pack(side=tk.LEFT, padx=2)
        self.alias_combo = ttk.Combobox(param_frame, width=15, state="readonly")
        self.alias_combo.pack(side=tk.LEFT, padx=2)
        self.alias_combo.set("(no aliases)")
        ttk.Label(param_frame, text="Load Enabled:").pack(side=tk.LEFT, padx=2)
        self.load_enabled_var = tk.BooleanVar(value=False)
        self.load_enabled_check = ttk.Checkbutton(param_frame, variable=self.load_enabled_var)
        self.load_enabled_check.pack(side=tk.LEFT, padx=2)
        self.measure_btn = ttk.Button(param_frame, text="Measure Voltage", command=self._send_measure)
        self.measure_btn.pack(side=tk.LEFT, padx=5)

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

    # 由外部调用的更新别名方法（例如 SetProfile 成功后）
    def update_alias_list(self, aliases):
        """从外部更新下拉框的别名列表"""
        if not aliases:
            self.alias_combo['values'] = []
            self.alias_combo.set("(no aliases)")
            return
        self.alias_combo['values'] = aliases
        self.alias_combo.set(aliases[0])
        self._log_message(f"Alias list updated: {', '.join(aliases)}")

    def _log_message(self, msg, is_error=False):
        self.output_text.insert(tk.END, msg + "\n")
        self.output_text.see(tk.END)
        self.status_label.config(text=msg[:50], foreground="red" if is_error else "green")

    def _send_measure(self):
        self.measure_btn.config(state=tk.DISABLED)
        self.output_text.delete(1.0, tk.END)
        self._log_message("=== Sending MeasureVoltage Request ===")
        server = self.get_server()
        if not server:
            self._log_message("No server selected", is_error=True)
            self.measure_btn.config(state=tk.NORMAL)
            return
        device_id = self.device_id_entry.get().strip()
        try:
            dut_pos = int(self.dut_pos_entry.get().strip())
        except ValueError:
            self._log_message("Invalid DUT position", is_error=True)
            self.measure_btn.config(state=tk.NORMAL)
            return
        alias = self.alias_combo.get().strip()
        if not alias or alias == "(no aliases)":
            self._log_message("Please select a valid alias", is_error=True)
            self.measure_btn.config(state=tk.NORMAL)
            return
        load_enabled = self.load_enabled_var.get()
        threading.Thread(target=self._grpc_call,
                         args=(server, device_id, dut_pos, alias, load_enabled),
                         daemon=True).start()

    def _grpc_call(self, server, device_id, dut_pos, alias, load_enabled):
        try:
            success, voltage, msg = MeasureVoltage.measure_voltage(
                server, device_id, dut_pos, alias, load_enabled, timeout=10)
            self.frame.after(0, self._on_response, success, voltage, msg)
        except Exception as e:
            self.frame.after(0, self._on_response, False, 0.0, f"Unexpected error: {e}")

    def _on_response(self, success, voltage, msg):
        self.measure_btn.config(state=tk.NORMAL)
        self._log_message("=== Response ===")
        if success:
            self._log_message(f"Success: {msg}")
            self._log_message(f"Measured voltage: {voltage:.6f} V")
        else:
            self._log_message(f"Failed: {msg}", is_error=True)

    def get_alias_list(self):
        return self.alias_combo['values']