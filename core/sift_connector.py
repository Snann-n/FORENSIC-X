# core/sift_connector.py
import paramiko
import socket

class SIFTConnector:
    def __init__(self):
        self.ssh_client = None
        self.connection_details = {}

    def connect(self, hostname, username, password):
        try:
            self.ssh_client = paramiko.SSHClient()
            self.ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            # Add a 10-second timeout for the connection attempt
            self.ssh_client.connect(hostname=hostname, username=username, password=password, timeout=10)
            self.connection_details = {
                "hostname": hostname,
                "username": username,
                "password": password
            }
            return "Successfully connected to SIFT VM."
        except paramiko.AuthenticationException:
            self.ssh_client = None
            return "[SIFT ERROR] Authentication failed. Please check username and password."
        except socket.timeout:
            self.ssh_client = None
            return "[SIFT ERROR] Connection timed out. Check hostname and network connection."
        except paramiko.SSHException as e:
            self.ssh_client = None
            return f"[SIFT ERROR] SSH error: {e}"
        except Exception as e:
            self.ssh_client = None
            return f"[SIFT ERROR] An unexpected error occurred: {e}"

    def disconnect(self):
        if self.ssh_client:
            self.ssh_client.close()
            self.ssh_client = None
            self.connection_details = {}
            return "Disconnected from SIFT VM."
        return "Not connected to any SIFT VM."

    def execute_command(self, command, timeout=60):
        if not self.ssh_client:
            return "Not connected to any SIFT VM."

        try:
            stdin, stdout, stderr = self.ssh_client.exec_command(command, timeout=timeout)
            
            # Set a receive timeout on the channel to prevent read() from blocking indefinitely
            channel = stdout.channel
            channel.settimeout(timeout)

            output = stdout.read().decode('utf-8')
            error = stderr.read().decode('utf-8')
            
            if error:
                return f"Error executing command: {error}"
            return output
        except socket.timeout:
            return f"[SIFT ERROR] Command timed out after {timeout} seconds."
        except paramiko.SSHException as e:
            return f"[SIFT ERROR] Command execution failed: {e}"
        except Exception as e:
            return f"[SIFT ERROR] An unexpected error occurred during command execution: {e}"

# Global instance
sift_connector = SIFTConnector()
