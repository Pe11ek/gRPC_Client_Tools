import grpc
import logging
from google.protobuf.timestamp_pb2 import Timestamp
from PB2 import service_ms_test_interface_pb2_grpc
import test_interface_pb2
import type_pb2

logger = logging.getLogger(__name__)

def get_sw_infos(server: str, device_id: str, dut_position: int, timeout: int = 10):
    logger.info(f"GetSWInfos called: server={server}, device_id={device_id}, dut_position={dut_position}, timeout={timeout}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.GetSWInfoRequest(session=session, dut_position=dut_position)
        logger.debug(f"Request: {request}")

        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfaceConfigurationServiceStub(channel)
            logger.debug("Calling stub.GetSWInfos...")
            response = stub.GetSWInfos(request, timeout=timeout)
            logger.debug(f"Response received: {response}")

        sw_list = list(response.sw_info)
        logger.info(f"Got {len(sw_list)} SW info entries")
        return True, sw_list, "Success"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, [], f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, [], f"Exception: {e}"