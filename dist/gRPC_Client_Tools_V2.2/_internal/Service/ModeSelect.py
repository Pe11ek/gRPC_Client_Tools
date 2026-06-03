import grpc
import logging
from google.protobuf.timestamp_pb2 import Timestamp
from PB2 import service_ms_test_interface_pb2_grpc
import test_interface_pb2
import type_pb2
import common_enums_pb2

logger = logging.getLogger(__name__)

def mode_select(server: str, device_id: str, dut_position: int, boot_mode: str, timeout: int = 10):
    logger.info(f"ModeSelect called: server={server}, device_id={device_id}, dut_position={dut_position}, boot_mode={boot_mode}, timeout={timeout}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        mode_enum = (common_enums_pb2.BootModeSelection.BOOT_MODE_SELECTION_ENTER_DUT_BOOT_MODE_INTERNAL
                     if boot_mode == "internal" else common_enums_pb2.BootModeSelection.BOOT_MODE_SELECTION_ENTER_DUT_BOOT_MODE_EXTERNAL)
        request = test_interface_pb2.ModeSelectRequest(session=session, dut_position=dut_position, boot_mode=mode_enum)
        logger.debug(f"Request: {request}")

        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfaceModeSelectServiceStub(channel)
            logger.debug("Calling stub.Select...")
            response = stub.Select(request, timeout=timeout)
            logger.debug(f"Response: code={response.code}, message={response.message}")

        if response.code == 0:
            logger.info("ModeSelect succeeded")
            return True, f"OK - {response.message}"
        else:
            logger.warning(f"ModeSelect failed with code {response.code}: {response.message}")
            return False, f"Error code {response.code}: {response.message}"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, f"Exception: {e}"