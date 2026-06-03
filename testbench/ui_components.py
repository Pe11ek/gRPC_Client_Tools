# testbench/ui_components.py
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import logging
import threading
import re
import json
import copy

from core.rpc_registry import RPC_REGISTRY, get_enum_options
from testbench.test_case_manager import TestCaseManager
from testbench.test_case_runner import TestCaseRunner


class TestBenchUI:
    def __init__(self, parent, manager: TestCaseManager, runner: TestCaseRunner,
                 get_server_callback, status_callback,
                 gpio_tab=None, measure_voltage_tab=None, fan_control_tab=None, ext_alarm_tab=None,
                 uart_tab=None):
        self.parent = parent
        self.manager = manager
        self.runner = runner
        self.get_server = get_server_callback
        self.status_callback = status_callback
        self.gpio_tab = gpio_tab
        self.measure_voltage_tab = measure_voltage_tab
        self.fan_control_tab = fan_control_tab
        self.ext_alarm_tab = ext_alarm_tab
        self.uart_tab = uart_tab

        self.runner.set_server_getter(self.get_server)

        self.frame = ttk.Frame(parent)
        self._create_widgets()
        self._bind_events()
        self._build_rpc_tree()

        self._refresh_testcase_listbox()

        self.drag_start_item = None
        self.copied_step = None   # 存储复制的步骤

    # ---------- Dynamic options helper ----------
    def _get_dynamic_options(self, param: str, service: str):
        if param == "alias":
            if service == "GPIO" and self.gpio_tab and hasattr(self.gpio_tab, 'get_alias_list'):
                return self.gpio_tab.get_alias_list()
            elif service == "MeasureVoltage" and self.measure_voltage_tab and hasattr(self.measure_voltage_tab, 'get_alias_list'):
                return self.measure_voltage_tab.get_alias_list()
            elif service == "FanControl" and self.fan_control_tab and hasattr(self.fan_control_tab, 'get_alias_list'):
                return self.fan_control_tab.get_alias_list()
            elif service == "ExternalAlarm" and self.ext_alarm_tab and hasattr(self.ext_alarm_tab, 'get_alias_list'):
                return self.ext_alarm_tab.get_alias_list()
            elif service == "Uart" and self.uart_tab and hasattr(self.uart_tab, 'get_alias_list'):
                return self.uart_tab.get_alias_list()
        return None

    # ---------- UI Construction ----------
    def _create_widgets(self):
        paned = ttk.PanedWindow(self.frame, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        # Left: Action Library
        left_frame = ttk.Frame(paned)
        paned.add(left_frame, weight=1)
        ttk.Label(left_frame, text="Action Library", font=('Segoe UI', 10, 'bold')).pack(anchor=tk.W, padx=5, pady=2)
        self.rpc_tree = ttk.Treeview(left_frame, selectmode='browse', height=20)
        self.rpc_tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Middle: Test Cases list + buttons
        middle_frame = ttk.Frame(paned)
        paned.add(middle_frame, weight=1)
        ttk.Label(middle_frame, text="Test Cases", font=('Segoe UI', 10, 'bold')).pack(anchor=tk.W, padx=5, pady=2)
        self.testcase_listbox = tk.Listbox(middle_frame, selectmode=tk.EXTENDED, height=20)
        self.testcase_listbox.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Context menu for test case list
        self.testcase_menu = tk.Menu(self.testcase_listbox, tearoff=0)
        self.testcase_menu.add_command(label="New", command=self._new_testcase)
        self.testcase_menu.add_command(label="Rename", command=self._rename_testcase)
        self.testcase_menu.add_command(label="Delete", command=self._delete_testcase)
        self.testcase_menu.add_command(label="Export", command=self._export_testcase)
        self.testcase_menu.add_command(label="Import", command=self._import_testcase)

        # Buttons area
        btn_frame = ttk.Frame(middle_frame)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)
        btn_width = 12
        self.run_btn = ttk.Button(btn_frame, text="Run Test Case", width=btn_width, command=self._run_selected_testcase)
        self.run_btn.pack(side=tk.LEFT, padx=3)
        self.repeat_btn = ttk.Button(btn_frame, text="Repeat", width=btn_width, command=self._repeat_testcase)
        self.repeat_btn.pack(side=tk.LEFT, padx=3)
        self.abort_btn = ttk.Button(btn_frame, text="Abort", width=btn_width, command=self._abort_test)
        self.abort_btn.pack(side=tk.LEFT, padx=3)
        self.abort_btn.config(state=tk.DISABLED)

        # Right: Test Steps
        right_frame = ttk.Frame(paned)
        paned.add(right_frame, weight=2)
        ttk.Label(right_frame, text="Test Steps (executed in order)", font=('Segoe UI', 10, 'bold')).pack(anchor=tk.W, padx=5, pady=2)

        # Steps tree + scrollbars
        tree_frame = ttk.Frame(right_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        vscroll = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL)
        hscroll = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
        self.steps_tree = ttk.Treeview(tree_frame, columns=("step", "params"), show="tree headings",
                                       yscrollcommand=vscroll.set, xscrollcommand=hscroll.set)
        self.steps_tree.heading("#0", text="", anchor=tk.W)
        self.steps_tree.heading("step", text="Step")
        self.steps_tree.heading("params", text="Parameters")
        self.steps_tree.column("#0", width=0, stretch=False)
        self.steps_tree.column("step", width=250, minwidth=150)
        self.steps_tree.column("params", width=500, minwidth=300)
        vscroll.config(command=self.steps_tree.yview)
        hscroll.config(command=self.steps_tree.xview)
        vscroll.pack(side=tk.RIGHT, fill=tk.Y)
        hscroll.pack(side=tk.BOTTOM, fill=tk.X)
        self.steps_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Step action buttons
        step_btn_frame = ttk.Frame(right_frame)
        step_btn_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Button(step_btn_frame, text="Move Up", width=10, command=self._move_step_up).pack(side=tk.LEFT, padx=2)
        ttk.Button(step_btn_frame, text="Move Down", width=10, command=self._move_step_down).pack(side=tk.LEFT, padx=2)
        ttk.Button(step_btn_frame, text="Clear Steps", width=10, command=self._clear_steps).pack(side=tk.LEFT, padx=2)
        ttk.Button(step_btn_frame, text="Execute Step", width=10, command=self._execute_selected_step).pack(side=tk.LEFT, padx=2)

        # Right-click menu for steps
        self.step_menu = tk.Menu(self.steps_tree, tearoff=0)
        self.step_menu.add_command(label="Edit", command=self._edit_selected_step)
        self.step_menu.add_command(label="Delete", command=self._delete_selected_step)
        self.step_menu.add_separator()
        self.step_menu.add_command(label="Copy", command=self._copy_selected_step)
        self.step_menu.add_command(label="Paste", command=self._paste_step)

        # Status label
        self.status_label = ttk.Label(right_frame, text="Ready", foreground="green")
        self.status_label.pack(fill=tk.X, padx=5, pady=2)

    def _bind_events(self):
        self.rpc_tree.bind("<Double-1>", self._on_rpc_double_click)
        self.testcase_listbox.bind('<<ListboxSelect>>', self._on_testcase_selected)
        self.testcase_listbox.bind("<Button-3>", self._show_testcase_menu)
        self.steps_tree.bind("<Button-1>", self._on_step_press)
        self.steps_tree.bind("<B1-Motion>", self._on_step_drag)
        self.steps_tree.bind("<Button-3>", self._show_step_menu)
        self.steps_tree.bind("<Double-1>", lambda e: self._edit_selected_step())

    # ---------- Left RPC Tree ----------
    def _build_rpc_tree(self):
        for item in self.rpc_tree.get_children():
            self.rpc_tree.delete(item)

        grpc_node = self.rpc_tree.insert("", tk.END, text="gRPC Services", open=True)
        for service, rpcs in RPC_REGISTRY.items():
            if service in ("System", "Telnet", "Internal"):
                continue
            svr_node = self.rpc_tree.insert(grpc_node, tk.END, text=service, open=False)
            for rpc in rpcs.keys():
                self.rpc_tree.insert(svr_node, tk.END, text=rpc)

        system_node = self.rpc_tree.insert("", tk.END, text="System", open=True)
        if "System" in RPC_REGISTRY:
            for rpc in RPC_REGISTRY["System"].keys():
                self.rpc_tree.insert(system_node, tk.END, text=rpc)

        instr_node = self.rpc_tree.insert("", tk.END, text="Instruments", open=True)
        self.rpc_tree.insert(instr_node, tk.END, text="PSU")

        telnet_node = self.rpc_tree.insert("", tk.END, text="Telnet", open=True)
        if "Telnet" in RPC_REGISTRY:
            for rpc in RPC_REGISTRY["Telnet"].keys():
                self.rpc_tree.insert(telnet_node, tk.END, text=rpc)

    def _on_rpc_double_click(self, event):
        sel = self.rpc_tree.selection()
        if not sel:
            return
        item = sel[0]
        parent = self.rpc_tree.parent(item)
        if not parent:
            return

        parent_text = self.rpc_tree.item(parent, "text")
        item_text = self.rpc_tree.item(item, "text")

        if parent_text == "Instruments" and item_text == "PSU":
            self._add_psu_step()
            return
        if parent_text == "System" and item_text == "Delay":
            self._add_delay_step()
            return
        if parent_text == "Telnet" and item_text == "ExecuteCommand":
            self._add_telnet_step()
            return

        service = parent_text
        rpc = item_text
        self._add_grpc_step(service, rpc)

    # ---------- Step insertion ----------
    def _insert_step_into_current(self, step):
        if self.manager.current_testcase is None:
            messagebox.showinfo("Info", "Please select or create a test case first")
            return False

        steps = self.manager.get_steps(self.manager.current_testcase)
        selected = self.steps_tree.selection()
        if selected:
            idx = self.steps_tree.index(selected[0])
            insert_pos = idx + 1
        else:
            insert_pos = len(steps)

        success = self.manager.add_step(self.manager.current_testcase, step, insert_pos)
        if success:
            self._refresh_steps_tree()
            new_children = self.steps_tree.get_children()
            if insert_pos < len(new_children):
                self.steps_tree.selection_set(new_children[insert_pos])
                self.steps_tree.see(new_children[insert_pos])
            self._update_status(f"Added step '{step.get('name', '')}'", "green")
            return True
        return False

    def _add_grpc_step(self, service, rpc):
        rpc_info = RPC_REGISTRY.get(service, {}).get(rpc)
        if not rpc_info:
            messagebox.showerror("Error", f"RPC {service}.{rpc} not found")
            return

        default_name = f"{service}.{rpc}"
        name = simpledialog.askstring("Step Name", "Enter step name:", initialvalue=default_name)
        if name is None:
            return
        name = name.strip() or default_name

        params = self._edit_parameters_dialog(service, rpc, rpc_info["defaults"].copy())
        if params is None:
            return

        step = {
            "name": name,
            "service": service,
            "rpc": rpc,
            "params": params,
            "delay_ms": 0
        }
        self._insert_step_into_current(step)

    def _add_delay_step(self):
        if self.manager.current_testcase is None:
            messagebox.showinfo("Info", "Please select or create a test case first")
            return
        name = simpledialog.askstring("Step Name", "Enter delay step name:", initialvalue="Delay")
        if name is None:
            return
        name = name.strip() or "Delay"

        params = self._edit_parameters_dialog("System", "Delay", {"delay_ms": 500})
        if params is None:
            return

        step = {
            "name": name,
            "service": "System",
            "rpc": "Delay",
            "params": params,
            "delay_ms": 0
        }
        self._insert_step_into_current(step)

    def _add_psu_step(self):
        if self.manager.current_testcase is None:
            messagebox.showinfo("Info", "Please select or create a test case first")
            return

        name = simpledialog.askstring("Step Name", "Enter PSU step name:", initialvalue="PSU Command")
        if name is None:
            return
        name = name.strip() or "PSU Command"

        params = self._psu_config_dialog()
        if params is None:
            return

        step = {
            "name": name,
            "service": "Internal",
            "rpc": "PSUCommand",
            "params": params,
            "delay_ms": 0
        }
        self._insert_step_into_current(step)

    def _add_telnet_step(self):
        if self.manager.current_testcase is None:
            messagebox.showinfo("Info", "Please select or create a test case first")
            return

        default_name = "Telnet.ExecuteCommand"
        name = simpledialog.askstring("Step Name", "Enter step name:", initialvalue=default_name)
        if name is None:
            return
        name = name.strip() or default_name

        rpc_info = RPC_REGISTRY.get("Telnet", {}).get("ExecuteCommand", {})
        params = self._edit_parameters_dialog("Telnet", "ExecuteCommand", rpc_info.get("defaults", {}).copy())
        if params is None:
            return

        step = {
            "name": name,
            "service": "Telnet",
            "rpc": "ExecuteCommand",
            "params": params,
            "delay_ms": 0
        }
        self._insert_step_into_current(step)

    def _psu_config_dialog(self, current_params=None):
        dialog = tk.Toplevel(self.frame)
        dialog.title("Configure PSU")
        dialog.transient(self.frame)
        dialog.grab_set()
        dialog.geometry("750x500")
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (dialog.winfo_width() // 2)
        y = (dialog.winfo_screenheight() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f"+{x}+{y}")

        dialog.columnconfigure(0, weight=0)
        dialog.columnconfigure(1, weight=1)

        ttk.Label(dialog, text="Connection Type:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        radio_frame = ttk.Frame(dialog)
        radio_frame.grid(row=0, column=1, sticky=tk.W, padx=5, pady=2)
        conn_type = tk.StringVar(value="ethernet")
        ttk.Radiobutton(radio_frame, text="Ethernet", variable=conn_type, value="ethernet").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(radio_frame, text="GPIB", variable=conn_type, value="gpib").pack(side=tk.LEFT, padx=5)

        ttk.Label(dialog, text="Address:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        addr_entry = ttk.Entry(dialog, width=30)
        addr_entry.grid(row=1, column=1, sticky=tk.W, padx=5)

        port_label = ttk.Label(dialog, text="Port:")
        port_label.grid(row=2, column=0, sticky=tk.W, padx=5, pady=2)
        port_entry = ttk.Entry(dialog, width=10)
        port_entry.grid(row=2, column=1, sticky=tk.W, padx=5)

        def update_port_visibility(*args):
            if conn_type.get() == "ethernet":
                port_label.grid()
                port_entry.grid()
            else:
                port_label.grid_remove()
                port_entry.grid_remove()
        conn_type.trace_add('write', update_port_visibility)
        update_port_visibility()

        ttk.Label(dialog, text="SCPI Command:").grid(row=3, column=0, sticky=tk.NW, padx=5, pady=2)
        cmd_text = tk.Text(dialog, height=8, width=60)
        cmd_text.grid(row=3, column=1, sticky=tk.W, padx=5, pady=2)

        ttk.Label(dialog, text="Expected Response (optional):").grid(row=4, column=0, sticky=tk.W, padx=5, pady=2)
        expected_entry = ttk.Entry(dialog, width=60)
        expected_entry.grid(row=4, column=1, sticky=tk.W, padx=5)

        if current_params:
            conn_type.set(current_params.get('type', 'ethernet'))
            addr_entry.insert(0, current_params.get('address', ''))
            if 'port' in current_params:
                port_entry.insert(0, str(current_params.get('port', 5025)))
            cmd_text.insert(1.0, current_params.get('command', ''))
            expected_entry.insert(0, current_params.get('expected', ''))
        else:
            addr_entry.insert(0, "192.168.2.61")
            port_entry.insert(0, "5025")
            cmd_text.insert(1.0, "*IDN?")

        result = {}

        def on_ok():
            cmd = cmd_text.get("1.0", tk.END).strip()
            if not cmd:
                messagebox.showerror("Error", "SCPI command is required")
                return
            conn = conn_type.get()
            addr = addr_entry.get().strip()
            if not addr:
                messagebox.showerror("Error", "Address is required")
                return
            port = None
            if conn == "ethernet":
                try:
                    port = int(port_entry.get().strip())
                except:
                    port = 5025
            result['type'] = conn
            result['address'] = addr
            if port is not None:
                result['port'] = port
            result['command'] = cmd
            result['expected'] = expected_entry.get().strip()
            dialog.destroy()

        btn_frame = ttk.Frame(dialog)
        btn_frame.grid(row=5, column=0, columnspan=2, pady=10)
        ttk.Button(btn_frame, text="OK", command=on_ok).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Cancel", command=dialog.destroy).pack(side=tk.LEFT, padx=5)

        dialog.wait_window()
        return result if result else None

    # ---------- Parameter edit dialog ----------
    def _edit_parameters_dialog(self, service, rpc, current_params):
        import re, json
        dialog = tk.Toplevel(self.frame)
        dialog.title(f"Edit Parameters - {service}.{rpc}")
        dialog.transient(self.frame)
        dialog.grab_set()

        rpc_info = RPC_REGISTRY.get(service, {}).get(rpc, {})
        param_types = rpc_info.get("params", {})

        entries = {}
        row = 0
        param_rows = sum(1 for p in param_types if p not in ["json_file_path", "file_path"])
        file_rows = sum(1 for p in ["json_file_path", "file_path"] if p in param_types)
        total_rows = param_rows + file_rows + 1
        height = 120 + total_rows * 38
        width = 850
        dialog.geometry(f"{width}x{height}")
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (dialog.winfo_screenheight() // 2) - (height // 2)
        dialog.geometry(f"+{x}+{y}")

        dialog.columnconfigure(0, weight=0)
        dialog.columnconfigure(1, weight=1)

        is_profile_step = (service == "Configuration" and rpc == "SetProfile")
        hw_target_filter_entry = None
        hw_target_filter_row = None
        hw_target_filter_var = [None]

        def parse_hw_targets_from_json(file_path):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = re.sub(r"//.*", "", f.read())
                    data = json.loads(content)
                ti_config = data.get('TestInterfaceConfiguration')
                if not ti_config:
                    return []
                group = next(iter(ti_config.values()), None)
                if not isinstance(group, dict):
                    return []
                return sorted(set(group.keys()))
            except Exception as e:
                logging.error(f"Failed to parse JSON for hw_targets: {e}")
                return []

        # Create regular parameters
        for param, ptype in param_types.items():
            if param in ["json_file_path", "file_path"]:
                continue
            ttk.Label(dialog, text=f"{param} ({ptype}):").grid(row=row, column=0, sticky=tk.W, padx=5, pady=3)

            options = self._get_dynamic_options(param, service)
            if options is None:
                options = get_enum_options(param, service)

            current_val = str(current_params.get(param, ""))

            if options is not None:
                var = tk.StringVar()
                var.set(current_val if current_val in options else (options[0] if options else ""))
                combo = ttk.Combobox(dialog, textvariable=var, values=options, state="readonly", width=50)
                combo.grid(row=row, column=1, sticky=tk.W+tk.E, padx=5, pady=3)
                entries[param] = var
            else:
                var = tk.StringVar(value=current_val)
                entry = ttk.Entry(dialog, textvariable=var, width=50)
                entry.grid(row=row, column=1, sticky=tk.W+tk.E, padx=5, pady=3)
                entries[param] = var
                if is_profile_step and param == "hw_target_filter":
                    hw_target_filter_entry = entry
                    hw_target_filter_row = row
                    hw_target_filter_var[0] = var
            row += 1

        # Create file parameters
        for param in ["json_file_path", "file_path"]:
            if param not in param_types:
                continue
            ttk.Label(dialog, text=f"{param} (str):").grid(row=row, column=0, sticky=tk.W, padx=5, pady=3)
            var = tk.StringVar(value=str(current_params.get(param, "")))
            frame = ttk.Frame(dialog)
            frame.grid(row=row, column=1, sticky=tk.W+tk.E, padx=5, pady=3)
            frame.columnconfigure(0, weight=1)
            entry = ttk.Entry(frame, textvariable=var, width=50)
            entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

            def on_browse(p=param):
                filename = filedialog.askopenfilename(
                    title="Select JSON Configuration File",
                    filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
                )
                if filename:
                    entries[p].set(filename)
                    if is_profile_step and p == "json_file_path":
                        targets = parse_hw_targets_from_json(filename)
                        if targets:
                            current_widgets = dialog.grid_slaves(row=hw_target_filter_row, column=1)
                            if current_widgets:
                                widget = current_widgets[0]
                                if isinstance(widget, ttk.Combobox):
                                    widget['values'] = targets
                                    if hw_target_filter_var[0] and hw_target_filter_var[0].get() not in targets:
                                        hw_target_filter_var[0].set("")
                                else:
                                    combo_var = tk.StringVar()
                                    if hw_target_filter_var[0] and hw_target_filter_var[0].get() in targets:
                                        combo_var.set(hw_target_filter_var[0].get())
                                    combo = ttk.Combobox(dialog, textvariable=combo_var, values=targets,
                                                         state="readonly", width=50)
                                    combo.grid(row=hw_target_filter_row, column=1, sticky=tk.W+tk.E, padx=5, pady=3)
                                    widget.grid_forget()
                                    entries["hw_target_filter"] = combo_var
                                    hw_target_filter_var[0] = combo_var
                            else:
                                combo_var = tk.StringVar()
                                combo = ttk.Combobox(dialog, textvariable=combo_var, values=targets,
                                                     state="readonly", width=50)
                                combo.grid(row=hw_target_filter_row, column=1, sticky=tk.W+tk.E, padx=5, pady=3)
                                entries["hw_target_filter"] = combo_var
                                hw_target_filter_var[0] = combo_var
                        else:
                            if hw_target_filter_entry:
                                hw_target_filter_entry.config(state=tk.NORMAL)
                            else:
                                current_widgets = dialog.grid_slaves(row=hw_target_filter_row, column=1)
                                if current_widgets and isinstance(current_widgets[0], ttk.Combobox):
                                    current_widgets[0]['values'] = []
                                    hw_target_filter_var[0].set("")

            btn = ttk.Button(frame, text="Browse...", command=on_browse)
            btn.pack(side=tk.LEFT, padx=5)
            entries[param] = var
            row += 1

        result = [None]

        def on_ok():
            res = {}
            for param, var in entries.items():
                val = var.get().strip()
                ptype = param_types.get(param, "str")
                try:
                    if param in ["device_address", "address"] and ptype == "int":
                        if val.startswith('0x') or val.startswith('0X'):
                            val = int(val, 16)
                        else:
                            val = int(val)
                    elif ptype == "int":
                        val = int(val)
                    elif ptype == "float":
                        val = float(val)
                    elif ptype == "bool":
                        val = val.lower() in ("true", "1", "yes")
                    elif ptype == "bytes":
                        continue
                except Exception as e:
                    messagebox.showerror("Invalid Input", f"{param}: {str(e)}")
                    return
                res[param] = val
            result[0] = res
            dialog.destroy()

        btn_frame = ttk.Frame(dialog)
        btn_frame.grid(row=row, column=0, columnspan=2, pady=10)
        ttk.Button(btn_frame, text="OK", command=on_ok).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Cancel", command=dialog.destroy).pack(side=tk.LEFT, padx=5)

        dialog.wait_window()
        return result[0]

    # ---------- Test Case List Operations ----------
    def _refresh_testcase_listbox(self):
        self.testcase_listbox.delete(0, tk.END)
        for name in self.manager.get_testcase_names():
            self.testcase_listbox.insert(tk.END, name)
        if self.manager.current_testcase:
            for i in range(self.testcase_listbox.size()):
                if self.testcase_listbox.get(i) == self.manager.current_testcase:
                    self.testcase_listbox.selection_set(i)
                    self.testcase_listbox.see(i)
                    break

    def _on_testcase_selected(self, event):
        selected = self.testcase_listbox.curselection()
        if selected:
            name = self.testcase_listbox.get(selected[0])
            if name in self.manager.test_cases:
                self.manager.set_current(name)
                self._refresh_steps_tree()
                self._update_status(f"Loaded test case '{name}'", "green")
            else:
                self.testcase_listbox.selection_clear(selected)
                self.manager.set_current(None)
                self._refresh_steps_tree()
                self._update_status("Test case not found", "red")

    def _show_testcase_menu(self, event):
        item = self.testcase_listbox.nearest(event.y)
        if item >= 0:
            self.testcase_listbox.selection_clear(0, tk.END)
            self.testcase_listbox.selection_set(item)
        self.testcase_menu.post(event.x_root, event.y_root)

    def _new_testcase(self):
        name = simpledialog.askstring("New Test Case", "Enter test case name:")
        if name and self.manager.add_testcase(name):
            self._refresh_testcase_listbox()
            self._update_status(f"Test case '{name}' created", "green")
        elif name:
            messagebox.showerror("Error", "Test case already exists")

    def _rename_testcase(self):
        selected = self.testcase_listbox.curselection()
        if not selected:
            return
        old_name = self.testcase_listbox.get(selected[0])
        new_name = simpledialog.askstring("Rename", "New name:", initialvalue=old_name)
        if new_name and self.manager.rename_testcase(old_name, new_name):
            self._refresh_testcase_listbox()
            self._update_status(f"Renamed to '{new_name}'", "green")
        elif new_name:
            messagebox.showerror("Error", "Name already exists or invalid")

    def _delete_testcase(self):
        selected = self.testcase_listbox.curselection()
        if not selected:
            return
        name = self.testcase_listbox.get(selected[0])
        if messagebox.askyesno("Delete", f"Delete test case '{name}'?"):
            self.manager.delete_testcase(name)
            self._refresh_testcase_listbox()
            self._refresh_steps_tree()
            self._update_status(f"Deleted '{name}'", "green")

    def _export_testcase(self):
        if not self.manager.current_testcase:
            messagebox.showinfo("Info", "No test case selected")
            return
        file_path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON files", "*.json")])
        if file_path:
            success, msg = self.manager.export_to_json(self.manager.current_testcase, file_path)
            if success:
                self._update_status(f"Exported to {file_path}", "green")
                messagebox.showinfo("Success", msg)
            else:
                messagebox.showerror("Error", msg)

    def _import_testcase(self):
        file_path = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
        if file_path:
            success, name_or_error = self.manager.import_from_json(file_path)
            if success:
                self._refresh_testcase_listbox()
                self._refresh_steps_tree()
                self._update_status(f"Imported test case '{name_or_error}'", "green")
                messagebox.showinfo("Success", f"Imported {len(self.manager.get_steps(name_or_error))} steps")
            else:
                messagebox.showerror("Error", f"Import failed: {name_or_error}")

    # ---------- Steps Tree Operations ----------
    def _refresh_steps_tree(self):
        for item in self.steps_tree.get_children():
            self.steps_tree.delete(item)
        if not self.manager.current_testcase:
            return
        steps = self.manager.get_steps(self.manager.current_testcase)
        for step in steps:
            step_name = step.get('name', f"{step['service']}.{step['rpc']}")
            display_text = f"{step_name} ({step['service']}.{step['rpc']})"
            params_str = str(step['params'])
            delay = step.get('delay_ms', 0)
            if delay > 0:
                params_str += f" (delay {delay}ms)"
            self.steps_tree.insert("", tk.END, values=(display_text, params_str))

    def _get_current_step_index(self):
        selected = self.steps_tree.selection()
        if selected:
            return self.steps_tree.index(selected[0])
        return None

    def _edit_selected_step(self):
        idx = self._get_current_step_index()
        if idx is None:
            return
        steps = self.manager.get_steps(self.manager.current_testcase)
        if idx >= len(steps):
            return
        step = steps[idx].copy()

        new_name = simpledialog.askstring("Step Name", "Edit step name:", initialvalue=step.get('name', ''))
        if new_name is not None:
            step['name'] = new_name.strip() or f"{step['service']}.{step['rpc']}"

        if step['service'] == 'Internal' and step['rpc'] == 'PSUCommand':
            new_params = self._psu_config_dialog(step['params'])
        elif step['service'] == 'System' and step['rpc'] == 'Delay':
            new_params = self._edit_parameters_dialog("System", "Delay", step["params"])
        else:
            new_params = self._edit_parameters_dialog(step["service"], step["rpc"], step["params"])

        if new_params is not None:
            step['params'] = new_params
            self.manager.update_step(self.manager.current_testcase, idx, step)
            self._refresh_steps_tree()
            self._update_status(f"Edited step '{step['name']}'", "green")

    def _delete_selected_step(self):
        idx = self._get_current_step_index()
        if idx is None:
            return
        if messagebox.askyesno("Delete Step", "Delete this step?"):
            self.manager.delete_step(self.manager.current_testcase, idx)
            self._refresh_steps_tree()
            self._update_status("Step deleted", "green")

    def _copy_selected_step(self):
        idx = self._get_current_step_index()
        if idx is None:
            self._update_status("No step selected to copy", "orange")
            return
        steps = self.manager.get_steps(self.manager.current_testcase)
        if idx >= len(steps):
            return
        self.copied_step = copy.deepcopy(steps[idx])
        step_name = self.copied_step.get('name', '')
        self._update_status(f"Copied step '{step_name}'", "green")

    def _paste_step(self):
        if self.copied_step is None:
            self._update_status("Nothing to paste", "orange")
            return
        if self.manager.current_testcase is None:
            messagebox.showinfo("Info", "Please select or create a test case first")
            return
        steps = self.manager.get_steps(self.manager.current_testcase)
        selected = self.steps_tree.selection()
        if selected:
            idx = self.steps_tree.index(selected[0])
            insert_pos = idx + 1
        else:
            insert_pos = len(steps)
        new_step = copy.deepcopy(self.copied_step)
        success = self.manager.add_step(self.manager.current_testcase, new_step, insert_pos)
        if success:
            self._refresh_steps_tree()
            new_children = self.steps_tree.get_children()
            if insert_pos < len(new_children):
                self.steps_tree.selection_set(new_children[insert_pos])
                self.steps_tree.see(new_children[insert_pos])
            self._update_status(f"Pasted step '{new_step.get('name', '')}'", "green")
        else:
            self._update_status("Failed to paste step", "red")

    def _move_step_up(self):
        idx = self._get_current_step_index()
        if idx is None or idx <= 0:
            return
        if self.manager.move_step(self.manager.current_testcase, idx, idx - 1):
            self._refresh_steps_tree()
            new_children = self.steps_tree.get_children()
            if idx - 1 < len(new_children):
                self.steps_tree.selection_set(new_children[idx - 1])
            self._update_status("Step moved up", "green")

    def _move_step_down(self):
        idx = self._get_current_step_index()
        if idx is None:
            return
        steps = self.manager.get_steps(self.manager.current_testcase)
        if idx >= len(steps) - 1:
            return
        if self.manager.move_step(self.manager.current_testcase, idx, idx + 1):
            self._refresh_steps_tree()
            new_children = self.steps_tree.get_children()
            if idx + 1 < len(new_children):
                self.steps_tree.selection_set(new_children[idx + 1])
            self._update_status("Step moved down", "green")

    def _clear_steps(self):
        if not self.manager.current_testcase:
            return
        if messagebox.askyesno("Clear Steps", f"Remove all steps from test case '{self.manager.current_testcase}'?"):
            self.manager.clear_steps(self.manager.current_testcase)
            self._refresh_steps_tree()
            self._update_status("Steps cleared", "green")

    def _execute_selected_step(self):
        idx = self._get_current_step_index()
        if idx is None:
            return
        steps = self.manager.get_steps(self.manager.current_testcase)
        if idx >= len(steps):
            return
        step = steps[idx]
        server = self.get_server()
        self._update_status(f"Executing '{step.get('name', '')}'...", "orange")
        from testbench.step_executor import execute_step
        success, msg = execute_step(step, server)
        if success:
            self._update_status(f"Executed: {msg}", "green")
        else:
            self._update_status(f"Failed: {msg}", "red")

    # ---------- Drag & Drop ----------
    def _on_step_press(self, event):
        self.drag_start_item = self.steps_tree.identify_row(event.y)
        if self.drag_start_item:
            self.steps_tree.selection_set(self.drag_start_item)

    def _on_step_drag(self, event):
        if not self.drag_start_item:
            return
        target_item = self.steps_tree.identify_row(event.y)
        if target_item and target_item != self.drag_start_item:
            src_idx = self.steps_tree.index(self.drag_start_item)
            dst_idx = self.steps_tree.index(target_item)
            if src_idx < dst_idx:
                dst_idx -= 1
            if self.manager.move_step(self.manager.current_testcase, src_idx, dst_idx):
                self._refresh_steps_tree()
                new_children = self.steps_tree.get_children()
                if dst_idx < len(new_children):
                    self.steps_tree.selection_set(new_children[dst_idx])
                    self.drag_start_item = new_children[dst_idx]

    def _show_step_menu(self, event):
        item = self.steps_tree.identify_row(event.y)
        if item:
            self.steps_tree.selection_set(item)
            self.step_menu.post(event.x_root, event.y_root)

    # ---------- Test Running ----------
    def _run_selected_testcase(self):
        if not self.manager.current_testcase:
            messagebox.showinfo("Info", "Please select a test case first")
            return
        steps = self.manager.get_steps(self.manager.current_testcase)
        if not steps:
            messagebox.showinfo("Info", "Test case has no steps")
            return
        self.run_btn.config(state=tk.DISABLED)
        self.repeat_btn.config(state=tk.DISABLED)
        self.abort_btn.config(state=tk.NORMAL)
        self.runner.run(self.manager.current_testcase)

    def _repeat_testcase(self):
        if not self.manager.current_testcase:
            messagebox.showinfo("Info", "Please select a test case first")
            return
        steps = self.manager.get_steps(self.manager.current_testcase)
        if not steps:
            messagebox.showinfo("Info", "Test case has no steps")
            return
        count = simpledialog.askinteger("Repeat Test Case", "How many times to repeat?", minvalue=1, maxvalue=100, initialvalue=1)
        if count is None:
            return
        self.run_btn.config(state=tk.DISABLED)
        self.repeat_btn.config(state=tk.DISABLED)
        self.abort_btn.config(state=tk.NORMAL)
        self.runner.run(self.manager.current_testcase, repeat=count)

    def _abort_test(self):
        self.runner.abort()
        self._update_status("Aborting...", "orange")

    def on_run_finished(self):
        self.run_btn.config(state=tk.NORMAL)
        self.repeat_btn.config(state=tk.NORMAL)
        self.abort_btn.config(state=tk.DISABLED)

    # ---------- Thread-safe status update ----------
    def _update_status(self, text, color):
        def _update():
            self.status_label.config(text=text, foreground=color)
            if self.status_callback:
                self.status_callback(text, color)
        try:
            if threading.current_thread() is threading.main_thread():
                _update()
            else:
                self.frame.after(0, _update)
        except:
            _update()

    def get_frame(self):
        return self.frame