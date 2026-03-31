import unittest
import os
import json
from unittest.mock import patch, MagicMock
from tools import image_steganalysis
from core.reporting import generate_html_report
from PIL import Image

# Define a temporary directory for test reports
TEST_REPORTS_DIR = "tests/temp_reports"

class TestImageSteganalysisTool(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Set up for all tests: Create a temporary reports directory."""
        os.makedirs(TEST_REPORTS_DIR, exist_ok=True)
        # Create a dummy image for testing
        cls.dummy_image_path = os.path.join(TEST_REPORTS_DIR, "dummy.png")
        img = Image.new('RGB', (10, 10), color = 'red')
        img.save(cls.dummy_image_path)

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
                        import shutil
                        shutil.rmtree(file_path)
                except Exception as e:
                    print(f"Failed to delete {file_path}. Reason: {e}")
            os.rmdir(TEST_REPORTS_DIR)

    @patch('tools.image_steganalysis.Image.open')
    @patch('tools.image_steganalysis.generate_html_report')
    def test_run_extract_detect_actions(self, mock_generate_html_report, mock_image_open):
        """
        Test the 'extract' and 'detect' actions of the Image Steganalysis tool.
        """
        # --- Mock Image Data for 'extract' action ---
        mock_img_instance = MagicMock()
        mock_img_instance.mode = 'RGB'
        # Create pixel data with a hidden message "HI" + terminator
        message_to_hide = "HI"
        binary_message_with_terminator = ''.join(format(ord(char), '08b') for char in message_to_hide) + '1111111111111110'
        
        # Original pixel values (arbitrary, ensure enough pixels for the message)
        # Adjusted to have a more random distribution of LSBs for detect test
        original_pixels = [
            (10, 21, 30), (41, 50, 61), (70, 81, 90), (101, 110, 121),
            (130, 141, 150), (161, 170, 181), (190, 201, 210), (221, 230, 241),
            (10, 20, 30), (40, 50, 60), (70, 80, 90), (100, 110, 120),
            (10, 20, 30), (40, 50, 60), (70, 80, 90), (100, 110, 120), # Add more to be safe
        ]
        
        stego_pixels = list(original_pixels)
        data_index = 0
        
        for i in range(len(stego_pixels)):
            pixel = list(stego_pixels[i])
            for j in range(3): # Iterate over R, G, B channels
                if data_index < len(binary_message_with_terminator):
                    pixel[j] = pixel[j] & ~1 | int(binary_message_with_terminator[data_index])
                    data_index += 1
            stego_pixels[i] = tuple(pixel)
            if data_index >= len(binary_message_with_terminator):
                break

        mock_img_instance.getdata.return_value = stego_pixels
        mock_img_instance.size = (100, 100) # Ensure size is large enough for pixels
        mock_image_open.return_value = mock_img_instance
        
        mock_generate_html_report.return_value = os.path.join(TEST_REPORTS_DIR, "image_steganalysis_report.html")

        # --- Test 'extract' action ---
        args_extract = {
            "image_path": self.dummy_image_path,
            "action": "extract",
            "output_path": os.path.join(TEST_REPORTS_DIR, "extracted_message.txt")
        }
        result_extract = image_steganalysis.run(**args_extract)

        mock_image_open.assert_called_with(self.dummy_image_path)
        self.assertIn("Extracted Message: HI", result_extract)
        self.assertIn("Extracted message saved to:", result_extract)
        self.assertIn("extracted_message.txt", result_extract)
        self.assertIn("Report generated at:", result_extract)
        self.assertIn("image_steganalysis_report.html", result_extract)
        
        # Verify generate_html_report call for 'extract'
        args, kwargs = mock_generate_html_report.call_args
        self.assertEqual(args[0], image_steganalysis.TOOL_NAME) # tool_name
        self.assertIsInstance(args[1], str) # data is a string
        self.assertIn("Extracted Message: HI", args[1]) # Check for expected content in data
        self.assertIn('cases', args[2]) # output_path is in the 'cases' directory
        self.assertIn("Image_Steganalysis_report", args[2])
        
        mock_generate_html_report.reset_mock() # Reset mock for next action


        # --- Test 'detect' action ---
        # For detect, let's create a more 'random' LSB pattern by mocking getdata with original_pixels
        mock_img_instance.getdata.return_value = original_pixels # No message hidden
        mock_image_open.return_value = mock_img_instance

        args_detect = {
            "image_path": self.dummy_image_path,
            "action": "detect"
        }
        result_detect = image_steganalysis.run(**args_detect)

        mock_image_open.assert_called_with(self.dummy_image_path)
        self.assertIn("[TOOL INFO] - No obvious LSB steganography patterns detected (based on basic randomness check).", result_detect)
        self.assertIn("Report generated at:", result_detect)
        
        # Verify generate_html_report call for 'detect'
        args, kwargs = mock_generate_html_report.call_args
        self.assertEqual(args[0], image_steganalysis.TOOL_NAME) # tool_name
        self.assertIsInstance(args[1], str) # data is a string
        self.assertIn("No obvious LSB steganography patterns detected", args[1]) # Check for expected content in data
        self.assertIn('cases', args[2]) # output_path is in the 'cases' directory
        self.assertIn("Image_Steganalysis_report", args[2])

if __name__ == '__main__':
    unittest.main()