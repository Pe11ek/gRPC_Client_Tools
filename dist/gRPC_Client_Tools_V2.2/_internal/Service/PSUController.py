# Service/PSUController.py
import socket
import logging

logger = logging.getLogger(__name__)

class PSUController:
    def __init__(self):
        self.conn_type = None
        self.address = None
        self.port = None
        self.sock = None
        self.visa_instr = None
        self._use_visa = False

    def connect_gpib(self, gpib_address):
        logger.info(f"[PSU] Connecting via GPIB to address {gpib_address}...")
        try:
            import pyvisa
            rm = pyvisa.ResourceManager()
            resource_name = f'GPIB0::{gpib_address}::INSTR'
            self.visa_instr = rm.open_resource(resource_name)
            self.visa_instr.timeout = 5000
            idn = self.visa_instr.query('*IDN?')
            self.conn_type = 'GPIB'
            self.address = gpib_address
            self._use_visa = True
            logger.info(f"[PSU] Connected to GPIB {gpib_address}, IDN={idn.strip()}")
            return True, idn.strip()
        except ImportError:
            logger.error("[PSU] PyVISA not installed")
            return False, "PyVISA not installed. Please install 'pyvisa' and 'pyvisa-py'."
        except Exception as e:
            logger.error(f"[PSU] GPIB connection failed: {e}")
            return False, f"GPIB connection failed: {e}"

    def connect_ethernet(self, ip, port=5025):
        logger.info(f"[PSU] Connecting via Ethernet to {ip}:{port}...")
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(5)
            self.sock.connect((ip, port))
            self.sock.sendall(b'*IDN?\n')
            idn = self.sock.recv(256).decode('latin-1').strip()
            self.conn_type = 'Ethernet'
            self.address = ip
            self.port = port
            self._use_visa = False
            logger.info(f"[PSU] Connected to {ip}:{port}, IDN={idn}")
            return True, idn
        except Exception as e:
            logger.error(f"[PSU] Ethernet connection failed: {e}")
            return False, f"Ethernet connection failed: {e}"

    def disconnect(self):
        logger.info(f"[PSU] Disconnecting from {self.conn_type} {self.address}...")
        if self.sock:
            self.sock.close()
            self.sock = None
        if self.visa_instr:
            self.visa_instr.close()
            self.visa_instr = None
        self.conn_type = None
        logger.info("[PSU] Disconnected")

    def send_command(self, command, timeout=5):
        if self.conn_type is None:
            logger.error("[PSU] Not connected, cannot send command")
            return "Not connected"
        logger.info(f"[PSU->] Sending command: {command.strip()}")
        try:
            if self._use_visa:
                if command.endswith('?'):
                    resp = self.visa_instr.query(command.strip())
                    logger.info(f"[PSU<-] Received: {resp.strip()}")
                    return resp.strip()
                else:
                    self.visa_instr.write(command.strip())
                    logger.info("[PSU<-] Command sent (no response)")
                    return ""
            else:
                self.sock.settimeout(timeout)
                self.sock.sendall((command + '\n').encode())
                if command.endswith('?'):
                    data = self.sock.recv(4096).decode('latin-1').strip()
                    logger.info(f"[PSU<-] Received: {data}")
                    return data
                else:
                    logger.info("[PSU<-] Command sent (no response)")
                    return ""
        except socket.timeout:
            logger.error("[PSU] Timeout waiting for response")
            return "Error: Timeout"
        except Exception as e:
            logger.error(f"[PSU] Error: {e}")
            return f"Error: {e}"