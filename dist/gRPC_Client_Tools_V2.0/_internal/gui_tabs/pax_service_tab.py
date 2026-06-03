import tkinter as tk
from tkinter import ttk
import threading
from Service import PaxService
from PB2 import common_enums_pb2

DEFAULT_DEVICE_ID = "1"
DEFAULT_DUT_POSITION = 1

class PaxServiceTab:
    def __init__(self, notebook, get_server_func):
        self.get_server = get_server_func
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="PAX Service")
        self._create_widgets()

    def _create_widgets(self):
        # 顶部连接设置（一行）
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

        # 枚举值准备
        adc_values = [(name, value) for name, value in common_enums_pb2.PaxAdc.items() if value != 0]
        self.adc_names = [f"{name} ({value})" for name, value in adc_values]
        self.adc_values = [value for name, value in adc_values]

        transistor_values = [(name, value) for name, value in common_enums_pb2.PaxTransistor.items() if value != 0]
        self.transistor_names = [f"{name} ({value})" for name, value in transistor_values]
        self.transistor_values = [value for name, value in transistor_values]

        gpio_values = [(name, value) for name, value in common_enums_pb2.Gpio.items() if value != 0]
        self.gpio_names = [f"{name} ({value})" for name, value in gpio_values]
        self.gpio_values = [value for name, value in gpio_values]

        # ========== 1. 初始化与测量 ==========
        grp1 = ttk.LabelFrame(self.frame, text="Initialization & Measurements", padding=5)
        grp1.pack(fill=tk.X, padx=5, pady=2)

        row1 = ttk.Frame(grp1)
        row1.pack(fill=tk.X, pady=2)
        ttk.Button(row1, text="PaxInitialize", command=self._pax_initialize).pack(side=tk.LEFT, padx=2)
        ttk.Button(row1, text="PaxMeasureVoltage", command=self._pax_measure_voltage).pack(side=tk.LEFT, padx=2)
        ttk.Button(row1, text="PaxMeasureTemperature", command=self._pax_measure_temperature).pack(side=tk.LEFT, padx=2)

        row2 = ttk.Frame(grp1)
        row2.pack(fill=tk.X, pady=2)
        ttk.Label(row2, text="ADC:").pack(side=tk.LEFT, padx=2)
        self.adc_combo = ttk.Combobox(row2, values=self.adc_names, state="readonly", width=30)
        self.adc_combo.pack(side=tk.LEFT, padx=2)
        if self.adc_names:
            self.adc_combo.set(self.adc_names[0])
        ttk.Button(row2, text="MeasureSpecificVoltage", command=self._pax_measure_specific_voltage).pack(side=tk.LEFT, padx=2)

        # ========== 2. 配置与开关 ==========
        grp2 = ttk.LabelFrame(self.frame, text="Configuration & Switches", padding=5)
        grp2.pack(fill=tk.X, padx=5, pady=2)

        # 2.1 DAC Range + SetDacRange
        row_dac = ttk.Frame(grp2)
        row_dac.pack(fill=tk.X, pady=2)
        ttk.Label(row_dac, text="DAC Range:").pack(side=tk.LEFT, padx=2)
        self.dac_range_var = tk.StringVar(value="ldmos")
        ttk.Radiobutton(row_dac, text="LDMOS", variable=self.dac_range_var, value="ldmos").pack(side=tk.LEFT, padx=2)
        ttk.Radiobutton(row_dac, text="GAN", variable=self.dac_range_var, value="gan").pack(side=tk.LEFT, padx=2)
        ttk.Button(row_dac, text="SetDacRange", command=self._pax_set_dac_range).pack(side=tk.LEFT, padx=5)

        # 2.2 Gate Voltage
        row_gate = ttk.Frame(grp2)
        row_gate.pack(fill=tk.X, pady=2)
        ttk.Label(row_gate, text="Transistor:").pack(side=tk.LEFT, padx=2)
        self.trans_combo = ttk.Combobox(row_gate, values=self.transistor_names, state="readonly", width=25)
        self.trans_combo.pack(side=tk.LEFT, padx=2)
        if self.transistor_names:
            self.trans_combo.set(self.transistor_names[0])
        ttk.Label(row_gate, text="Voltage (V):").pack(side=tk.LEFT, padx=2)
        self.gate_volt_entry = ttk.Entry(row_gate, width=6)
        self.gate_volt_entry.insert(0, "0.0")
        self.gate_volt_entry.pack(side=tk.LEFT, padx=2)
        ttk.Button(row_gate, text="SetGateVoltage", command=self._pax_set_gate_voltage).pack(side=tk.LEFT, padx=2)

        # 2.3 Simple switches (Dmm, Temp, DacRangeSwitch)
        row_simple = ttk.Frame(grp2)
        row_simple.pack(fill=tk.X, pady=2)
        ttk.Button(row_simple, text="SetDmm", command=self._switch_set_dmm).pack(side=tk.LEFT, padx=2)
        ttk.Button(row_simple, text="SetTemp", command=self._switch_set_temp).pack(side=tk.LEFT, padx=2)
        ttk.Button(row_simple, text="SetDacRange (switch)", command=self._switch_set_dac_range).pack(side=tk.LEFT, padx=2)

        # 2.4 State switches (on/off) - 使用多行网格布局
        state_frame = ttk.LabelFrame(grp2, text="State Switches", padding=3)
        state_frame.pack(fill=tk.X, pady=2)
        state_ops = [
            ("Vdd", self._switch_set_vdd),
            ("Tdd", self._switch_set_tdd),
            ("MpaOn", self._switch_set_mpa_on),
            ("Dc5V", self._switch_set_dc5v),
            ("DcN7V", self._switch_set_dc_n7v),
            ("DcN5V", self._switch_set_dc_n5v),
            ("PaReset", self._switch_set_pa_reset),
            ("1V8Tor", self._switch_set_1v8_tor),
        ]
        # 每行4个开关
        for i in range(0, len(state_ops), 4):
            row = ttk.Frame(state_frame)
            row.pack(fill=tk.X, pady=2)
            for j in range(4):
                if i+j < len(state_ops):
                    text, cmd = state_ops[i+j]
                    frame = ttk.Frame(row)
                    frame.pack(side=tk.LEFT, padx=5)
                    ttk.Label(frame, text=text).pack(side=tk.LEFT)
                    var = tk.StringVar(value="off")
                    ttk.Radiobutton(frame, text="ON", variable=var, value="on").pack(side=tk.LEFT)
                    ttk.Radiobutton(frame, text="OFF", variable=var, value="off").pack(side=tk.LEFT)
                    setattr(self, f"state_{text}_var", var)
                    btn = ttk.Button(frame, text="Send", command=lambda c=cmd, v=var: c(v.get()))
                    btn.pack(side=tk.LEFT, padx=2)

        # 2.5 RF Path 和 GPIO
        row_rf = ttk.Frame(grp2)
        row_rf.pack(fill=tk.X, pady=2)
        ttk.Label(row_rf, text="RF Path:").pack(side=tk.LEFT, padx=2)
        self.rf_path_var = tk.StringVar(value="rx")
        ttk.Radiobutton(row_rf, text="RX", variable=self.rf_path_var, value="rx").pack(side=tk.LEFT, padx=2)
        ttk.Radiobutton(row_rf, text="TOR", variable=self.rf_path_var, value="tor").pack(side=tk.LEFT, padx=2)
        ttk.Button(row_rf, text="SetRfPath", command=self._switch_set_rf_path).pack(side=tk.LEFT, padx=5)

        row_gpio = ttk.Frame(grp2)
        row_gpio.pack(fill=tk.X, pady=2)
        ttk.Label(row_gpio, text="GPIO:").pack(side=tk.LEFT, padx=2)
        self.gpio_combo = ttk.Combobox(row_gpio, values=self.gpio_names, state="readonly", width=20)
        self.gpio_combo.pack(side=tk.LEFT, padx=2)
        if self.gpio_names:
            self.gpio_combo.set(self.gpio_names[0])
        ttk.Label(row_gpio, text="Level:").pack(side=tk.LEFT, padx=2)
        self.gpio_level_var = tk.StringVar(value="hi")
        ttk.Radiobutton(row_gpio, text="HI", variable=self.gpio_level_var, value="hi").pack(side=tk.LEFT, padx=2)
        ttk.Radiobutton(row_gpio, text="LO", variable=self.gpio_level_var, value="lo").pack(side=tk.LEFT, padx=2)
        ttk.Button(row_gpio, text="SetGpio", command=self._set_gpio).pack(side=tk.LEFT, padx=5)

        # ========== 3. 电流测量 ==========
        grp3 = ttk.LabelFrame(self.frame, text="Current Measurements", padding=5)
        grp3.pack(fill=tk.X, padx=5, pady=2)

        row_cur = ttk.Frame(grp3)
        row_cur.pack(fill=tk.X, pady=2)
        ttk.Label(row_cur, text="Transistor:").pack(side=tk.LEFT, padx=2)
        self.cur_trans_combo = ttk.Combobox(row_cur, values=self.transistor_names, state="readonly", width=30)
        self.cur_trans_combo.pack(side=tk.LEFT, padx=2)
        if self.transistor_names:
            self.cur_trans_combo.set(self.transistor_names[0])
        ttk.Button(row_cur, text="MeasureDrainBiasCurrent", command=self._pax_measure_drain_bias).pack(side=tk.LEFT, padx=2)
        ttk.Button(row_cur, text="MeasureGateLeakageCurrent", command=self._pax_measure_gate_leakage).pack(side=tk.LEFT, padx=2)

        # 响应文本框（占满剩余空间）
        output_frame = ttk.LabelFrame(self.frame, text="Response", padding=5)
        output_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=2)
        self.output_text = tk.Text(output_frame, height=8, wrap=tk.WORD)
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

    # ---------- 通用 ----------
    def _get_server_params(self):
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
        return server, device_id, dut_pos

    def _run(self, func, *args):
        self.output_text.delete(1.0, tk.END)
        self._log_message(f"=== Sending {func.__name__} ===")
        thread = threading.Thread(target=self._grpc_wrapper, args=(func, args), daemon=True)
        thread.start()

    def _grpc_wrapper(self, func, args):
        try:
            ret = func(*args)
        except Exception as e:
            ret = (False, f"Exception: {e}")
        # 根据返回值类型处理显示
        self.frame.after(0, self._on_response, ret)

    def _on_response(self, result):
        self._log_message("=== Response ===")
        if isinstance(result, tuple) and len(result) == 2:
            success, msg = result
            if success:
                self._log_message(f"Success: {msg}")
            else:
                self._log_message(f"Failed: {msg}", is_error=True)
        elif isinstance(result, tuple) and len(result) == 3:
            success, value, msg = result
            if success:
                self._log_message(f"Success: {msg}")
                self._log_message(f"Value: {value}")
            else:
                self._log_message(f"Failed: {msg}", is_error=True)
        else:
            self._log_message(f"Unexpected result: {result}")

    # ---------- RPC 调用 ----------
    def _pax_initialize(self):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        self._run(PaxService.pax_initialize, server, dev_id, dut_pos)

    def _pax_measure_voltage(self):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        self._run(PaxService.pax_measure_voltage, server, dev_id, dut_pos)

    def _pax_measure_temperature(self):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        self._run(PaxService.pax_measure_temperature, server, dev_id, dut_pos)

    def _pax_measure_specific_voltage(self):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        idx = self.adc_combo.current()
        if idx < 0:
            self._log_message("Please select ADC", is_error=True)
            return
        adc_val = self.adc_values[idx]
        self._run(PaxService.pax_measure_specific_voltage, server, dev_id, dut_pos, adc_val)

    def _pax_set_dac_range(self):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        rng = self.dac_range_var.get()
        self._run(PaxService.pax_set_dac_range, server, dev_id, dut_pos, rng)

    def _pax_set_gate_voltage(self):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        idx = self.trans_combo.current()
        if idx < 0:
            self._log_message("Select transistor", is_error=True)
            return
        trans = self.transistor_values[idx]
        try:
            volt = float(self.gate_volt_entry.get())
        except:
            self._log_message("Invalid voltage", is_error=True)
            return
        self._run(PaxService.pax_set_gate_voltage, server, dev_id, dut_pos, trans, volt)

    def _switch_set_dmm(self):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        self._run(PaxService.switch_set_dmm, server, dev_id, dut_pos)

    def _switch_set_temp(self):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        self._run(PaxService.switch_set_temp, server, dev_id, dut_pos)

    def _switch_set_dac_range(self):
        # same as pax_set_dac_range
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        rng = self.dac_range_var.get()
        self._run(PaxService.switch_set_dac_range, server, dev_id, dut_pos, rng)

    def _switch_set_vdd(self, state):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        self._run(PaxService.switch_set_vdd, server, dev_id, dut_pos, state)

    def _switch_set_tdd(self, state):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        self._run(PaxService.switch_set_tdd, server, dev_id, dut_pos, state)

    def _switch_set_mpa_on(self, state):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        self._run(PaxService.switch_set_mpa_on, server, dev_id, dut_pos, state)

    def _switch_set_dc5v(self, state):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        self._run(PaxService.switch_set_dc5v, server, dev_id, dut_pos, state)

    def _switch_set_dc_n7v(self, state):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        self._run(PaxService.switch_set_dc_n7v, server, dev_id, dut_pos, state)

    def _switch_set_dc_n5v(self, state):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        self._run(PaxService.switch_set_dc_n5v, server, dev_id, dut_pos, state)

    def _switch_set_pa_reset(self, state):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        self._run(PaxService.switch_set_pa_reset, server, dev_id, dut_pos, state)

    def _switch_set_1v8_tor(self, state):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        self._run(PaxService.switch_set_1v8_tor, server, dev_id, dut_pos, state)

    def _switch_set_rf_path(self):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        path = self.rf_path_var.get()
        self._run(PaxService.switch_set_rf_path, server, dev_id, dut_pos, path)

    def _set_gpio(self):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        idx = self.gpio_combo.current()
        if idx < 0:
            self._log_message("Select GPIO", is_error=True)
            return
        gpio_val = self.gpio_values[idx]
        level = self.gpio_level_var.get()
        self._run(PaxService.set_gpio_pax, server, dev_id, dut_pos, gpio_val, level)

    def _pax_measure_drain_bias(self):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        idx = self.cur_trans_combo.current()
        if idx < 0:
            self._log_message("Select transistor", is_error=True)
            return
        trans = self.transistor_values[idx]
        self._run(PaxService.pax_measure_drain_bias_current, server, dev_id, dut_pos, trans)

    def _pax_measure_gate_leakage(self):
        p = self._get_server_params()
        if not p:
            return
        server, dev_id, dut_pos = p
        idx = self.cur_trans_combo.current()
        if idx < 0:
            self._log_message("Select transistor", is_error=True)
            return
        trans = self.transistor_values[idx]
        self._run(PaxService.pax_measure_gate_leakage_current, server, dev_id, dut_pos, trans)