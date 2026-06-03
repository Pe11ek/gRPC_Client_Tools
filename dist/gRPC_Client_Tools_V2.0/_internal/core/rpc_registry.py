# core/rpc_registry.py
import logging
import time
from Service import (
    ConfigurationService, GPIO, ExternalAlarm, ModeSelect,
    DutConnection, AsicConfigure, PMBus, MeasureVoltage, FanControl, PaxService
)
from PB2 import common_enums_pb2

# ========== 内部辅助函数 ==========
def _delay_step(delay_ms: int):
    """系统内置延时步骤"""
    logging.info(f"---> Delaying for {delay_ms} ms")
    time.sleep(delay_ms / 1000.0)
    logging.info("---> Delay finished")

# ========== RPC 注册表 ==========
RPC_REGISTRY = {
    "Configuration": {
        "SetProfile": {
            "func": ConfigurationService.set_profile_from_json,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "json_file_path": "str",
                "hw_target_filter": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "json_file_path": "",
                "hw_target_filter": ""
            }
        },
        "GetHWInfos": {
            "func": ConfigurationService.get_hw_infos,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "hw_name_mask": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "hw_name_mask": ""
            }
        },
        "SetHWInfo": {
            "func": ConfigurationService.set_hw_info,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "serial_number": "str",
                "product_number": "str",
                "product_rstate": "str",
                "hw_name": "str",
                "comment": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "serial_number": "",
                "product_number": "",
                "product_rstate": "",
                "hw_name": "",
                "comment": ""
            }
        },
        "EraseHWInfo": {
            "func": ConfigurationService.erase_hw_info,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "hw_name_to_erase": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "hw_name_to_erase": ""
            }
        },
        "LoadConfigurationFile": {
            "func": ConfigurationService.load_configuration_file,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "filename": "str",
                "file_data": "bytes"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "filename": "",
                "file_data": b""
            }
        }
    },
    "GPIO": {
        "SetOutput": {
            "func": GPIO.set_output,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "alias": "str",
                "state": "bool"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "alias": "GPIO_TDD_A_EN",
                "state": False
            }
        },
        "GetInput": {
            "func": GPIO.get_input,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "alias": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "alias": "GPIO_TDD_A_EN"
            }
        },
        "SetSafeDefaults": {
            "func": GPIO.set_safe_defaults,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1
            }
        }
    },
    "ExternalAlarm": {
        "SetAlarm": {
            "func": ExternalAlarm.external_alarm,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "alias": "str",
                "state": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "alias": "XALM0",
                "state": "off"
            }
        }
    },
    "ModeSelect": {
        "Select": {
            "func": ModeSelect.mode_select,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "boot_mode": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "boot_mode": "internal"
            }
        }
    },
    "DutConnection": {
        "DutConnected": {
            "func": DutConnection.dut_connection,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1
            }
        }
    },
    "ASICConfig": {
        "ApplyAsicConfigure": {
            "func": AsicConfigure.apply_asic_configure,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "target_type": "str",
                "file_path": "str",
                "device_address": "int"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "target_type": "jtag",
                "file_path": "",
                "device_address": 0x40
            }
        }
    },
    "PMBus": {
        "SetControlMode": {
            "func": PMBus.set_control_mode,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "mode": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "mode": "programming"
            }
        },
        "SetClockFrequency": {
            "func": PMBus.set_clock_frequency,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "clock": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "clock": "100khz"
            }
        },
        "LoadDcDcFirmware": {
            "func": PMBus.load_dcdc_firmware,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "file_type": "str",
                "target_type": "str",
                "file_path": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "file_type": "binary",
                "target_type": "ti_tps54d24",
                "file_path": ""
            }
        }
    },
    "MeasureVoltage": {
        "MeasureVoltage": {
            "func": MeasureVoltage.measure_voltage,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "alias": "str",
                "load_enabled": "bool"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "alias": "",
                "load_enabled": False
            }
        }
    },
    "FanControl": {
        "SetFanSpeed": {
            "func": FanControl.set_fan_speed,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "alias": "str",
                "speed": "int"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "alias": "",
                "speed": 50
            }
        },
        "ReadFanSpeed": {
            "func": FanControl.read_fan_speed,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "alias": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "alias": ""
            }
        },
        "ReadFanInfo": {
            "func": FanControl.read_fan_info,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1
            }
        }
    },
    "PAXService": {
        "PaxInitialize": {
            "func": PaxService.pax_initialize,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1
            }
        },
        "PaxMeasureVoltage": {
            "func": PaxService.pax_measure_voltage,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1
            }
        },
        "PaxMeasureSpecificVoltage": {
            "func": PaxService.pax_measure_specific_voltage,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "adc": "int"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "adc": 100
            }
        },
        "PaxMeasureTemperature": {
            "func": PaxService.pax_measure_temperature,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1
            }
        },
        "PaxSetDacRange": {
            "func": PaxService.pax_set_dac_range,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "range": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "range": "ldmos"
            }
        },
        "PaxSetGateVoltage": {
            "func": PaxService.pax_set_gate_voltage,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "transistor": "int",
                "voltage": "float"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "transistor": 1,
                "voltage": 0.0
            }
        },
        "SwitchSetDmm": {
            "func": PaxService.switch_set_dmm,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1
            }
        },
        "SwitchSetVdd": {
            "func": PaxService.switch_set_vdd,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "state": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "state": "off"
            }
        },
        "SwitchSetTemp": {
            "func": PaxService.switch_set_temp,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1
            }
        },
        "SwitchSetTdd": {
            "func": PaxService.switch_set_tdd,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "state": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "state": "off"
            }
        },
        "SwitchSetMpaOn": {
            "func": PaxService.switch_set_mpa_on,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "state": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "state": "off"
            }
        },
        "SwitchSetDc5V": {
            "func": PaxService.switch_set_dc5v,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "state": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "state": "off"
            }
        },
        "SwitchSetDcN7V": {
            "func": PaxService.switch_set_dc_n7v,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "state": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "state": "off"
            }
        },
        "SwitchSetDcN5V": {
            "func": PaxService.switch_set_dc_n5v,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "state": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "state": "off"
            }
        },
        "SwitchSetPaReset": {
            "func": PaxService.switch_set_pa_reset,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "state": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "state": "off"
            }
        },
        "SwitchSet1V8Tor": {
            "func": PaxService.switch_set_1v8_tor,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "state": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "state": "off"
            }
        },
        "SwitchSetRfPath": {
            "func": PaxService.switch_set_rf_path,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "path": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "path": "rx"
            }
        },
        "SetGpio": {
            "func": PaxService.set_gpio_pax,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "gpio": "int",
                "level": "str"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "gpio": 26,
                "level": "hi"
            }
        },
        "PaxMeasureDrainBiasCurrent": {
            "func": PaxService.pax_measure_drain_bias_current,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "transistor": "int"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "transistor": 1
            }
        },
        "PaxMeasureGateLeakageCurrent": {
            "func": PaxService.pax_measure_gate_leakage_current,
            "params": {
                "server": "str",
                "device_id": "str",
                "dut_position": "int",
                "transistor": "int"
            },
            "defaults": {
                "device_id": "1",
                "dut_position": 1,
                "transistor": 1
            }
        }
    },
    "System": {
        "Delay": {
            "func": _delay_step,
            "params": {
                "delay_ms": "int"
            },
            "defaults": {
                "delay_ms": 500
            }
        }
    }
}

# ========== 辅助函数：获取基于 protobuf 枚举的选项列表 ==========
def get_enum_options(param_name: str, service: str = None):
    if param_name == "state":
        return ["on", "off"]
    if param_name == "level":
        return ["hi", "lo"]
    if param_name == "path":
        return ["rx", "tor"]
    if param_name == "mode":
        return ["normal", "programming"]
    if param_name == "boot_mode":
        return ["internal", "external"]
    if param_name == "clock":
        return ["100khz", "400khz"]
    if param_name == "range":
        return ["ldmos", "gan"]
    if param_name == "file_type":
        return ["config", "binary"]
    if param_name == "target_type":
        if service == "PMBus":
            return ["ti_tps54d24", "adi_adp1055", "inf_xdpe15284", "ti_ucd3138128"]
        elif service == "ASICConfig":  # 注意：这里改为 "ASICConfig" 而不是 "AsicConfigure"
            return ["jtag", "i2c"]
        return ["ti_tps54d24", "adi_adp1055", "inf_xdpe15284", "ti_ucd3138128", "jtag", "i2c"]
    if param_name == "speed":
        return [str(i) for i in range(0, 101, 10)]
    if param_name == "gpio":
        from PB2 import common_enums_pb2
        return [str(v) for n, v in common_enums_pb2.Gpio.items() if v != common_enums_pb2.Gpio.GPIO_UNSPECIFIED]
    if param_name == "adc":
        from PB2 import common_enums_pb2
        return [str(v) for n, v in common_enums_pb2.PaxAdc.items() if v != 0]
    if param_name == "transistor":
        from PB2 import common_enums_pb2
        return [str(v) for n, v in common_enums_pb2.PaxTransistor.items() if v != 0]
    return None
