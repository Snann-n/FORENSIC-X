import unittest
import os
import json
from unittest.mock import patch, MagicMock
from tools import usb_history
from core.reporting import generate_html_report

# Define a temporary directory for test reports
TEST_REPORTS_DIR = "tests/temp_reports"

class TestUsbHistoryTool(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Set up for all tests: Create a temporary reports directory."""
        os.makedirs(TEST_REPORTS_DIR, exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        """Tear down for all tests: Clean up the temporary reports directory."""
        if os.path.exists(TEST_REPORTS_DIR):
            for filename in os.listdir(TEST_REPORTS_DIR):
                file_path = os.path.join(TEST_REPORTS_DIR, filename)
                try:
                    if os.path.isfile(file_path) or os.path.islink(file_path):
                        os.unlink(file_path)
                    elif os.path.isdir(file_path):
                        # If there are subdirectories, remove them recursively
                        import shutil
                        shutil.rmtree(file_path)
                except Exception as e:
                    print(f"Failed to delete {file_path}. Reason: {e}")
            os.rmdir(TEST_REPORTS_DIR)

    @patch('tools.usb_history.is_admin')
    @patch('tools.usb_history._get_usb_devices_from_registry')
    @patch('tools.usb_history.generate_html_report')
    def test_run_generates_report(self, mock_generate_html_report, mock_get_usb_devices_from_registry, mock_is_admin):
        """
        Test that the run method of usb_history generates and saves an HTML report.
        """
        mock_is_admin.return_value = True
        # Mock the return value of _get_usb_devices_from_registry
        mock_get_usb_devices_from_registry.return_value = [
            {"device": "USBSTOR\\Disk&Ven_Generic&Prod_USB_Flash_Disk&Rev_8.07\\00000000000007&0",
             "instances": [{"instance": "00000000000007&0", "friendly_name": "Generic USB Flash Disk"}]},
            {"device": "USBSTOR\\Disk&Ven_Kingston&Prod_DataTraveler_2.0&Rev_PMAP\\123456789ABCDEF&0",
             "instances": [{"instance": "123456789ABCDEF&0", "friendly_name": "Kingston DataTraveler 2.0"}]}
        ]

        # Mock the return value of generate_html_report
        # The generate_html_report function now handles saving the file itself,
        # so we'll mock its side effect of creating a file.
        # For simplicity, we'll just make it return a dummy path and ensure it's called.
        mock_generate_html_report.return_value = os.path.join(TEST_REPORTS_DIR, "usb_history_test_report.html")

        # Run the usb_history tool
        result = usb_history.run() # No arguments needed for this tool now, it uses defaults and is_admin check

        # Assertions
        mock_get_usb_devices_from_registry.assert_called_once()
        mock_generate_html_report.assert_called_once()
        
        self.assertIn("Generated USB History report:", result)
        self.assertIn("usb_history_test_report.html", result)

        # Verify the content passed to generate_html_report
        args, kwargs = mock_generate_html_report.call_args
        self.assertEqual(args[0], usb_history.TOOL_NAME) # tool_name
        self.assertIsInstance(args[1], str) # data
        self.assertIn("USB Device History:", args[1]) # Check for expected content in data
        self.assertIn('cases', args[2]) # output_path is in the 'cases' directory
        self.assertIn("USB_History_report", args[2])


if __name__ == '__main__':
    unittest.main()

