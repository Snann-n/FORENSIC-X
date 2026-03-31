# core/data_bus.py
"""
Central Data Bus for FORENSIC X
"""

class DataBus:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DataBus, cls).__new__(cls)
            cls._instance.clear()
        return cls._instance

    def add_evidence(self, tool_name: str, data_type: str, data: list):
        """
        Adds evidence to the data bus.

        Args:
            tool_name: The name of the tool that generated the evidence.
            data_type: The type of data (e.g., "usb_devices", "event_logs").
            data: The evidence to add.
        """
        if data_type not in self.evidence:
            self.evidence[data_type] = []
        
        self.evidence[data_type].extend(data)
        print(f"[DataBus] Added {len(data)} items of type '{data_type}' from tool '{tool_name}'.")

    def get_evidence(self, data_type: str) -> list:
        """
        Retrieves evidence from the data bus.

        Args:
            data_type: The type of data to retrieve.

        Returns:
            A list of evidence items.
        """
        return self.evidence.get(data_type, [])

    def clear(self):
        """Clears all evidence from the data bus."""
        self.evidence = {}
        print("[DataBus] Evidence cleared.")

# Instantiate the singleton
data_bus = DataBus()
