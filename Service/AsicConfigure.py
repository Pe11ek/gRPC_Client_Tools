import grpc
import logging
from google.protobuf.timestamp_pb2 import Timestamp
from PB2 import service_ms_test_interface_pb2_grpc
import test_interface_pb2
import type_pb2
import common_enums_pb2

logger = logging.getLogger(__name__)

def apply_asic_configure(server: str, device_id: str, dut_position: int,
                         target_type: str, file_path: str, device_address: int,
                         timeout: int = 10):
    """
    Call TestInterfaceAsicConfigurationService.ApplyAsicConfigure.
    target_type: 'jtag' or 'i2c'
    file_path: path to firmware file (binary)
    device_address: integer I2C address (e.g., 0x40)
    Returns (success: bool, message: str)
    """
    logger.info(f"ApplyAsicConfigure called: server={server}, device_id={device_id}, dut_position={dut_position}, "
                f"target_type={target_type}, file={file_path}, device_address=0x{device_address:X}, timeout={timeout}")
    try:
        # Read firmware file
        with open(file_path, 'rb') as f:
            firmware_data = f.read()
        logger.debug(f"Read {len(firmware_data)} bytes from {file_path}")

        # Map target type string to enum
        if target_type == "jtag":
            target_enum = common_enums_pb2.AsicConfigTargetType.ASIC_CONFIG_TARGET_TYPE_HAWK_OWL_JTAG
        else:  # i2c
            target_enum = common_enums_pb2.AsicConfigTargetType.ASIC_CONFIG_TARGET_TYPE_HAWK_OWL_I2C

        # Build AsicConfigItem
        item = test_interface_pb2.AsicConfigItem(
            filename=file_path.split('/')[-1],   # just base name
            target_type=target_enum,
            device_address=device_address,
            firmware_data=firmware_data
        )

        # Build request
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.AsicConfigureRequest(
            session=session,
            dut_position=dut_position,
            target_type=target_enum,
            items=[item]
        )
        logger.debug(f"Request: {request}")

        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfaceAsicConfigurationServiceStub(channel)
            logger.debug("Calling stub.ApplyAsicConfigure...")
            response = stub.ApplyAsicConfigure(request, timeout=timeout)
            logger.debug(f"Response: code={response.code}, message={response.message}")

        if response.code == 0:
            logger.info("ApplyAsicConfigure succeeded")
            return True, f"OK - {response.message}"
        else:
            logger.warning(f"ApplyAsicConfigure failed with code {response.code}: {response.message}")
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