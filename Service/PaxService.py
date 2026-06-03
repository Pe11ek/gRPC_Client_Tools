import grpc
import logging
from google.protobuf.timestamp_pb2 import Timestamp
from PB2 import service_ms_test_interface_pb2_grpc
from PB2 import test_interface_pb2
from PB2 import type_pb2
from PB2 import common_enums_pb2

logger = logging.getLogger(__name__)

def pax_initialize(server: str, device_id: str, dut_position: int, timeout: int = 10):
    logger.info(f"PaxInitialize called: server={server}, device_id={device_id}, dut_position={dut_position}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.PaxInitializeRequest(session=session, dut_position=dut_position)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.PaxInitialize(request, timeout=timeout)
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

def pax_measure_voltage(server: str, device_id: str, dut_position: int, timeout: int = 10):
    logger.info(f"PaxMeasureVoltage called: server={server}, device_id={device_id}, dut_position={dut_position}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.PaxMeasureVoltageRequest(session=session, dut_position=dut_position)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.PaxMeasureVoltage(request, timeout=timeout)
            logger.debug(f"Response: status.code={response.status.code}, message={response.status.message}, value={response.value}")
        if response.status.code == 0:
            return True, response.value, f"OK - {response.status.message}"
        else:
            return False, 0.0, f"Error code {response.status.code}: {response.status.message}"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, 0.0, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, 0.0, f"Exception: {e}"

def pax_measure_specific_voltage(server: str, device_id: str, dut_position: int,
                                 adc: int, timeout: int = 10):
    """adc: integer value from PaxAdc enum (100-115)"""
    logger.info(f"PaxMeasureSpecificVoltage called: server={server}, device_id={device_id}, dut_position={dut_position}, adc={adc}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        # adc 直接使用整数
        adc_enum = adc
        request = test_interface_pb2.PaxMeasureSpecificVoltageRequest(
            session=session, dut_position=dut_position, adc=adc_enum)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.PaxMeasureSpecificVoltage(request, timeout=timeout)
            logger.debug(f"Response: status.code={response.status.code}, message={response.status.message}, value={response.value}")
        if response.status.code == 0:
            return True, response.value, f"OK - {response.status.message}"
        else:
            return False, 0.0, f"Error code {response.status.code}: {response.status.message}"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, 0.0, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, 0.0, f"Exception: {e}"

def pax_measure_temperature(server: str, device_id: str, dut_position: int, timeout: int = 10):
    logger.info(f"PaxMeasureTemperature called: server={server}, device_id={device_id}, dut_position={dut_position}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.PaxMeasureTemperatureRequest(session=session, dut_position=dut_position)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.PaxMeasureTemperature(request, timeout=timeout)
            logger.debug(f"Response: status.code={response.status.code}, message={response.status.message}, value={response.value}")
        if response.status.code == 0:
            return True, response.value, f"OK - {response.status.message}"
        else:
            return False, 0.0, f"Error code {response.status.code}: {response.status.message}"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, 0.0, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, 0.0, f"Exception: {e}"

def pax_set_dac_range(server: str, device_id: str, dut_position: int,
                      range: str, timeout: int = 10):
    """range: 'ldmos' or 'gan'"""
    logger.info(f"PaxSetDacRange called: server={server}, device_id={device_id}, dut_position={dut_position}, range={range}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        if range.lower() == 'ldmos':
            range_enum = common_enums_pb2.PaxDacRange.PAX_DAC_RANGE_LDMOS
        elif range.lower() == 'gan':
            range_enum = common_enums_pb2.PaxDacRange.PAX_DAC_RANGE_GAN
        else:
            return False, f"Invalid range: {range}"
        request = test_interface_pb2.PaxDacRangeRequest(session=session, dut_position=dut_position, range=range_enum)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.PaxSetDacRange(request, timeout=timeout)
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

def pax_set_gate_voltage(server: str, device_id: str, dut_position: int,
                         transistor: int, voltage: float, timeout: int = 10):
    """transistor: integer from PaxTransistor enum (1-16)"""
    logger.info(f"PaxSetGateVoltage called: server={server}, device_id={device_id}, dut_position={dut_position}, transistor={transistor}, voltage={voltage}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.PaxGateVoltageRequest(
            session=session, dut_position=dut_position, transistor=transistor, voltage=voltage)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.PaxSetGateVoltage(request, timeout=timeout)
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

def switch_set_dmm(server: str, device_id: str, dut_position: int, timeout: int = 10):
    logger.info(f"SwitchSetDmm called: server={server}, device_id={device_id}, dut_position={dut_position}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.SwitchDmmRequest(session=session, dut_position=dut_position)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.SwitchSetDmm(request, timeout=timeout)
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

def switch_set_vdd(server: str, device_id: str, dut_position: int, state: str, timeout: int = 10):
    """state: 'on' or 'off'"""
    logger.info(f"SwitchSetVdd called: server={server}, device_id={device_id}, dut_position={dut_position}, state={state}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        state_enum = common_enums_pb2.SwitchState.SWITCH_STATE_ON if state == "on" else common_enums_pb2.SwitchState.SWITCH_STATE_OFF
        request = test_interface_pb2.SwitchVddRequest(session=session, dut_position=dut_position, state=state_enum)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.SwitchSetVdd(request, timeout=timeout)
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

def switch_set_temp(server: str, device_id: str, dut_position: int, timeout: int = 10):
    logger.info(f"SwitchSetTemp called: server={server}, device_id={device_id}, dut_position={dut_position}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.SwitchTempRequest(session=session, dut_position=dut_position)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.SwitchSetTemp(request, timeout=timeout)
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

def switch_set_dac_range(server: str, device_id: str, dut_position: int,
                         range: str, timeout: int = 10):
    """Same as pax_set_dac_range but for switch? Actually same RPC name differs, but function same."""
    return pax_set_dac_range(server, device_id, dut_position, range, timeout)

def switch_set_tdd(server: str, device_id: str, dut_position: int, state: str, timeout: int = 10):
    logger.info(f"SwitchSetTdd called: server={server}, device_id={device_id}, dut_position={dut_position}, state={state}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        state_enum = common_enums_pb2.SwitchState.SWITCH_STATE_ON if state == "on" else common_enums_pb2.SwitchState.SWITCH_STATE_OFF
        request = test_interface_pb2.SwitchTddRequest(session=session, dut_position=dut_position, state=state_enum)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.SwitchSetTdd(request, timeout=timeout)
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

def switch_set_mpa_on(server: str, device_id: str, dut_position: int, state: str, timeout: int = 10):
    logger.info(f"SwitchSetMpaOn called: server={server}, device_id={device_id}, dut_position={dut_position}, state={state}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        state_enum = common_enums_pb2.SwitchState.SWITCH_STATE_ON if state == "on" else common_enums_pb2.SwitchState.SWITCH_STATE_OFF
        request = test_interface_pb2.SwitchMpaOnRequest(session=session, dut_position=dut_position, state=state_enum)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.SwitchSetMpaOn(request, timeout=timeout)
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

def switch_set_dc5v(server: str, device_id: str, dut_position: int, state: str, timeout: int = 10):
    logger.info(f"SwitchSetDc5V called: server={server}, device_id={device_id}, dut_position={dut_position}, state={state}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        state_enum = common_enums_pb2.SwitchState.SWITCH_STATE_ON if state == "on" else common_enums_pb2.SwitchState.SWITCH_STATE_OFF
        request = test_interface_pb2.SwitchDc5VRequest(session=session, dut_position=dut_position, state=state_enum)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.SwitchSetDc5V(request, timeout=timeout)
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

def switch_set_dc_n7v(server: str, device_id: str, dut_position: int, state: str, timeout: int = 10):
    logger.info(f"SwitchSetDcN7V called: server={server}, device_id={device_id}, dut_position={dut_position}, state={state}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        state_enum = common_enums_pb2.SwitchState.SWITCH_STATE_ON if state == "on" else common_enums_pb2.SwitchState.SWITCH_STATE_OFF
        request = test_interface_pb2.SwitchDcN7VRequest(session=session, dut_position=dut_position, state=state_enum)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.SwitchSetDcN7V(request, timeout=timeout)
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

def switch_set_dc_n5v(server: str, device_id: str, dut_position: int, state: str, timeout: int = 10):
    logger.info(f"SwitchSetDcN5V called: server={server}, device_id={device_id}, dut_position={dut_position}, state={state}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        state_enum = common_enums_pb2.SwitchState.SWITCH_STATE_ON if state == "on" else common_enums_pb2.SwitchState.SWITCH_STATE_OFF
        request = test_interface_pb2.SwitchDcN5VRequest(session=session, dut_position=dut_position, state=state_enum)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.SwitchSetDcN5V(request, timeout=timeout)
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

def switch_set_pa_reset(server: str, device_id: str, dut_position: int, state: str, timeout: int = 10):
    logger.info(f"SwitchSetPaReset called: server={server}, device_id={device_id}, dut_position={dut_position}, state={state}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        state_enum = common_enums_pb2.SwitchState.SWITCH_STATE_ON if state == "on" else common_enums_pb2.SwitchState.SWITCH_STATE_OFF
        request = test_interface_pb2.SwitchPaResetRequest(session=session, dut_position=dut_position, state=state_enum)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.SwitchSetPaReset(request, timeout=timeout)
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

def switch_set_1v8_tor(server: str, device_id: str, dut_position: int, state: str, timeout: int = 10):
    logger.info(f"SwitchSet1V8Tor called: server={server}, device_id={device_id}, dut_position={dut_position}, state={state}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        state_enum = common_enums_pb2.SwitchState.SWITCH_STATE_ON if state == "on" else common_enums_pb2.SwitchState.SWITCH_STATE_OFF
        request = test_interface_pb2.Switch1V8TorRequest(session=session, dut_position=dut_position, state=state_enum)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.SwitchSet1V8Tor(request, timeout=timeout)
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

def switch_set_rf_path(server: str, device_id: str, dut_position: int, path: str, timeout: int = 10):
    """path: 'rx' or 'tor'"""
    logger.info(f"SwitchSetRfPath called: server={server}, device_id={device_id}, dut_position={dut_position}, path={path}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        if path.lower() == 'rx':
            path_enum = common_enums_pb2.SwitchRfPath.SWITCH_RF_PATH_RX
        elif path.lower() == 'tor':
            path_enum = common_enums_pb2.SwitchRfPath.SWITCH_RF_PATH_TOR
        else:
            return False, f"Invalid path: {path}"
        request = test_interface_pb2.SwitchRfPathRequest(session=session, dut_position=dut_position, path=path_enum)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.SwitchSetRfPath(request, timeout=timeout)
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

def set_gpio_pax(server: str, device_id: str, dut_position: int,
                 gpio: int, level: str, timeout: int = 10):
    """gpio: integer from Gpio enum (26,27). level: 'hi' or 'lo'"""
    logger.info(f"SetGpio called: server={server}, device_id={device_id}, dut_position={dut_position}, gpio={gpio}, level={level}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        if level.lower() == 'hi':
            level_enum = common_enums_pb2.GpioLevel.GPIO_LEVEL_HI
        else:
            level_enum = common_enums_pb2.GpioLevel.GPIO_LEVEL_LO
        request = test_interface_pb2.GpioRequest(session=session, dut_position=dut_position, gpio=gpio, level=level_enum)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.SetGpio(request, timeout=timeout)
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

def pax_measure_drain_bias_current(server: str, device_id: str, dut_position: int,
                                   transistor: int, timeout: int = 10):
    logger.info(f"PaxMeasureDrainBiasCurrent called: server={server}, device_id={device_id}, dut_position={dut_position}, transistor={transistor}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.PaxMeasureDrainBiasCurrentRequest(
            session=session, dut_position=dut_position, transistor=transistor)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.PaxMeasureDrainBiasCurrent(request, timeout=timeout)
            logger.debug(f"Response: status.code={response.status.code}, message={response.status.message}, value={response.value}")
        if response.status.code == 0:
            return True, response.value, f"OK - {response.status.message}"
        else:
            return False, 0.0, f"Error code {response.status.code}: {response.status.message}"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, 0.0, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, 0.0, f"Exception: {e}"

def pax_measure_gate_leakage_current(server: str, device_id: str, dut_position: int,
                                     transistor: int, timeout: int = 10):
    logger.info(f"PaxMeasureGateLeakageCurrent called: server={server}, device_id={device_id}, dut_position={dut_position}, transistor={transistor}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.PaxMeasureGateLeakageCurrentRequest(
            session=session, dut_position=dut_position, transistor=transistor)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePaxServiceStub(channel)
            response = stub.PaxMeasureGateLeakageCurrent(request, timeout=timeout)
            logger.debug(f"Response: status.code={response.status.code}, message={response.status.message}, value={response.value}")
        if response.status.code == 0:
            return True, response.value, f"OK - {response.status.message}"
        else:
            return False, 0.0, f"Error code {response.status.code}: {response.status.message}"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, 0.0, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, 0.0, f"Exception: {e}"