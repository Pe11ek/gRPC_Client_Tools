import tkinter as tk
from tkinter import ttk
import threading
from Service import ExternalAlarm

DEFAULT_DEVICE_ID = "1"
DEFAULT_DUT_POSITION = 1

class ExternalAlarmServiceTab:
    def __init__(self, notebook, get_server_func):
        self.get_server = get_server_func
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="External Alarm")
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

        # Alarm 参数
        param_frame = ttk.LabelFrame(self.frame, text="Alarm Parameters", padding=5)
        param_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(param_frame, text="Alias:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        self.alias_combo = ttk.Combobox(param_frame, width=20, state="normal")  # 允许手动输入，但有下拉
        self.alias_combo.grid(row=0, column=1, padx=5, pady=2)
        self.alias_combo.set("XALM0")  # 默认值

        ttk.Label(param_frame, text="State:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        self.state_var = tk.StringVar(value="off")
        state_frame = ttk.Frame(param_frame)
        state_frame.grid(row=1, column=1, sticky=tk.W, padx=5, pady=2)
        ttk.Radiobutton(state_frame, text="ON", variable=self.state_var, value="on").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(state_frame, text="OFF", variable=self.state_var, value="off").pack(side=tk.LEFT, padx=5)

        self.send_btn = ttk.Button(param_frame, text="Set Alarm", command=self._send_request)
        self.send_btn.grid(row=2, column=0, columnspan=2, pady=5)

        # 输出区域
        output_frame = ttk.LabelFrame(self.frame, text="Response", padding=5)
        output_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.output_text = tk.Text(output_frame, height=10, wrap=tk.WORD)
        self.output_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll = ttk.Scrollbar(output_frame, orient=tk.VERTICAL, command=self.output_text.yview)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.output_text.config(yscrollcommand=scroll.set)

        self.status_label = ttk.Label(self.frame, text="Ready", foreground="green")
        self.status_label.pack(fill=tk.X, padx=5, pady=2)

    def get_alias_list(self):
        """返回当前别名下拉框的选项列表"""
        return self.alias_combo['values']

    def update_alias_list(self, aliases):
        """从外部（如 SetProfile 成功后）更新下拉框别名列表"""
        if not aliases:
            self.alias_combo['values'] = []
            self.alias_combo.set("")
            return
        self.alias_combo['values'] = aliases
        self.alias_combo.set(aliases[0])
        self._log_message(f"Alias list updated: {', '.join(aliases)}")

    def _log_message(self, msg, is_error=False):
        self.output_text.insert(tk.END, msg + "\n")
        self.output_text.see(tk.END)
        self.status_label.config(text=msg[:50], foreground="red" if is_error else "green")

    def _send_request(self):
        self.send_btn.config(state=tk.DISABLED)
        self.output_text.delete(1.0, tk.END)
        self._log_message("=== Sending ExternalAlarm Request ===")
        server = self.get_server()
        if not server:
            self._log_message("No server selected", is_error=True)
            self.send_btn.config(state=tk.NORMAL)
            return
        device_id = self.device_id_entry.get().strip()
        try:
            dut_pos = int(self.dut_pos_entry.get().strip())
        except ValueError:
            self._log_message("Invalid DUT position", is_error=True)
            self.send_btn.config(state=tk.NORMAL)
            return
        alias = self.alias_combo.get().strip()
        if not alias:
            self._log_message("Alias is required", is_error=True)
            self.send_btn.config(state=tk.NORMAL)
            return
        state = self.state_var.get()
        threading.Thread(target=self._grpc_call, args=(server, device_id, dut_pos, alias, state), daemon=True).start()

    def _grpc_call(self, server, device_id, dut_pos, alias, state):
        try:
            success, msg = ExternalAlarm.external_alarm(server, device_id, dut_pos, alias, state, timeout=10)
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