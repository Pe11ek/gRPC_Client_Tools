import grpc
import logging
import json
import re
from google.protobuf.timestamp_pb2 import Timestamp
from PB2 import service_ms_test_interface_pb2_grpc
import test_interface_pb2
import type_pb2
import common_enums_pb2

logger = logging.getLogger(__name__)

# ========== 常量映射表（与 ConfigurationClient 中保持一致） ==========
_ENUM_SPECIAL_MAPS = {
    "UartBaudrate": {"115200": "BAUD_115200", "57600": "BAUD_57600", "9600": "BAUD_9600",
                     "230400": "BAUD_230400", "460800": "BAUD_460800", "921600": "BAUD_921600",
                     "300": "BAUD_300", "600": "BAUD_600", "1200": "BAUD_1200",
                     "2400": "BAUD_2400", "4800": "BAUD_4800", "19200": "BAUD_19200", "38400": "BAUD_38400"},
    "UartDatabits": {"8": "EIGHT", "7": "SEVEN", "6": "SIX", "5": "FIVE"},
    "UartStopbits": {"1": "ONE", "2": "TWO"},
    "IOVoltageLevel": {"V3P3": "V_3P3", "V1P8": "V_1P8", "V9P0": "V_9P0", "V5P0": "V_5P0"},
    "SoftwareType": {"pboot": "PBOOT", "uboot": "UBOOT", "ubootenv": "UBOOT_ENV",
                     "boardparameters": "BOARD_PARAMETERS", "faap": "FAAP", "Faap": "FAAP",
                     "InitialFlashImage": "INITIAL_FLASH_IMAGE", "SlotContentTable": "SLOT_CONTENT_TABLE",
                     "Sboot": "SBOOT", "XcsConfig": "XCS_CONFIG", "Productionparameters": "PRODUCTION_PARAMETERS"},
}
_ALIAS_MAP_SECTIONS = {
    "IOConfigurations":              ("io_map.io_maps",              ["Alias", "ActualName", "State"]),
    "UartConfigurations":            ("uart_map.uart_maps",          ["Alias", "ActualName"]),
    "VoltageRailConfigurations":     ("voltage_rail_map.voltage_rail_maps", ["Alias", "ActualName"]),
    "FanConfigurations":             ("fan_map.fan_maps",            ["Alias", "ActualName"]),
    "TriggerConfigurations":         ("trigger_map.trigger_maps",    ["Alias", "ActualName"]),
    "ExternalAlarmConfigurations":   ("external_alarm_map.external_alarm_maps", ["Alias", "ActualName"]),
}
_UART_ENUM_FIELDS = {
    "Baudrate":          ("baudrate",           "UartBaudrate",          common_enums_pb2.UartBaudrate),
    "Parity":            ("parity",             "UartParity",            common_enums_pb2.UartParity),
    "Databits":          ("databits",           "UartDatabits",          common_enums_pb2.UartDatabits),
    "Stopbits":          ("stopbits",           "UartStopbits",          common_enums_pb2.UartStopbits),
    "HardwareInterface": ("hardware_interface", "UartHardwareInterface", common_enums_pb2.UartHardwareInterface),
    "VoltageLevel":      ("voltage_level",      "IOVoltageLevel",        common_enums_pb2.IOVoltageLevel),
}

def _pascal_to_snake(name: str) -> str:
    name = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    return re.sub('([a-z0-9])([A-Z])', r'\1_\2', name).upper()

def _resolve_enum_value(json_value: str, enum_type_name: str, enum_descriptor) -> int:
    if not json_value:
        return 0
    special = _ENUM_SPECIAL_MAPS.get(enum_type_name, {})
    if json_value in special:
        suffix = special[json_value]
    elif json_value.isupper() or json_value.islower():
        suffix = json_value.upper()
    else:
        suffix = _pascal_to_snake(json_value)
    snake_prefix = "UART_" + enum_type_name[4:].upper() if enum_type_name.startswith("Uart") else _pascal_to_snake(enum_type_name)
    full_name = f"{snake_prefix}_{suffix}"
    try:
        return enum_descriptor.Value(full_name)
    except:
        try:
            return enum_descriptor.Value(suffix)
        except:
            return 0

def _get_nested_repeated(msg, dotted_path: str):
    parts = dotted_path.split('.')
    obj = msg
    for part in parts[:-1]:
        obj = getattr(obj, part)
    return getattr(obj, parts[-1])

def _build_profile_from_dict(profile: test_interface_pb2.OneProfile, details: dict):
    """根据 JSON 字典填充 OneProfile 消息（逻辑来自 ConfigurationClient._build_profile）"""
    # 别名映射部分
    for json_key, (proto_path, fields) in _ALIAS_MAP_SECTIONS.items():
        if json_key not in details:
            continue
        repeated = _get_nested_repeated(profile, proto_path)
        for item in details[json_key]:
            entry = repeated.add()
            if "Alias" in fields:
                entry.alias = item.get('Alias', '')
            if "ActualName" in fields:
                entry.actual_name = item.get('ActualName', '')
            if "State" in fields and item.get('State', False):
                entry.state = True

    # IO 配置初始设置
    for item in details.get('IOConfigurationInitialSetting', []):
        io_cfg = profile.io_configuration.data.add()
        io_cfg.name = item.get('Name', '')
        dir_str = item.get('IoDirection')
        if dir_str:
            io_cfg.io_direction = _resolve_enum_value(dir_str, "IODirection", common_enums_pb2.IODirection)
        volt_str = item.get('IoVoltageLevel')
        if volt_str:
            io_cfg.io_voltage_level = _resolve_enum_value(volt_str, "IOVoltageLevel", common_enums_pb2.IOVoltageLevel)

    # UART 配置初始设置
    for item in details.get('UartConfigurationInitialSetting', []):
        uart_cfg = profile.uart_configuration.data.add()
        uart_cfg.name = item.get('Name', '')
        uart_cfg.port_number = item.get('PortNumber', 0)
        for json_key, (proto_field, enum_name, enum_desc) in _UART_ENUM_FIELDS.items():
            val = item.get(json_key)
            if val:
                setattr(uart_cfg, proto_field, _resolve_enum_value(val, enum_name, enum_desc))

    # 电压轨配置初始设置
    for item in details.get('VoltageRailConfigurationInitialSetting', []):
        vr_cfg = profile.voltage_rail_configuration.data.add()
        vr_cfg.name = item.get('Name', '')
        try:
            vr_cfg.voltage = float(item.get('Voltage', 0.0))
        except:
            vr_cfg.voltage = 0.0

    # 启动模式配置
    for item in details.get('BootModeConfigurations', []):
        boot = profile.boot_mode_config.boot_mode_configs.add()
        mode_str = item.get('Mode')
        if mode_str:
            boot.mode = _resolve_enum_value(mode_str, "BootModeSelection", common_enums_pb2.BootModeSelection)
        for io in item.get('IOSettings', []):
            setting = boot.io_settings.add()
            setting.io_name = io.get('IoName', '')
            if io.get('State', False):
                setting.state = True

    # 软件区域配置
    for item in details.get('SoftwareAreaConfigurations', []):
        sw = profile.software_repos.software_area_configurations.add()
        sw_type_str = item.get('SwType')
        if sw_type_str:
            sw.sw_type = _resolve_enum_value(sw_type_str, "SoftwareType", common_enums_pb2.SoftwareType)
        sw.start_address = int(item.get('StartAddress', '0'), 16)
        sw.area_size = int(item.get('AreaSize', '0'), 16)
        sw.erase_start_address = int(item.get('EraseStartAddress', '0'), 16)
        sw.erase_area_size = int(item.get('EraseAreaSize', '0'), 16)

def set_profile_from_json(server: str, device_id: str, dut_position: int,
                          json_file_path: str, hw_target_filter: str = "",
                          timeout: int = 10):
    """
    从 JSON 文件加载完整 profile 配置并发送 SetProfile 请求。
    如果 hw_target_filter 非空，则只发送匹配的硬件目标（子字符串匹配，不区分大小写）。
    """
    logger.info(f"set_profile_from_json called: server={server}, device_id={device_id}, dut_position={dut_position}, "
                f"file={json_file_path}, filter={hw_target_filter}")
    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            content = re.sub(r"//.*", "", f.read())   # 移除注释
            full_config = json.loads(content)

        ti_config = full_config.get('TestInterfaceConfiguration')
        if not ti_config:
            raise ValueError("JSON missing 'TestInterfaceConfiguration' root key")

        base_name = next(iter(ti_config.keys()), "UnknownProfile")
        group = next(iter(ti_config.values()), None)
        if not group:
            raise ValueError("No profile group found")

        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.SetProfileRequest(
            session=session,
            dut_position=dut_position
        )

        filter_upper = hw_target_filter.upper() if hw_target_filter else ""
        profiles_added = 0
        for hw_target, details in group.items():
            if not isinstance(details, dict):
                continue
            if filter_upper:
                hw_target_upper = hw_target.upper()
                if hw_target_upper not in filter_upper and filter_upper not in hw_target_upper:
                    logger.debug(f"Skipping profile for HW target '{hw_target}' (filter: {hw_target_filter})")
                    continue
            logger.info(f"Preparing profile for HW target '{hw_target}'")
            profile = request.profiles.add()
            profile.name = base_name
            profile.hw_target = hw_target
            _build_profile_from_dict(profile, details)
            profiles_added += 1

        if profiles_added == 0:
            return False, f"No profile found for filter '{hw_target_filter}'"

        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfaceConfigurationServiceStub(channel)
            response = stub.SetProfile(request, timeout=timeout)
            logger.debug(f"Response: code={response.code}, message={response.message}")

        if response.code == 0:
            return True, f"OK - SetProfile succeeded for {profiles_added} profile(s)"
        else:
            return False, f"Error code {response.code}: {response.message}"

    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, f"Exception: {e}"

# ========== SetHWInfo ==========
def set_hw_info(server: str, device_id: str, dut_position: int,
                serial_number: str, product_number: str, product_rstate: str,
                hw_name: str, comment: str = "", timeout: int = 10):
    logger.info(f"SetHWInfo called: server={server}, device_id={device_id}, dut_position={dut_position}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        hw_info = test_interface_pb2.HWInfo(
            serial_number=serial_number,
            product_number=product_number,
            product_rstate=product_rstate,
            hw_name=hw_name,
            comment=comment
        )
        request = test_interface_pb2.SetHWInfoRequest(
            session=session,
            dut_position=dut_position,
            hw_info=hw_info
        )
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfaceConfigurationServiceStub(channel)
            response = stub.SetHWInfo(request, timeout=timeout)
            logger.debug(f"Response: code={response.code}, message={response.message}")
        if response.code == 0:
            return True, f"OK - {response.message}"
        else:
            return False, f"Error code {response.code}: {response.message}"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, f"Exception: {e}"

# ========== GetHWInfos ==========
def get_hw_infos(server: str, device_id: str, dut_position: int, hw_name_mask: str = "", timeout: int = 10):
    logger.info(f"GetHWInfos called: server={server}, device_id={device_id}, dut_position={dut_position}, mask={hw_name_mask}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.GetHWInfoRequest(
            session=session,
            dut_position=dut_position,
            hw_name_mask=hw_name_mask
        )
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfaceConfigurationServiceStub(channel)
            response = stub.GetHWInfos(request, timeout=timeout)
            logger.debug(f"Response received: {response}")
        return True, list(response.hw_info), "Success"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, [], f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, [], f"Exception: {e}"

# ========== EraseHWInfo ==========
def erase_hw_info(server: str, device_id: str, dut_position: int, hw_name_to_erase: str = "", timeout: int = 10):
    logger.info(f"EraseHWInfo called: server={server}, device_id={device_id}, dut_position={dut_position}, hw={hw_name_to_erase or 'ALL'}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.EraseHWInfoRequest(
            session=session,
            dut_position=dut_position,
            hw_name_to_erase=hw_name_to_erase
        )
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfaceConfigurationServiceStub(channel)
            response = stub.EraseHwInfo(request, timeout=timeout)
            logger.debug(f"Response: code={response.code}, message={response.message}")
        if response.code == 0:
            return True, f"OK - {response.message}"
        else:
            return False, f"Error code {response.code}: {response.message}"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, f"Exception: {e}"

# ========== LoadConfigurationFile ==========
def load_configuration_file(server: str, device_id: str, dut_position: int,
                            filename: str, file_data: bytes, timeout: int = 10):
    logger.info(f"LoadConfigurationFile called: server={server}, device_id={device_id}, dut_position={dut_position}, file={filename}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        item = test_interface_pb2.LoadConfigFileItem(
            filename=filename,
            file_data=file_data
        )
        request = test_interface_pb2.LoadConfigFileRequest(
            session=session,
            dut_position=dut_position,
            items=[item]
        )
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfaceConfigurationServiceStub(channel)
            response = stub.LoadConfigurationFile(request, timeout=timeout)
            logger.debug(f"Response: code={response.code}, message={response.message}")
        if response.code == 0:
            return True, f"OK - {response.message}"
        else:
            return False, f"Error code {response.code}: {response.message}"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, f"Exception: {e}"