# gui_tabs/configuration_tab.py
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import os
import json
import re
from Service import ConfigurationService, GetSWInfos

DEFAULT_DEVICE_ID = "1"
DEFAULT_DUT_POSITION = 1

class ConfigurationTab:
    def __init__(self, notebook, get_server_func, gpio_tab, measure_voltage_tab, fan_control_tab, ext_alarm_tab):
        self.get_server = get_server_func
        self.gpio_tab = gpio_tab
        self.measure_voltage_tab = measure_voltage_tab
        self.fan_control_tab = fan_control_tab
        self.ext_alarm_tab = ext_alarm_tab
        self.uart_tab = None          # 将由外部注入
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="Configuration")
        self._create_widgets()

    def set_uart_tab(self, uart_tab):
        self.uart_tab = uart_tab

    def _create_widgets(self):
        # 顶部连接设置
        top_frame = ttk.Frame(self.frame)
        top_frame.pack(fill=tk.X, padx=5, pady=2)
        ttk.Label(top_frame, text="Device ID:").pack(side=tk.LEFT, padx=2)
        self.device_id_entry = ttk.Entry(top_frame, width=12)
        self.device_id_entry.insert(0, DEFAULT_DEVICE_ID)
        self.device_id_entry.pack(side=tk.LEFT, padx=2)
        ttk.Label(top_frame, text="DUT Pos:").pack(side=tk.LEFT, padx=2)
        self.dut_pos_entry = ttk.Entry(top_frame, width=4)
        self.dut_pos_entry.insert(0, str(DEFAULT_DUT_POSITION))
        self.dut_pos_entry.pack(side=tk.LEFT, padx=2)
        self.refresh_all_btn = ttk.Button(top_frame, text="Refresh All", command=self._refresh_all)
        self.refresh_all_btn.pack(side=tk.LEFT, padx=5)

        # 快速操作：Set Profile (JSON)
        set_profile_frame = ttk.LabelFrame(self.frame, text="Set Profile (JSON)", padding=2)
        set_profile_frame.pack(fill=tk.X, padx=5, pady=2)
        row1 = ttk.Frame(set_profile_frame)
        row1.pack(fill=tk.X, pady=2)
        ttk.Label(row1, text="JSON File:").pack(side=tk.LEFT, padx=2)
        self.profile_file_var = tk.StringVar()
        self.profile_file_entry = ttk.Entry(row1, textvariable=self.profile_file_var, width=80)
        self.profile_file_entry.pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)
        self.browse_profile_btn = ttk.Button(row1, text="Browse", command=self._browse_profile)
        self.browse_profile_btn.pack(side=tk.LEFT, padx=2)
        row2 = ttk.Frame(set_profile_frame)
        row2.pack(fill=tk.X, pady=2)
        ttk.Label(row2, text="HW Filter:").pack(side=tk.LEFT, padx=2)
        self.profile_filter_combo = ttk.Combobox(row2, width=20, state="readonly")
        self.profile_filter_combo.pack(side=tk.LEFT, padx=2)
        self.set_profile_btn = ttk.Button(row2, text="Set Profile", command=self._send_set_profile)
        self.set_profile_btn.pack(side=tk.LEFT, padx=5)
        self.hw_targets_label = ttk.Label(row2, text="", foreground="gray")
        self.hw_targets_label.pack(side=tk.LEFT, padx=5)

        # 快速操作：Load Config File
        load_cfg_frame = ttk.LabelFrame(self.frame, text="Load Configuration File", padding=2)
        load_cfg_frame.pack(fill=tk.X, padx=5, pady=2)
        row = ttk.Frame(load_cfg_frame)
        row.pack(fill=tk.X, pady=2)
        ttk.Label(row, text="File:").pack(side=tk.LEFT, padx=2)
        self.cfg_file_var = tk.StringVar()
        self.cfg_file_entry = ttk.Entry(row, textvariable=self.cfg_file_var, width=80)
        self.cfg_file_entry.pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)
        self.browse_cfg_btn = ttk.Button(row, text="Browse", command=self._browse_cfg)
        self.browse_cfg_btn.pack(side=tk.LEFT, padx=2)
        self.load_cfg_btn = ttk.Button(row, text="Load Config File", command=self._send_load_cfg)
        self.load_cfg_btn.pack(side=tk.LEFT, padx=5)

        # 硬件信息区域
        hw_frame = ttk.LabelFrame(self.frame, text="Hardware Information", padding=5)
        hw_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        hw_toolbar = ttk.Frame(hw_frame)
        hw_toolbar.pack(fill=tk.X, padx=2, pady=2)
        self.get_hw_btn = ttk.Button(hw_toolbar, text="Get HW Info", command=self._get_hw_info)
        self.get_hw_btn.pack(side=tk.LEFT, padx=2)
        self.save_hw_btn = ttk.Button(hw_toolbar, text="Save Selected", command=self._save_selected_hw)
        self.save_hw_btn.pack(side=tk.LEFT, padx=2)
        self.erase_hw_btn = ttk.Button(hw_toolbar, text="Erase Selected", command=self._erase_selected_hw)
        self.erase_hw_btn.pack(side=tk.LEFT, padx=2)
        self.add_hw_btn = ttk.Button(hw_toolbar, text="Add New", command=self._add_hw_entry)
        self.add_hw_btn.pack(side=tk.LEFT, padx=2)

        columns = ("serial_number", "product_number", "product_rstate", "hw_name", "comment")
        self.hw_tree = ttk.Treeview(hw_frame, columns=columns, show="headings", height=6, selectmode='browse')
        self.hw_tree.heading("serial_number", text="Serial Number")
        self.hw_tree.heading("product_number", text="Product Number")
        self.hw_tree.heading("product_rstate", text="R-State")
        self.hw_tree.heading("hw_name", text="HW Name")
        self.hw_tree.heading("comment", text="Comment")
        for col in columns:
            self.hw_tree.column(col, width=150 if col != "comment" else 250)
        self.hw_tree.tag_configure('oddrow', background='#f9f9f9')
        self.hw_tree.tag_configure('evenrow', background='white')
        hw_scroll = ttk.Scrollbar(hw_frame, orient=tk.VERTICAL, command=self.hw_tree.yview)
        self.hw_tree.configure(yscrollcommand=hw_scroll.set)
        self.hw_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        hw_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.hw_tree.bind("<Double-1>", self._on_treeview_double_click)

        # 软件信息区域
        sw_frame = ttk.LabelFrame(self.frame, text="Software Information", padding=5)
        sw_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        sw_toolbar = ttk.Frame(sw_frame)
        sw_toolbar.pack(fill=tk.X, padx=2, pady=2)
        self.get_sw_btn = ttk.Button(sw_toolbar, text="Get SW Info", command=self._get_sw_info)
        self.get_sw_btn.pack(side=tk.LEFT, padx=2)

        sw_columns = ("product_number", "product_rstate", "sw_name", "comment")
        self.sw_tree = ttk.Treeview(sw_frame, columns=sw_columns, show="headings", height=4, selectmode='browse')
        self.sw_tree.heading("product_number", text="Product Number")
        self.sw_tree.heading("product_rstate", text="R-State")
        self.sw_tree.heading("sw_name", text="SW Name")
        self.sw_tree.heading("comment", text="Comment")
        for col in sw_columns:
            self.sw_tree.column(col, width=180 if col != "comment" else 280)
        self.sw_tree.tag_configure('oddrow', background='#f9f9f9')
        self.sw_tree.tag_configure('evenrow', background='white')
        sw_scroll = ttk.Scrollbar(sw_frame, orient=tk.VERTICAL, command=self.sw_tree.yview)
        self.sw_tree.configure(yscrollcommand=sw_scroll.set)
        self.sw_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sw_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # 输出区域
        output_frame = ttk.LabelFrame(self.frame, text="Output", padding=5)
        output_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.output_text = tk.Text(output_frame, height=8, wrap=tk.WORD, font=('Consolas', 10))
        self.output_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        out_scroll = ttk.Scrollbar(output_frame, orient=tk.VERTICAL, command=self.output_text.yview)
        out_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.output_text.config(yscrollcommand=out_scroll.set)

        self.status_label = ttk.Label(self.frame, text="Ready", foreground="green")
        self.status_label.pack(fill=tk.X, padx=5, pady=2)

        self._log_status("Ready. Click 'Refresh All' to load data.")

    # ------------------ 辅助方法 ------------------
    def _log_status(self, msg, is_error=False):
        self.status_label.config(text=msg[:60], foreground="red" if is_error else "green")

    def _log_message(self, msg, is_error=False):
        self.output_text.insert(tk.END, msg + "\n")
        self.output_text.see(tk.END)
        if is_error:
            self.status_label.config(text="Error", foreground="red")
        else:
            self.status_label.config(text=msg[:50], foreground="green")

    def _set_hw_buttons_state(self, state):
        for btn in [self.get_hw_btn, self.save_hw_btn, self.erase_hw_btn, self.add_hw_btn]:
            btn.config(state=state)

    def _set_sw_button_state(self, state):
        self.get_sw_btn.config(state=state)

    # ------------------ 可编辑表格 ------------------
    def _on_treeview_double_click(self, event):
        region = self.hw_tree.identify_region(event.x, event.y)
        if region != "cell":
            return
        column = self.hw_tree.identify_column(event.x)
        item = self.hw_tree.identify_row(event.y)
        if not item:
            return
        col_index = int(column[1:]) - 1
        current_value = self.hw_tree.item(item, "values")[col_index]
        x, y, width, height = self.hw_tree.bbox(item, column)
        entry = tk.Entry(self.hw_tree, width=width//7, font=('Segoe UI', 9))
        entry.place(x=x, y=y, width=width, height=height)
        entry.insert(0, current_value)
        entry.focus_set()
        entry.bind("<Return>", lambda e, i=item, c=col_index, w=entry: self._save_edit(i, c, w))
        entry.bind("<FocusOut>", lambda e, w=entry: w.destroy())

    def _save_edit(self, item, col_index, entry):
        new_value = entry.get()
        entry.destroy()
        values = list(self.hw_tree.item(item, "values"))
        if col_index < len(values):
            values[col_index] = new_value
        self.hw_tree.item(item, values=tuple(values))

    # ------------------ 文件浏览与 JSON 解析 ------------------
    def _browse_profile(self):
        filename = filedialog.askopenfilename(title="Select Profile JSON File", filetypes=[("JSON files", "*.json")])
        if filename:
            self.profile_file_var.set(filename)
            self._parse_profile_targets(filename)

    def _parse_profile_targets(self, json_path):
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                content = re.sub(r"//.*", "", f.read())
                data = json.loads(content)
            ti_config = data.get('TestInterfaceConfiguration')
            if not ti_config:
                raise ValueError("Missing 'TestInterfaceConfiguration'")
            group = next(iter(ti_config.values()), None)
            if not group:
                raise ValueError("No profile group")
            targets = list(group.keys())
            targets = sorted(set(targets))
            self.profile_filter_combo['values'] = [""] + targets
            if targets:
                self.profile_filter_combo.set("")
                self.hw_targets_label.config(text=f"Found: {', '.join(targets)}", foreground="green")
            else:
                self.hw_targets_label.config(text="No targets found", foreground="red")
        except Exception as e:
            self._log_message(f"Failed to parse JSON: {e}", is_error=True)
            self.profile_filter_combo['values'] = []
            self.profile_filter_combo.set("")
            self.hw_targets_label.config(text="Invalid JSON", foreground="red")

    def _parse_aliases_from_json(self, json_path):
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                content = re.sub(r"//.*", "", f.read())
                data = json.loads(content)
            ti_config = data.get('TestInterfaceConfiguration')
            if not ti_config:
                return []
            group = next(iter(ti_config.values()), {})
            aliases = set()
            for hw_target, details in group.items():
                io_configs = details.get('IOConfigurations', [])
                for item in io_configs:
                    alias = item.get('Alias')
                    if alias:
                        aliases.add(alias)
            return sorted(aliases)
        except Exception as e:
            self._log_message(f"Failed to parse aliases from JSON: {e}", is_error=True)
            return []

    def _parse_voltage_rail_aliases_from_json(self, json_path):
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                content = re.sub(r"//.*", "", f.read())
                data = json.loads(content)
            ti_config = data.get('TestInterfaceConfiguration')
            if not ti_config:
                return []
            group = next(iter(ti_config.values()), {})
            aliases = set()
            for hw_target, details in group.items():
                vr_configs = details.get('VoltageRailConfigurations', [])
                for item in vr_configs:
                    alias = item.get('Alias')
                    if alias:
                        aliases.add(alias)
            return sorted(aliases)
        except Exception as e:
            self._log_message(f"Failed to parse voltage aliases from JSON: {e}", is_error=True)
            return []

    def _parse_fan_aliases_from_json(self, json_path):
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                content = re.sub(r"//.*", "", f.read())
                data = json.loads(content)
            ti_config = data.get('TestInterfaceConfiguration')
            if not ti_config:
                return []
            group = next(iter(ti_config.values()), {})
            aliases = set()
            for hw_target, details in group.items():
                fan_configs = details.get('FanConfigurations', [])
                for item in fan_configs:
                    alias = item.get('Alias')
                    if alias:
                        aliases.add(alias)
            return sorted(aliases)
        except Exception as e:
            self._log_message(f"Failed to parse fan aliases from JSON: {e}", is_error=True)
            return []

    def _parse_external_alarm_aliases_from_json(self, json_path):
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                content = re.sub(r"//.*", "", f.read())
                data = json.loads(content)
            ti_config = data.get('TestInterfaceConfiguration')
            if not ti_config:
                return []
            group = next(iter(ti_config.values()), {})
            aliases = set()
            for hw_target, details in group.items():
                alarm_configs = details.get('ExternalAlarmConfigurations', [])
                for item in alarm_configs:
                    alias = item.get('Alias')
                    if alias:
                        aliases.add(alias)
            return sorted(aliases)
        except Exception as e:
            self._log_message(f"Failed to parse external alarm aliases from JSON: {e}", is_error=True)
            return []

    def _parse_uart_aliases_from_json(self, json_path):
        """从 JSON 文件中解析 UART 配置的别名列表"""
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                content = re.sub(r"//.*", "", f.read())
                data = json.loads(content)
            ti_config = data.get('TestInterfaceConfiguration')
            if not ti_config:
                return []
            group = next(iter(ti_config.values()), {})
            aliases = set()
            for hw_target, details in group.items():
                uart_configs = details.get('UartConfigurations', [])
                for item in uart_configs:
                    alias = item.get('Alias')
                    if alias:
                        aliases.add(alias)
            return sorted(aliases)
        except Exception as e:
            self._log_message(f"Failed to parse UART aliases from JSON: {e}", is_error=True)
            return []

    def _browse_cfg(self):
        filename = filedialog.askopenfilename(title="Select Configuration File")
        if filename:
            self.cfg_file_var.set(filename)

    # ------------------ Set Profile (JSON) ------------------
    def _send_set_profile(self):
        self.set_profile_btn.config(state=tk.DISABLED)
        self.output_text.delete(1.0, tk.END)
        self._log_message("=== Sending SetProfile from JSON ===")
        server = self.get_server()
        if not server:
            self._log_message("No server selected", is_error=True)
            self.set_profile_btn.config(state=tk.NORMAL)
            return
        device_id = self.device_id_entry.get().strip()
        try:
            dut_pos = int(self.dut_pos_entry.get().strip())
        except ValueError:
            self._log_message("Invalid DUT position", is_error=True)
            self.set_profile_btn.config(state=tk.NORMAL)
            return
        json_path = self.profile_file_var.get().strip()
        if not json_path:
            self._log_message("Please select a JSON file", is_error=True)
            self.set_profile_btn.config(state=tk.NORMAL)
            return
        if not os.path.exists(json_path):
            self._log_message(f"File not found: {json_path}", is_error=True)
            self.set_profile_btn.config(state=tk.NORMAL)
            return
        hw_filter = self.profile_filter_combo.get().strip()
        threading.Thread(target=self._grpc_set_profile_json,
                         args=(server, device_id, dut_pos, json_path, hw_filter),
                         daemon=True).start()

    def _grpc_set_profile_json(self, server, device_id, dut_pos, json_path, hw_filter):
        try:
            success, msg = ConfigurationService.set_profile_from_json(
                server, device_id, dut_pos, json_path, hw_filter, timeout=10)
            self.frame.after(0, self._on_set_profile_done, success, msg, json_path)
        except Exception as e:
            self.frame.after(0, self._on_set_profile_done, False, f"Unexpected error: {e}", None)

    def _on_set_profile_done(self, success, msg, json_path):
        self.set_profile_btn.config(state=tk.NORMAL)
        self._log_message("=== Response ===")
        if success:
            self._log_message(f"Success: {msg}")
            if json_path:
                # 更新 GPIO 别名
                gpio_aliases = self._parse_aliases_from_json(json_path)
                if gpio_aliases:
                    self.gpio_tab.update_alias_list(gpio_aliases)
                    self._log_message(f"Updated GPIO aliases: {', '.join(gpio_aliases)}")
                else:
                    self._log_message("No IOConfigurations aliases found in JSON.", is_error=False)
                # 更新电压轨别名
                volt_aliases = self._parse_voltage_rail_aliases_from_json(json_path)
                if volt_aliases:
                    self.measure_voltage_tab.update_alias_list(volt_aliases)
                    self._log_message(f"Updated Voltage Rail aliases: {', '.join(volt_aliases)}")
                else:
                    self._log_message("No VoltageRailConfigurations aliases found in JSON.", is_error=False)
                # 更新风扇别名
                fan_aliases = self._parse_fan_aliases_from_json(json_path)
                if fan_aliases:
                    self.fan_control_tab.update_alias_list(fan_aliases)
                    self._log_message(f"Updated Fan aliases: {', '.join(fan_aliases)}")
                else:
                    self._log_message("No FanConfigurations aliases found in JSON.", is_error=False)
                # 更新外部告警别名
                ext_alarm_aliases = self._parse_external_alarm_aliases_from_json(json_path)
                if ext_alarm_aliases:
                    self.ext_alarm_tab.update_alias_list(ext_alarm_aliases)
                    self._log_message(f"Updated External Alarm aliases: {', '.join(ext_alarm_aliases)}")
                else:
                    self._log_message("No ExternalAlarmConfigurations aliases found in JSON.", is_error=False)
                # 更新 UART 别名
                uart_aliases = self._parse_uart_aliases_from_json(json_path)
                if uart_aliases:
                    if self.uart_tab:
                        self.uart_tab.update_alias_list(uart_aliases)
                        self._log_message(f"Updated UART aliases: {', '.join(uart_aliases)}")
                    else:
                        self._log_message("UART aliases parsed but no uart_tab available", is_error=False)
                else:
                    self._log_message("No UartConfigurations aliases found in JSON.", is_error=False)
        else:
            self._log_message(f"Failed: {msg}", is_error=True)

    # ------------------ Load Configuration File ------------------
    def _send_load_cfg(self):
        self.load_cfg_btn.config(state=tk.DISABLED)
        self.output_text.delete(1.0, tk.END)
        self._log_message("=== Sending LoadConfigFile Request ===")
        server = self.get_server()
        if not server:
            self._log_message("No server selected", is_error=True)
            self.load_cfg_btn.config(state=tk.NORMAL)
            return
        device_id = self.device_id_entry.get().strip()
        try:
            dut_pos = int(self.dut_pos_entry.get().strip())
        except ValueError:
            self._log_message("Invalid DUT position", is_error=True)
            self.load_cfg_btn.config(state=tk.NORMAL)
            return
        file_path = self.cfg_file_var.get().strip()
        if not file_path:
            self._log_message("Please select a file", is_error=True)
            self.load_cfg_btn.config(state=tk.NORMAL)
            return
        try:
            with open(file_path, 'rb') as f:
                data = f.read()
        except Exception as e:
            self._log_message(f"Failed to read file: {e}", is_error=True)
            self.load_cfg_btn.config(state=tk.NORMAL)
            return
        filename = os.path.basename(file_path)
        threading.Thread(target=self._grpc_load_cfg,
                         args=(server, device_id, dut_pos, filename, data),
                         daemon=True).start()

    def _grpc_load_cfg(self, server, device_id, dut_pos, filename, data):
        try:
            success, msg = ConfigurationService.load_configuration_file(server, device_id, dut_pos, filename, data, timeout=10)
            self.frame.after(0, self._on_load_cfg_done, success, msg)
        except Exception as e:
            self.frame.after(0, self._on_load_cfg_done, False, f"Unexpected error: {e}")

    def _on_load_cfg_done(self, success, msg):
        self.load_cfg_btn.config(state=tk.NORMAL)
        self._log_message("=== Response ===")
        if success:
            self._log_message(f"Success: {msg}")
        else:
            self._log_message(f"Failed: {msg}", is_error=True)

    # ------------------ 硬件信息操作 ------------------
    def _get_hw_info(self):
        server = self.get_server()
        if not server:
            self._log_status("No server selected", is_error=True)
            return
        device_id = self.device_id_entry.get().strip()
        try:
            dut_pos = int(self.dut_pos_entry.get().strip())
        except ValueError:
            self._log_status("Invalid DUT position", is_error=True)
            return
        self._set_hw_buttons_state(tk.DISABLED)
        self._log_status("Getting HW info...")
        threading.Thread(target=self._grpc_get_hw, args=(server, device_id, dut_pos), daemon=True).start()

    def _grpc_get_hw(self, server, device_id, dut_pos):
        try:
            success, hw_list, msg = ConfigurationService.get_hw_infos(server, device_id, dut_pos, "", timeout=10)
            self.frame.after(0, self._on_hw_received, success, hw_list, msg)
        except Exception as e:
            self.frame.after(0, self._on_hw_received, False, [], f"Exception: {e}")

    def _on_hw_received(self, success, hw_list, msg):
        self._set_hw_buttons_state(tk.NORMAL)
        if not success:
            self._log_status(f"Get HW failed: {msg}", is_error=True)
            return
        for item in self.hw_tree.get_children():
            self.hw_tree.delete(item)
        for i, hw in enumerate(hw_list):
            tag = 'oddrow' if i % 2 == 0 else 'evenrow'
            self.hw_tree.insert("", tk.END, values=(
                hw.serial_number, hw.product_number, hw.product_rstate,
                hw.hw_name, hw.comment
            ), tags=(tag,))
        self._log_status(f"Loaded {len(hw_list)} hardware entries")

    def _save_selected_hw(self):
        selected = self.hw_tree.selection()
        if not selected:
            self._log_status("No item selected to save", is_error=True)
            return
        item = selected[0]
        values = self.hw_tree.item(item, "values")
        if not values:
            return
        serial, prod, rstate, hw_name, comment = values
        if not all([serial, prod, rstate, hw_name]):
            self._log_status("Missing required fields (Serial, Product, R-State, HW Name)", is_error=True)
            return
        server = self.get_server()
        if not server:
            self._log_status("No server selected", is_error=True)
            return
        device_id = self.device_id_entry.get().strip()
        try:
            dut_pos = int(self.dut_pos_entry.get().strip())
        except ValueError:
            self._log_status("Invalid DUT position", is_error=True)
            return
        self._set_hw_buttons_state(tk.DISABLED)
        self._log_status("Saving HW info...")
        threading.Thread(target=self._grpc_set_hw,
                         args=(server, device_id, dut_pos, serial, prod, rstate, hw_name, comment),
                         daemon=True).start()

    def _grpc_set_hw(self, server, device_id, dut_pos, serial, prod, rstate, hw_name, comment):
        try:
            success, msg = ConfigurationService.set_hw_info(
                server, device_id, dut_pos, serial, prod, rstate, hw_name, comment, timeout=10)
            self.frame.after(0, self._on_hw_saved, success, msg)
        except Exception as e:
            self.frame.after(0, self._on_hw_saved, False, f"Exception: {e}")

    def _on_hw_saved(self, success, msg):
        self._set_hw_buttons_state(tk.NORMAL)
        if success:
            self._log_status(f"HW info saved: {msg}")
            self._get_hw_info()
        else:
            self._log_status(f"Save failed: {msg}", is_error=True)

    def _erase_selected_hw(self):
        selected = self.hw_tree.selection()
        if not selected:
            self._log_status("No item selected to erase", is_error=True)
            return
        item = selected[0]
        values = self.hw_tree.item(item, "values")
        hw_name = values[3] if values else ""
        if not hw_name:
            self._log_status("Selected item has no HW Name", is_error=True)
            return
        if not messagebox.askyesno("Confirm Erase", f"Erase hardware '{hw_name}'?\nThis cannot be undone."):
            return
        server = self.get_server()
        if not server:
            self._log_status("No server selected", is_error=True)
            return
        device_id = self.device_id_entry.get().strip()
        try:
            dut_pos = int(self.dut_pos_entry.get().strip())
        except ValueError:
            self._log_status("Invalid DUT position", is_error=True)
            return
        self._set_hw_buttons_state(tk.DISABLED)
        self._log_status(f"Erasing HW '{hw_name}'...")
        threading.Thread(target=self._grpc_erase_hw, args=(server, device_id, dut_pos, hw_name), daemon=True).start()

    def _grpc_erase_hw(self, server, device_id, dut_pos, hw_name):
        try:
            success, msg = ConfigurationService.erase_hw_info(server, device_id, dut_pos, hw_name, timeout=10)
            self.frame.after(0, self._on_hw_erased, success, msg)
        except Exception as e:
            self.frame.after(0, self._on_hw_erased, False, f"Exception: {e}")

    def _on_hw_erased(self, success, msg):
        self._set_hw_buttons_state(tk.NORMAL)
        if success:
            self._log_status(f"HW erased: {msg}")
            self._get_hw_info()
        else:
            self._log_status(f"Erase failed: {msg}", is_error=True)

    def _add_hw_entry(self):
        current_count = len(self.hw_tree.get_children())
        tag = 'oddrow' if current_count % 2 == 0 else 'evenrow'
        self.hw_tree.insert("", tk.END, values=("", "", "", "", ""), tags=(tag,))
        self.hw_tree.yview_moveto(1.0)

    # ------------------ 软件信息操作 ------------------
    def _get_sw_info(self):
        server = self.get_server()
        if not server:
            self._log_status("No server selected", is_error=True)
            return
        device_id = self.device_id_entry.get().strip()
        try:
            dut_pos = int(self.dut_pos_entry.get().strip())
        except ValueError:
            self._log_status("Invalid DUT position", is_error=True)
            return
        self._set_sw_button_state(tk.DISABLED)
        self._log_status("Getting SW info...")
        threading.Thread(target=self._grpc_get_sw, args=(server, device_id, dut_pos), daemon=True).start()

    def _grpc_get_sw(self, server, device_id, dut_pos):
        try:
            success, sw_list, msg = GetSWInfos.get_sw_infos(server, device_id, dut_pos, timeout=10)
            self.frame.after(0, self._on_sw_received, success, sw_list, msg)
        except Exception as e:
            self.frame.after(0, self._on_sw_received, False, [], f"Exception: {e}")

    def _on_sw_received(self, success, sw_list, msg):
        self._set_sw_button_state(tk.NORMAL)
        if not success:
            self._log_status(f"Get SW failed: {msg}", is_error=True)
            return
        for item in self.sw_tree.get_children():
            self.sw_tree.delete(item)
        for i, sw in enumerate(sw_list):
            tag = 'oddrow' if i % 2 == 0 else 'evenrow'
            self.sw_tree.insert("", tk.END, values=(
                sw.product_number, sw.product_rstate, sw.sw_name, sw.comment
            ), tags=(tag,))
        self._log_status(f"Loaded {len(sw_list)} software entries")

    # ------------------ 刷新全部 ------------------
    def _refresh_all(self):
        self._get_hw_info()
        self._get_sw_info()