# tools/sift/sleuthkit_wrapper.py
import json
from core.sift_connector import sift_connector

class SleuthkitWrapper:
    def __init__(self):
        self.sift_connector = sift_connector

    def _run_sift_command(self, command: str):
        if not self.sift_connector.ssh_client:
            return {"error": "Not connected to SIFT VM. Please connect first."}
        
        result = self.sift_connector.execute_command(command)
        if result.startswith("Error"):
            return {"error": result}
        return result

    def list_partitions(self, image_path: str):
        """
        Runs 'mmls' to list partitions in a disk image.
        Returns parsed JSON output.
        """
        command = f"mmls -J {image_path}"
        raw_output = self._run_sift_command(command)
        
        if isinstance(raw_output, dict) and "error" in raw_output:
            return raw_output
        
        try:
            # mmls -J produces JSON output
            data = json.loads(raw_output)
            partitions = []
            for item in data.get('partitions', []):
                partitions.append({
                    "addr": item.get('addr'),
                    "start": item.get('start'),
                    "len": item.get('len'),
                    "description": item.get('descr'),
                    "flag": item.get('flag')
                })
            return partitions
        except json.JSONDecodeError as e:
            return {"error": f"Failed to parse mmls JSON output: {e}\nRaw output: {raw_output}"}
        except Exception as e:
            return {"error": f"An unexpected error occurred during mmls parsing: {e}"}

    def list_filesystem(self, image_path: str, inode='root', partition_offset=0):
        """
        Runs 'fls' to list the contents of a directory in a filesystem image.
        Parses output into a list of dictionaries.
        """
        # fls options: -r (recursive), -l (long format), -d (directories only), -f (files only), -p (full path)
        # We want -l to get details, -i for inode (if not root)
        command = f"fls -r -l -o {partition_offset} {image_path} {inode}"
        raw_output = self._run_sift_command(command)

        if isinstance(raw_output, dict) and "error" in raw_output:
            return raw_output
        
        filesystem_entries = []
        for line in raw_output.splitlines():
            # Example fls output:
            # r/r 130:    some_file.txt
            # d/d 131:    some_directory
            parts = line.strip().split('\t')
            if len(parts) >= 2:
                inode_type_part = parts[0].strip()
                name_inode_part = parts[1].strip()

                inode = name_inode_part.split(':', 1)[0].strip()
                name = name_inode_part.split(':', 1)[1].strip()
                
                entry_type = 'unknown'
                if 'd' in inode_type_part.lower():
                    entry_type = 'dir'
                elif 'r' in inode_type_part.lower():
                    entry_type = 'file'

                filesystem_entries.append({
                    "inode": inode,
                    "type": entry_type,
                    "name": name
                })
        return filesystem_entries

    def extract_file(self, image_path: str, inode: str, output_dir: str = "/tmp"):
        """
        Runs 'icat' to extract a file from a filesystem image.
        Returns the content of the file.
        """
        # For simplicity, icat will output to stdout, which is captured.
        # For actual file recovery, we'd transfer the file.
        command = f"icat {image_path} {inode}"
        raw_output = self._run_sift_command(command)

        if isinstance(raw_output, dict) and "error" in raw_output:
            return raw_output
        
        return raw_output # Returns content as string

    def list_filesystem_details(self, image_path: str, partition_offset=0):
        """
        Runs 'fsstat' to get details about a filesystem.
        Returns formatted string output.
        """
        command = f"fsstat -o {partition_offset} {image_path}"
        raw_output = self._run_sift_command(command)
        
        if isinstance(raw_output, dict) and "error" in raw_output:
            return raw_output
        
        return raw_output

    def recover_deleted(self, image_path: str, inode: str, output_path: str, partition_offset=0):
        """
        Runs 'tsk_recover' to recover a deleted file from a filesystem image.
        """
        command = f"tsk_recover -o {partition_offset} {image_path} {inode} {output_path}"
        raw_output = self._run_sift_command(command)
        
        if isinstance(raw_output, dict) and "error" in raw_output:
            return raw_output
        
        return raw_output
