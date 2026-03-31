
import unittest
import hashlib
import os
import tempfile
import shutil

# Import the function to be tested
from tools.file_hash_generator import run as run_hash_generator

class TestFileHashGenerator(unittest.TestCase):

    def setUp(self):
        # Create a temporary directory for test files
        self.test_dir = tempfile.mkdtemp()
        # Create a dummy file with known content
        self.test_file_content = "This is a test file for hashing."
        self.test_file_path = os.path.join(self.test_dir, "test_file.txt")
        with open(self.test_file_path, "w") as f:
            f.write(self.test_file_content)

        # Expected hashes for the test file content
        self.expected_hashes = {
            "sha256": hashlib.sha256(self.test_file_content.encode()).hexdigest(),
            "md5": hashlib.md5(self.test_file_content.encode()).hexdigest(),
            "sha1": hashlib.sha1(self.test_file_content.encode()).hexdigest(),
        }

    def tearDown(self):
        # Clean up the temporary directory
        shutil.rmtree(self.test_dir)

    def test_default_sha256(self):
        # Test default behavior (SHA256)
        args = {"file_path": self.test_file_path}
        result = run_hash_generator(args)
        
        # Expected output format: "SHA256 Hash for: test_file.txt\n========================================\n<hash>\n"
        expected_output_prefix = "SHA256 Hash for: test_file.txt\n========================================\n"
        self.assertTrue(result.startswith(expected_output_prefix))
        self.assertIn(self.expected_hashes["sha256"], result)

    def test_md5_algorithm(self):
        # Test MD5 algorithm
        args = {"file_path": self.test_file_path, "algorithm": "md5"}
        result = run_hash_generator(args)
        
        expected_output_prefix = "MD5 Hash for: test_file.txt\n========================================\n"
        self.assertTrue(result.startswith(expected_output_prefix))
        self.assertIn(self.expected_hashes["md5"], result)

    def test_sha1_algorithm(self):
        # Test SHA1 algorithm
        args = {"file_path": self.test_file_path, "algorithm": "sha1"}
        result = run_hash_generator(args)
        
        expected_output_prefix = "SHA1 Hash for: test_file.txt\n========================================\n"
        self.assertTrue(result.startswith(expected_output_prefix))
        self.assertIn(self.expected_hashes["sha1"], result)

    def test_invalid_file_path(self):
        # Test with a non-existent file path
        args = {"file_path": "non_existent_file.txt"}
        result = run_hash_generator(args)
        self.assertEqual(result, "Please provide a valid file path. Usage: generate hash for <file_path> [algorithm]")

    def test_unsupported_algorithm(self):
        # Test with an unsupported algorithm
        args = {"file_path": self.test_file_path, "algorithm": "unsupported_algo"}
        result = run_hash_generator(args)
        # The exact message might vary based on hashlib.algorithms_available, so we check for a substring
        self.assertIn("Unsupported hash algorithm: unsupported_algo. Available algorithms:", result)

    def test_large_file_hashing(self):
        # Test with a larger file to ensure chunking works
        large_file_content = "A" * (1024 * 1024) # 1MB file
        large_file_path = os.path.join(self.test_dir, "large_test_file.txt")
        with open(large_file_path, "w") as f:
            f.write(large_file_content)

        expected_sha256_large = hashlib.sha256(large_file_content.encode()).hexdigest()
        
        args = {"file_path": large_file_path}
        result = run_hash_generator(args)

        expected_output_prefix = "SHA256 Hash for: large_test_file.txt\n========================================\n"
        self.assertTrue(result.startswith(expected_output_prefix))
        self.assertIn(expected_sha256_large, result)

if __name__ == '__main__':
    unittest.main()
