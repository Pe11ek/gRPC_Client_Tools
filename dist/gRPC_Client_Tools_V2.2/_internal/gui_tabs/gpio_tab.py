import tkinter as tk
from tkinter import ttk
import threading
from Service import GPIO
import common_enums_pb2

DEFAULT_DEVICE_ID = "1"
DEFAULT_DUT_POSITION = 1

class GPIOTab:
    def __init__(self, notebook, get_server_func):
        self.get_server = get_server_func
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="GPIO")
        self._create_widgets()
        self._populate_alias_from_enum()   # 初始使用枚举中的别名

    def _populate_alias_from_enum(self):
        """从 common_enums_pb2.Gpio 枚举中提取所有非 UNSPECIFIED 的别名"""
        aliases = []
        for name, value in common_enums_pb2.Gpio.items():
            if value != common_enums_pb2.Gpio.GPIO_UNSPECIFIED:
                aliases.append(name)
        self.alias_list = aliases
        self.set_alias_combo['values'] = aliases
        self.get_alias_combo['values'] = aliases
        if aliases:
            self.set_alias_combo.set(aliases[0])
            self.get_alias_combo.set(aliases[0])
        # 可选：在输出区域记录
        if hasattr(self, 'output_text'):
            self._log_message(f"Initialized aliases from enum: {', '.join(aliases)}")

    def update_alias_list(self, aliases):
        """从外部（如 SetProfile 成功后）更新别名列表"""
        if not aliases:
            # 如果传入空列表，回退到枚举列表
            self._populate_alias_from_enum()
            return
        # 更新下拉框的值
        self.set_alias_combo['values'] = aliases
        self.get_alias_combo['values'] = aliases
        if aliases:
            self.set_alias_combo.set(aliases[0])
            self.get_alias_combo.set(aliases[0])
            self._log_message(f"Alias list updated from profile: {', '.join(aliases)}")
        else:
            self._log_message("Alias list updated but empty, keeping previous values.", is_error=False)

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

        # SetOutput 区域
        set_frame = ttk.LabelFrame(self.frame, text="Set Output", padding=2)
        set_frame.pack(fill=tk.X, padx=5, pady=2)
        ttk.Label(set_frame, text="Alias:").pack(side=tk.LEFT, padx=2)
        self.set_alias_combo = ttk.Combobox(set_frame, width=30, state="readonly")
        self.set_alias_combo.pack(side=tk.LEFT, padx=2)
        ttk.Label(set_frame, text="State:").pack(side=tk.LEFT, padx=2)
        self.set_state_var = tk.IntVar(value=0)
        ttk.Radiobutton(set_frame, text="LOW", variable=self.set_state_var, value=0).pack(side=tk.LEFT, padx=2)
        ttk.Radiobutton(set_frame, text="HIGH", variable=self.set_state_var, value=1).pack(side=tk.LEFT, padx=2)
        self.set_btn = ttk.Button(set_frame, text="Set Output", command=self._send_set)
        self.set_btn.pack(side=tk.LEFT, padx=5)

        # GetInput 区域
        get_frame = ttk.LabelFrame(self.frame, text="Get Input", padding=2)
        get_frame.pack(fill=tk.X, padx=5, pady=2)
        ttk.Label(get_frame, text="Alias:").pack(side=tk.LEFT, padx=2)
        self.get_alias_combo = ttk.Combobox(get_frame, width=30, state="readonly")
        self.get_alias_combo.pack(side=tk.LEFT, padx=2)
        self.get_btn = ttk.Button(get_frame, text="Get Input", command=self._send_get)
        self.get_btn.pack(side=tk.LEFT, padx=5)

        # SetSafeDefaults 区域
        safe_frame = ttk.LabelFrame(self.frame, text="Set Safe Defaults", padding=2)
        safe_frame.pack(fill=tk.X, padx=5, pady=2)
        self.safe_btn = ttk.Button(safe_frame, text="Set Safe Defaults", command=self._send_safe)
        self.safe_btn.pack(side=tk.LEFT, padx=5)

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

    def _disable_buttons(self):
        self.set_btn.config(state=tk.DISABLED)
        self.get_btn.config(state=tk.DISABLED)
        self.safe_btn.config(state=tk.DISABLED)

    def _enable_buttons(self):
        self.set_btn.config(state=tk.NORMAL)
        self.get_btn.config(state=tk.NORMAL)
        self.safe_btn.config(state=tk.NORMAL)

    def _send_set(self):
        self._disable_buttons()
        self.output_text.delete(1.0, tk.END)
        self._log_message("=== Sending SetOutput Request ===")
        server = self.get_server()
        if not server:
            self._log_message("No server selected", is_error=True)
            self._enable_buttons()
            return
        device_id = self.device_id_entry.get().strip()
        try:
            dut_pos = int(self.dut_pos_entry.get().strip())
        except ValueError:
            self._log_message("Invalid DUT position", is_error=True)
            self._enable_buttons()
            return
        alias = self.set_alias_combo.get().strip()
        if not alias:
            self._log_message("Alias required", is_error=True)
            self._enable_buttons()
            return
        state = bool(self.set_state_var.get())
        threading.Thread(target=self._grpc_set, args=(server, device_id, dut_pos, alias, state), daemon=True).start()

    def _grpc_set(self, server, device_id, dut_pos, alias, state):
        try:
            success, msg = GPIO.set_output(server, device_id, dut_pos, alias, state, timeout=10)
            self.frame.after(0, self._on_response, success, msg)
        except Exception as e:
            self.frame.after(0, self._on_response, False, f"Unexpected error: {e}")

    def _send_get(self):
        self._disable_buttons()
        self.output_text.delete(1.0, tk.END)
        self._log_message("=== Sending GetInput Request ===")
        server = self.get_server()
        if not server:
            self._log_message("No server selected", is_error=True)
            self._enable_buttons()
            return
        device_id = self.device_id_entry.get().strip()
        try:
            dut_pos = int(self.dut_pos_entry.get().strip())
        except ValueError:
            self._log_message("Invalid DUT position", is_error=True)
            self._enable_buttons()
            return
        alias = self.get_alias_combo.get().strip()
        if not alias:
            self._log_message("Alias required", is_error=True)
            self._enable_buttons()
            return
        threading.Thread(target=self._grpc_get, args=(server, device_id, dut_pos, alias), daemon=True).start()

    def _grpc_get(self, server, device_id, dut_pos, alias):
        try:
            success, state, msg = GPIO.get_input(server, device_id, dut_pos, alias, timeout=10)
            if success:
                self.frame.after(0, self._on_response_get, success, state, msg)
            else:
                self.frame.after(0, self._on_response, success, msg)
        except Exception as e:
            self.frame.after(0, self._on_response, False, f"Unexpected error: {e}")

    def _send_safe(self):
        self._disable_buttons()
        self.output_text.delete(1.0, tk.END)
        self._log_message("=== Sending SetSafeDefaults Request ===")
        server = self.get_server()
        if not server:
            self._log_message("No server selected", is_error=True)
            self._enable_buttons()
            return
        device_id = self.device_id_entry.get().strip()
        try:
            dut_pos = int(self.dut_pos_entry.get().strip())
        except ValueError:
            self._log_message("Invalid DUT position", is_error=True)
            self._enable_buttons()
            return
        threading.Thread(target=self._grpc_safe, args=(server, device_id, dut_pos), daemon=True).start()

    def _grpc_safe(self, server, device_id, dut_pos):
        try:
            success, msg = GPIO.set_safe_defaults(server, device_id, dut_pos, timeout=10)
            self.frame.after(0, self._on_response, success, msg)
        except Exception as e:
            self.frame.after(0, self._on_response, False, f"Unexpected error: {e}")

    def _on_response(self, success, msg):
        self._enable_buttons()
        self._log_message("=== Response ===")
        if success:
            self._log_message(f"Success: {msg}")
        else:
            self._log_message(f"Failed: {msg}", is_error=True)

    def _on_response_get(self, success, state, msg):
        self._enable_buttons()
        self._log_message("=== Response ===")
        if success:
            self._log_message(f"Input state: {state}")
            self._log_message(f"Message: {msg}")
        else:
            self._log_message(f"Failed: {msg}", is_error=True)

    def get_alias_list(self):
        return self.set_alias_combo['values']