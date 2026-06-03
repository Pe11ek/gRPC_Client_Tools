import tkinter as tk
from tkinter import ttk
import threading
from Service import FanControl

DEFAULT_DEVICE_ID = "1"
DEFAULT_DUT_POSITION = 1

class FanControlTab:
    def __init__(self, notebook, get_server_func):
        self.get_server = get_server_func
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="Fan Control")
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

        # 风扇别名选择（下拉框）
        alias_frame = ttk.LabelFrame(self.frame, text="Fan Selection", padding=2)
        alias_frame.pack(fill=tk.X, padx=5, pady=2)
        ttk.Label(alias_frame, text="Alias:").pack(side=tk.LEFT, padx=2)
        self.alias_combo = ttk.Combobox(alias_frame, width=15, state="readonly")
        self.alias_combo.pack(side=tk.LEFT, padx=2)
        self.alias_combo.set("(no aliases)")

        # 设置转速区域
        set_frame = ttk.LabelFrame(self.frame, text="Set Fan Speed", padding=2)
        set_frame.pack(fill=tk.X, padx=5, pady=2)
        ttk.Label(set_frame, text="Speed (0-100%):").pack(side=tk.LEFT, padx=2)
        self.speed_var = tk.IntVar(value=0)
        self.speed_entry = ttk.Entry(set_frame, width=5, textvariable=self.speed_var)
        self.speed_entry.pack(side=tk.LEFT, padx=2)
        self.set_btn = ttk.Button(set_frame, text="Set Speed", command=self._send_set_speed)
        self.set_btn.pack(side=tk.LEFT, padx=5)

        # 读取转速区域
        read_frame = ttk.LabelFrame(self.frame, text="Read Fan Speed", padding=2)
        read_frame.pack(fill=tk.X, padx=5, pady=2)
        self.read_btn = ttk.Button(read_frame, text="Read Current Speed", command=self._send_read_speed)
        self.read_btn.pack(side=tk.LEFT, padx=5)

        # 读取所有风扇信息区域
        info_frame = ttk.LabelFrame(self.frame, text="Fan Information", padding=2)
        info_frame.pack(fill=tk.X, padx=5, pady=2)
        self.info_btn = ttk.Button(info_frame, text="Read Fan Info", command=self._send_read_info)
        self.info_btn.pack(side=tk.LEFT, padx=5)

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

    def update_alias_list(self, aliases):
        """从外部（如 SetProfile 成功后）更新下拉框别名列表"""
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

    def _get_common_params(self):
        server = self.get_server()
        if not server:
            self._log_message("No server selected", is_error=True)
            return None
        device_id = self.device_id_entry.get().strip()
        try:
            dut_pos = int(self.dut_pos_entry.get().strip())
        except ValueError:
            self._log_message("Invalid DUT position", is_error=True)
            return None
        alias = self.alias_combo.get().strip()
        if not alias or alias == "(no aliases)":
            self._log_message("Please select a valid fan alias", is_error=True)
            return None
        return server, device_id, dut_pos, alias

    def _disable_buttons(self, *btns):
        for btn in btns:
            btn.config(state=tk.DISABLED)

    def _enable_buttons(self, *btns):
        for btn in btns:
            btn.config(state=tk.NORMAL)

    # ---------- Set Fan Speed ----------
    def _send_set_speed(self):
        self._disable_buttons(self.set_btn, self.read_btn, self.info_btn)
        self.output_text.delete(1.0, tk.END)
        self._log_message("=== Sending SetFanSpeed Request ===")
        params = self._get_common_params()
        if not params:
            self._enable_buttons(self.set_btn, self.read_btn, self.info_btn)
            return
        server, device_id, dut_pos, alias = params
        try:
            speed = int(self.speed_var.get())
            if speed < 0 or speed > 100:
                raise ValueError
        except:
            self._log_message("Speed must be integer between 0 and 100", is_error=True)
            self._enable_buttons(self.set_btn, self.read_btn, self.info_btn)
            return
        threading.Thread(target=self._grpc_set_speed,
                         args=(server, device_id, dut_pos, alias, speed),
                         daemon=True).start()

    def _grpc_set_speed(self, server, device_id, dut_pos, alias, speed):
        try:
            success, msg = FanControl.set_fan_speed(server, device_id, dut_pos, alias, speed, timeout=10)
            self.frame.after(0, self._on_set_speed_done, success, msg)
        except Exception as e:
            self.frame.after(0, self._on_set_speed_done, False, f"Unexpected error: {e}")

    def _on_set_speed_done(self, success, msg):
        self._enable_buttons(self.set_btn, self.read_btn, self.info_btn)
        self._log_message("=== SetFanSpeed Response ===")
        if success:
            self._log_message(f"Success: {msg}")
        else:
            self._log_message(f"Failed: {msg}", is_error=True)

    # ---------- Read Fan Speed ----------
    def _send_read_speed(self):
        self._disable_buttons(self.set_btn, self.read_btn, self.info_btn)
        self.output_text.delete(1.0, tk.END)
        self._log_message("=== Sending ReadFanSpeed Request ===")
        params = self._get_common_params()
        if not params:
            self._enable_buttons(self.set_btn, self.read_btn, self.info_btn)
            return
        server, device_id, dut_pos, alias = params
        threading.Thread(target=self._grpc_read_speed,
                         args=(server, device_id, dut_pos, alias),
                         daemon=True).start()

    def _grpc_read_speed(self, server, device_id, dut_pos, alias):
        try:
            success, speed, msg = FanControl.read_fan_speed(server, device_id, dut_pos, alias, timeout=10)
            self.frame.after(0, self._on_read_speed_done, success, speed, msg)
        except Exception as e:
            self.frame.after(0, self._on_read_speed_done, False, 0, f"Unexpected error: {e}")

    def _on_read_speed_done(self, success, speed, msg):
        self._enable_buttons(self.set_btn, self.read_btn, self.info_btn)
        self._log_message("=== ReadFanSpeed Response ===")
        if success:
            self._log_message(f"Success: {msg}")
            self._log_message(f"Fan speed: {speed}%")
        else:
            self._log_message(f"Failed: {msg}", is_error=True)

    # ---------- Read Fan Info ----------
    def _send_read_info(self):
        self._disable_buttons(self.set_btn, self.read_btn, self.info_btn)
        self.output_text.delete(1.0, tk.END)
        self._log_message("=== Sending ReadFanInfo Request ===")
        server = self.get_server()
        if not server:
            self._log_message("No server selected", is_error=True)
            self._enable_buttons(self.set_btn, self.read_btn, self.info_btn)
            return
        device_id = self.device_id_entry.get().strip()
        try:
            dut_pos = int(self.dut_pos_entry.get().strip())
        except ValueError:
            self._log_message("Invalid DUT position", is_error=True)
            self._enable_buttons(self.set_btn, self.read_btn, self.info_btn)
            return
        threading.Thread(target=self._grpc_read_info,
                         args=(server, device_id, dut_pos),
                         daemon=True).start()

    def _grpc_read_info(self, server, device_id, dut_pos):
        try:
            success, info_list, msg = FanControl.read_fan_info(server, device_id, dut_pos, timeout=10)
            self.frame.after(0, self._on_read_info_done, success, info_list, msg)
        except Exception as e:
            self.frame.after(0, self._on_read_info_done, False, [], f"Unexpected error: {e}")

    def _on_read_info_done(self, success, info_list, msg):
        self._enable_buttons(self.set_btn, self.read_btn, self.info_btn)
        self._log_message("=== ReadFanInfo Response ===")
        if not success:
            self._log_message(f"Failed: {msg}", is_error=True)
            return
        if not info_list:
            self._log_message("No fan info returned.")
            return
        for idx, info in enumerate(info_list):
            self._log_message(f"--- Fan #{idx+1} ---")
            self._log_message(f"  Fan Name     : {info['fan_name']}")
            self._log_message(f"  Detected     : {info['fan_detected']}")
            self._log_message(f"  Current (A)  : {info['current']:.3f}")
            self._log_message(f"  PWM Speed (%): {info['pwm_speed']}")

    def get_alias_list(self):
        return self.alias_combo['values']