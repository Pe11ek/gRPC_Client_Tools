import grpc
import logging
from google.protobuf.timestamp_pb2 import Timestamp
from PB2 import service_ms_test_interface_pb2_grpc
import test_interface_pb2
import type_pb2
import common_enums_pb2

logger = logging.getLogger(__name__)

def set_control_mode(server: str, device_id: str, dut_position: int, mode: str, timeout: int = 10):
    """mode: 'normal' or 'programming'"""
    logger.info(f"SetControlMode called: server={server}, device_id={device_id}, dut_position={dut_position}, mode={mode}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        mode_enum = (common_enums_pb2.PmBusControlMode.PM_BUS_CONTROL_MODE_NORMAL
                     if mode == "normal" else common_enums_pb2.PmBusControlMode.PM_BUS_CONTROL_MODE_PROGRAMMING)
        request = test_interface_pb2.SetPmBusControlModeRequest(
            session=session, dut_position=dut_position, mode=mode_enum)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePMBusServiceStub(channel)
            response = stub.SetControlMode(request, timeout=timeout)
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

def set_clock_frequency(server: str, device_id: str, dut_position: int, clock: str, timeout: int = 10):
    """clock: '100khz' or '400khz'"""
    logger.info(f"SetClockFrequency called: server={server}, device_id={device_id}, dut_position={dut_position}, clock={clock}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        clock_enum = (common_enums_pb2.PmBusClock.PM_CLOCK_FREQ_100KHZ
                      if clock == "100khz" else common_enums_pb2.PmBusClock.PM_CLOCK_FREQ_400KHZ)
        request = test_interface_pb2.SetPmbusClockFreqRequest(
            session=session, dut_position=dut_position, clock=clock_enum)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePMBusServiceStub(channel)
            response = stub.SetClockFrequency(request, timeout=timeout)
            # 关键修正：响应是 SetPmbusClockFreqResponse，包含 status 字段
            logger.debug(f"Response: status.code={response.status.code}, status.message={response.status.message}")
        if response.status.code == 0:
            return True, f"OK - {response.status.message}"
        else:
            return False, f"Error code {response.status.code}: {response.status.message}"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, f"Exception: {e}"

def load_dcdc_firmware(server: str, device_id: str, dut_position: int,
                       file_type: str, target_type: str, file_path: str,
                       timeout: int = 10):
    """
    file_type: 'config' or 'binary'
    target_type: 'ti_tps54d24', 'adi_adp1055', 'inf_xdpe15284', 'ti_ucd3138128'
    """
    logger.info(f"LoadDcDcFirmware called: server={server}, device_id={device_id}, dut_position={dut_position}, "
                f"file_type={file_type}, target_type={target_type}, file={file_path}")
    try:
        # Read firmware file
        with open(file_path, 'rb') as f:
            firmware_data = f.read()
        logger.debug(f"Read {len(firmware_data)} bytes from {file_path}")

        # Map file_type to enum
        if file_type == "config":
            file_type_enum = common_enums_pb2.DcDcFirmwareFileType.DC_DC_FIRMWARE_FILE_TYPE_CONFIGURATION
        else:  # binary
            file_type_enum = common_enums_pb2.DcDcFirmwareFileType.DC_DC_FIRMWARE_FILE_TYPE_BINARY

        # Map target_type to enum
        target_map = {
            "ti_tps54d24": common_enums_pb2.DcDcFirmwareTargetType.DC_DC_FIRMWARE_TI_TPS54D24,
            "adi_adp1055": common_enums_pb2.DcDcFirmwareTargetType.DC_DC_FIRMWARE_ADI_ADP1055,
            "inf_xdpe15284": common_enums_pb2.DcDcFirmwareTargetType.DC_DC_FIRMWARE_INF_XDPE15284,
            "ti_ucd3138128": common_enums_pb2.DcDcFirmwareTargetType.DC_DC_FIRMWARE_TI_UCD3138128,
        }
        if target_type not in target_map:
            return False, f"Invalid target_type: {target_type}"
        target_enum = target_map[target_type]

        # Build DcDcFirmwareItem
        item = test_interface_pb2.DcDcFirmwareItem(
            file_type=file_type_enum,
            filename=file_path.split('/')[-1],
            firmware_data=firmware_data,
            target_type=target_enum
        )

        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.DcDcLoadFirmwareRequest(
            session=session,
            dut_position=dut_position,
            items=[item]
        )
        logger.debug(f"Request: {request}")

        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePMBusServiceStub(channel)
            response = stub.LoadDcDcFirmware(request, timeout=timeout)
            logger.debug(f"Response: code={response.code}, message={response.message}")

        if response.code == 0:
            logger.info("LoadDcDcFirmware succeeded")
            return True, f"OK - {response.message}"
        else:
            logger.warning(f"LoadDcDcFirmware failed with code {response.code}: {response.message}")
            return False, f"Error code {response.code}: {response.message}"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, f"gRPC error: {e.code()} - {e.details()}"
    except FileNotFoundError:
        logger.error(f"File not found: {file_path}")
        return False, f"File not found: {file_path}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, f"Exception: {e}"