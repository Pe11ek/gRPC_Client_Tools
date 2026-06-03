# gui_tabs/uart_tab.py
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import logging
import json
from Service.UartService import select_uart, uart_configuration

logger = logging.getLogger(__name__)

class UartTab:
    def __init__(self, notebook, get_server_func):
        self.get_server = get_server_func
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="UART")
        self.alias_list = []
        self._create_widgets()
        self._update_alias_combo()

    def get_alias_list(self):
        return self.alias_list

    def update_alias_list(self, aliases):
        self.alias_list = aliases
        self._update_alias_combo()

    def _update_alias_combo(self):
        if hasattr(self, 'alias_combo'):
            self.alias_combo['values'] = self.alias_list
            if self.alias_list:
                self.alias_combo.set(self.alias_list[0])
            else:
                self.alias_combo.set("")

    def _create_widgets(self):
        # 主容器，左对齐所有内容
        main_frame = ttk.Frame(self.frame)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10, anchor=tk.NW)

        # ==================== 1. UART Configuration ====================
        cfg_frame = ttk.LabelFrame(main_frame, text="UART Configuration", padding=10)
        cfg_frame.pack(fill=tk.X, pady=(0, 10), anchor=tk.NW)

        # Alias 行
        alias_row = ttk.Frame(cfg_frame)
        alias_row.pack(fill=tk.X, pady=3, anchor=tk.W)
        ttk.Label(alias_row, text="UART Alias:", width=15).pack(side=tk.LEFT, padx=(0, 5))
        self.alias_combo = ttk.Combobox(alias_row, width=30, state="readonly")
        self.alias_combo.pack(side=tk.LEFT)

        # Direction 行
        dir_row = ttk.Frame(cfg_frame)
        dir_row.pack(fill=tk.X, pady=3, anchor=tk.W)
        ttk.Label(dir_row, text="Direction:", width=15).pack(side=tk.LEFT, padx=(0, 5))
        self.direction_var = tk.StringVar(value="TO_DUT")
        ttk.Radiobutton(dir_row, text="To DUT (Transmit)", variable=self.direction_var, value="TO_DUT").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(dir_row, text="From DUT (Receive)", variable=self.direction_var, value="FROM_DUT").pack(side=tk.LEFT, padx=5)

        # 配置参数网格
        params_frame = ttk.Frame(cfg_frame)
        params_frame.pack(fill=tk.X, pady=5, anchor=tk.W)

        # 行1: Baudrate, Parity
        ttk.Label(params_frame, text="Baudrate:", width=15).grid(row=0, column=0, sticky=tk.W, padx=(0,5), pady=2)
        self.baudrate_entry = ttk.Entry(params_frame, width=12)
        self.baudrate_entry.insert(0, "115200")
        self.baudrate_entry.grid(row=0, column=1, sticky=tk.W, padx=(0,20), pady=2)

        ttk.Label(params_frame, text="Parity:", width=10).grid(row=0, column=2, sticky=tk.W, padx=(0,5), pady=2)
        self.parity_combo = ttk.Combobox(params_frame, values=["NONE", "EVEN", "ODD", "MARK", "SPACE"], width=8, state="readonly")
        self.parity_combo.set("NONE")
        self.parity_combo.grid(row=0, column=3, sticky=tk.W, pady=2)

        # 行2: Data bits, Stop bits
        ttk.Label(params_frame, text="Data bits:", width=15).grid(row=1, column=0, sticky=tk.W, padx=(0,5), pady=2)
        self.databits_combo = ttk.Combobox(params_frame, values=["5","6","7","8"], width=4, state="readonly")
        self.databits_combo.set("8")
        self.databits_combo.grid(row=1, column=1, sticky=tk.W, padx=(0,20), pady=2)

        ttk.Label(params_frame, text="Stop bits:", width=10).grid(row=1, column=2, sticky=tk.W, padx=(0,5), pady=2)
        self.stopbits_combo = ttk.Combobox(params_frame, values=["1","2"], width=4, state="readonly")
        self.stopbits_combo.set("1")
        self.stopbits_combo.grid(row=1, column=3, sticky=tk.W, pady=2)

        # 行3: Hardware Interface, Voltage Level
        ttk.Label(params_frame, text="Hardware Interface:", width=15).grid(row=2, column=0, sticky=tk.W, padx=(0,5), pady=2)
        self.hw_combo = ttk.Combobox(params_frame, values=["RS232", "RS485", "RS422", "TTL"], width=10, state="readonly")
        self.hw_combo.set("RS485")
        self.hw_combo.grid(row=2, column=1, sticky=tk.W, padx=(0,20), pady=2)

        ttk.Label(params_frame, text="Voltage Level:", width=10).grid(row=2, column=2, sticky=tk.W, padx=(0,5), pady=2)
        self.voltage_combo = ttk.Combobox(params_frame, values=["V_1P8", "V_3P3", "V_5P0", "V_9P0"], width=8, state="readonly")
        self.voltage_combo.set("V_3P3")
        self.voltage_combo.grid(row=2, column=3, sticky=tk.W, pady=2)

        # Apply Configuration 按钮 - 左对齐
        self.config_btn = ttk.Button(cfg_frame, text="Apply Configuration", command=self._apply_configuration)
        self.config_btn.pack(anchor=tk.W, pady=(5,0))

        # ==================== 2. Execute UART Test ====================
        exec_frame = ttk.LabelFrame(main_frame, text="Execute UART Test", padding=10)
        exec_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10), anchor=tk.NW)

        ttk.Label(exec_frame, text="Data to send (optional):").pack(anchor=tk.W, pady=(0, 5))
        self.send_text = tk.Text(exec_frame, height=5, width=80)
        self.send_text.pack(fill=tk.X, pady=(0, 10))

        self.send_btn = ttk.Button(exec_frame, text="Execute UART Test", command=self._execute_uart_test)
        self.send_btn.pack(anchor=tk.W)

        # ==================== 3. Response ====================
        resp_frame = ttk.LabelFrame(main_frame, text="Response", padding=5)
        resp_frame.pack(fill=tk.BOTH, expand=True, anchor=tk.NW)

        self.response_text = tk.Text(resp_frame, height=8, wrap=tk.WORD)
        self.response_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        scroll = ttk.Scrollbar(resp_frame, orient=tk.VERTICAL, command=self.response_text.yview)
        self.response_text.config(yscrollcommand=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # 状态栏
        self.status_label = ttk.Label(self.frame, text="Ready", foreground="green", relief=tk.SUNKEN, anchor=tk.W)
        self.status_label.pack(fill=tk.X, side=tk.BOTTOM, padx=5, pady=2)

    def _log_status(self, msg, is_error=False):
        self.status_label.config(text=msg[:100], foreground="red" if is_error else "green")

    # ---------- Configuration ----------
    def _apply_configuration(self):
        server = self.get_server()
        if not server:
            self._log_status("No server selected", is_error=True)
            return
        device_id = "1"
        dut_pos = 1
        alias = self.alias_combo.get().strip()
        if not alias:
            self._log_status("Please select a UART alias", is_error=True)
            return
        direction = 1 if self.direction_var.get() == "TO_DUT" else 2
        try:
            baudrate = int(self.baudrate_entry.get().strip())
        except:
            self._log_status("Invalid baudrate", is_error=True)
            return
        parity = self.parity_combo.get()
        databits = int(self.databits_combo.get())
        stopbits = int(self.stopbits_combo.get())
        hw = self.hw_combo.get()
        voltage = self.voltage_combo.get()
        config = {
            "baudrate": baudrate,
            "parity": parity,
            "databits": databits,
            "stopbits": stopbits,
            "hardware_interface": hw,
            "voltage_level": voltage
        }
        uart_data = json.dumps(config)
        self.config_btn.config(state=tk.DISABLED)
        self._log_status("Applying UART configuration...")
        threading.Thread(target=self._grpc_uart_config,
                         args=(server, device_id, dut_pos, alias, uart_data, direction),
                         daemon=True).start()

    def _grpc_uart_config(self, server, device_id, dut_pos, alias, uart_data, direction):
        try:
            success, msg = uart_configuration(server, device_id, dut_pos, alias,
                                              uart_data=uart_data,
                                              uart_direction=direction,
                                              timeout=10)
            self.frame.after(0, self._on_config_result, success, msg)
        except Exception as e:
            self.frame.after(0, self._on_config_result, False, f"Exception: {e}")

    def _on_config_result(self, success, msg):
        self.config_btn.config(state=tk.NORMAL)
        if success:
            self.response_text.insert(tk.END, f"CONFIGURATION SUCCESS\nResponse: {msg}\n")
            self._log_status("Configuration applied successfully")
        else:
            self.response_text.insert(tk.END, f"CONFIGURATION FAILED\nError: {msg}\n")
            self._log_status("Configuration failed", is_error=True)

    # ---------- Execute UART Test ----------
    def _execute_uart_test(self):
        server = self.get_server()
        if not server:
            self._log_status("No server selected", is_error=True)
            return
        device_id = "1"
        dut_pos = 1
        alias = self.alias_combo.get().strip()
        if not alias:
            self._log_status("Please select a UART alias", is_error=True)
            return
        data = self.send_text.get("1.0", tk.END).strip()
        direction = 1 if self.direction_var.get() == "TO_DUT" else 2
        self.send_btn.config(state=tk.DISABLED)
        self.response_text.delete(1.0, tk.END)
        self._log_status("Sending UART test request...")
        threading.Thread(target=self._grpc_select_uart,
                         args=(server, device_id, dut_pos, alias, data, direction),
                         daemon=True).start()

    def _grpc_select_uart(self, server, device_id, dut_pos, alias, data, direction):
        try:
            success, result = select_uart(server, device_id, dut_pos, alias, data, direction, timeout=15)
            self.frame.after(0, self._on_uart_result, success, result)
        except Exception as e:
            self.frame.after(0, self._on_uart_result, False, f"Exception: {e}")

    def _on_uart_result(self, success, result):
        self.send_btn.config(state=tk.NORMAL)
        if success:
            self.response_text.insert(tk.END, f"UART TEST SUCCESS\nReceived data: {result}\n")
            self._log_status("UART test completed successfully")
        else:
            self.response_text.insert(tk.END, f"UART TEST FAILED\nError: {result}\n")
            self._log_status("UART test failed", is_error=True)