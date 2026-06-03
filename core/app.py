# core/app.py
import tkinter as tk
from tkinter import ttk, messagebox
import logging
import os
import sys

from core.config import SERVER_CONFIGS, get_resource_path
from core.rpc_registry import RPC_REGISTRY
from testbench.test_case_manager import TestCaseManager
from testbench.test_case_runner import TestCaseRunner
from testbench.ui_components import TestBenchUI

# Import all gRPC service tabs
from gui_tabs.configuration_tab import ConfigurationTab
from gui_tabs.gpio_tab import GPIOTab
from gui_tabs.external_alarm_tab import ExternalAlarmServiceTab
from gui_tabs.mode_select_tab import ModeSelectServiceTab
from gui_tabs.dut_connection_tab import DutConnectionServiceTab
from gui_tabs.asic_configure_tab import AsicConfigurationServiceTab
from gui_tabs.pmbus_tab import PMBusTab
from gui_tabs.measure_voltage_tab import MeasureVoltageTab
from gui_tabs.fan_control_tab import FanControlTab
from gui_tabs.pax_service_tab import PaxServiceTab
from gui_tabs.uart_tab import UartTab          # 新增 UART 选项卡


class MainApplication:
    def __init__(self, root):
        self.root = root
        self.root.title("gRPC Client Tools")
        self.root.geometry("1280x900")
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        self._create_top_bar()
        self.main_container = ttk.Frame(root)
        self.main_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # gRPC mode: notebook
        self.notebook = ttk.Notebook(self.main_container)
        self._init_grpc_tabs()

        # Test Bench mode container
        self.test_bench_frame = ttk.Frame(self.main_container)

        # Test Bench components
        self.testcase_manager = TestCaseManager()
        self.testcase_runner = TestCaseRunner(self.testcase_manager, self._update_testbench_status)
        self.testbench_ui = TestBenchUI(
            self.test_bench_frame,
            self.testcase_manager,
            self.testcase_runner,
            self.get_current_server,
            self._update_testbench_status,
            gpio_tab=self.gpio_tab,
            measure_voltage_tab=self.measure_voltage_tab,
            fan_control_tab=self.fan_control_tab,
            ext_alarm_tab=self.ext_alarm_tab,
            uart_tab=self.uart_tab  # 新增
        )
        self.testbench_ui.get_frame().pack(fill=tk.BOTH, expand=True)

        # Default to gRPC Service mode
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self._init_server_list()

    # ---------- Top Bar ----------
    def _create_top_bar(self):
        top_frame = ttk.Frame(self.root)
        top_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(top_frame, text="Mode:").pack(side=tk.LEFT, padx=5)
        self.mode_var = tk.StringVar(value="gRPC Service")
        self.mode_combo = ttk.Combobox(top_frame, textvariable=self.mode_var,
                                       values=["gRPC Service", "Test Bench"],
                                       state="readonly", width=15)
        self.mode_combo.pack(side=tk.LEFT, padx=5)
        self.mode_combo.bind("<<ComboboxSelected>>", self.on_mode_changed)

        ttk.Label(top_frame, text="Server:").pack(side=tk.LEFT, padx=5)
        self.server_var = tk.StringVar()
        self.server_combo = ttk.Combobox(top_frame, textvariable=self.server_var,
                                         width=30, state="readonly")
        self.server_combo.pack(side=tk.LEFT, padx=5)

        self.refresh_btn = ttk.Button(top_frame, text="Refresh", command=self.refresh_servers)
        self.refresh_btn.pack(side=tk.LEFT, padx=5)

        self.status_label = ttk.Label(top_frame, text="Ready", foreground="green")
        self.status_label.pack(side=tk.LEFT, padx=10)

        self.about_btn = ttk.Button(top_frame, text="About", command=self.show_about)
        self.about_btn.pack(side=tk.RIGHT, padx=5)

    # ---------- gRPC Tabs ----------
    def _init_grpc_tabs(self):
        # 创建所有选项卡实例
        self.gpio_tab = GPIOTab(self.notebook, self.get_current_server)
        self.measure_voltage_tab = MeasureVoltageTab(self.notebook, self.get_current_server)
        self.fan_control_tab = FanControlTab(self.notebook, self.get_current_server)
        self.ext_alarm_tab = ExternalAlarmServiceTab(self.notebook, self.get_current_server)
        self.uart_tab = UartTab(self.notebook, self.get_current_server)   # 新增

        # Configuration 选项卡依赖其他选项卡（包括 UART）
        self.config_tab = ConfigurationTab(
            self.notebook, self.get_current_server,
            self.gpio_tab, self.measure_voltage_tab,
            self.fan_control_tab, self.ext_alarm_tab
        )
        # 将 UART 选项卡引用注入 ConfigurationTab，以便其更新别名
        self.config_tab.set_uart_tab(self.uart_tab)

        self.mode_select_tab = ModeSelectServiceTab(self.notebook, self.get_current_server)
        self.dut_conn_tab = DutConnectionServiceTab(self.notebook, self.get_current_server)
        self.asic_tab = AsicConfigurationServiceTab(self.notebook, self.get_current_server)
        self.pmbus_tab = PMBusTab(self.notebook, self.get_current_server)
        self.pax_service_tab = PaxServiceTab(self.notebook, self.get_current_server)

        # 将选项卡插入 Notebook（顺序可调整）
        self.notebook.insert(0, self.config_tab.frame, text="Configuration")
        self.notebook.insert(1, self.gpio_tab.frame, text="GPIO")
        self.notebook.insert(2, self.measure_voltage_tab.frame, text="Measure Voltage")
        self.notebook.insert(3, self.fan_control_tab.frame, text="Fan Control")
        self.notebook.insert(4, self.ext_alarm_tab.frame, text="External Alarm")
        self.notebook.insert(5, self.mode_select_tab.frame, text="Mode Select")
        self.notebook.insert(6, self.dut_conn_tab.frame, text="DUT Connection")
        self.notebook.insert(7, self.asic_tab.frame, text="ASIC Config")
        self.notebook.insert(8, self.pmbus_tab.frame, text="PMBus")
        self.notebook.insert(9, self.pax_service_tab.frame, text="PAX Service")
        self.notebook.insert(10, self.uart_tab.frame, text="UART")    # 新增 UART 选项卡
        self.notebook.select(0)

    # ---------- Server Management ----------
    def _init_server_list(self):
        servers = []
        for name, ip_range, port in SERVER_CONFIGS:
            for suffix in ip_range:
                servers.append(f"{name}: 192.168.2.{suffix}:{port}")
        self.server_combo['values'] = servers
        if servers:
            self.server_var.set(servers[0])
        self.status_label.config(text=f"Loaded {len(servers)} server options", foreground="green")

    def refresh_servers(self):
        self._init_server_list()
        self.status_label.config(text="Server list refreshed", foreground="green")

    def get_current_server(self):
        selected = self.server_var.get()
        if selected and ": " in selected:
            return selected.split(": ", 1)[1]
        return selected

    # ---------- Mode Switching ----------
    def on_mode_changed(self, event=None):
        mode = self.mode_var.get()
        if mode == "gRPC Service":
            self.test_bench_frame.pack_forget()
            self.notebook.pack(fill=tk.BOTH, expand=True)
            self.status_label.config(text="Ready", foreground="green")
        else:
            self.notebook.pack_forget()
            self.test_bench_frame.pack(fill=tk.BOTH, expand=True)
            self._update_testbench_status("Ready", "green")

    def _update_testbench_status(self, text, color):
        self.status_label.config(text=text, foreground=color)
        if text in ("Run completed", "Aborted"):
            self.testbench_ui.on_run_finished()

    # ---------- About ----------
    def show_about(self):
        about_path = get_resource_path("about.txt")
        if os.path.exists(about_path):
            try:
                with open(about_path, 'r', encoding='utf-8') as f:
                    about_text = f.read()
            except Exception as e:
                about_text = f"Error reading about.txt:\n{e}"
        else:
            about_text = (
                "gRPC Client Tools\n\n"
                "Version: 2.0 (UART integrated)\n"
                "Updated: 2025-06-03\n\n"
                "A tool for gRPC service testing and test case management.\n"
                "Includes PSU command support via Ethernet/GPIB."
            )
        messagebox.showinfo("About", about_text)

    # ---------- Cleanup ----------
    def on_closing(self):
        self.testcase_manager.save_to_file()
        from core.log_setup import cleanup_log_terminal
        cleanup_log_terminal()
        self.root.destroy()