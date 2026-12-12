import tempfile
import unittest
from pathlib import Path

from jarvis_storage import (
    JarvisStorage, OwnerAccessRequired, StorageError,
    _decrypt_bytes, _encrypt_bytes,
)


class VaultCryptoTests(unittest.TestCase):
    def test_round_trip(self):
        encrypted = _encrypt_bytes(b"Jarvis secret project", "correct horse battery")
        self.assertNotEqual(encrypted, b"Jarvis secret project")
        self.assertEqual(_decrypt_bytes(encrypted, "correct horse battery"), b"Jarvis secret project")

    def test_wrong_password_is_rejected(self):
        encrypted = _encrypt_bytes(b"secret", "right")
        with self.assertRaises(StorageError):
            _decrypt_bytes(encrypted, "wrong")

    def test_tampering_is_rejected(self):
        encrypted = bytearray(_encrypt_bytes(b"secret", "password"))
        encrypted[-1] ^= 1
        with self.assertRaises(StorageError):
            _decrypt_bytes(bytes(encrypted), "password")

    def test_unknown_format_is_rejected(self):
        with self.assertRaises(StorageError):
            _decrypt_bytes(b"not-a-jarvis-container", "password")


class OwnerGateTests(unittest.TestCase):
    def test_owner_gate_blocks_operations(self):
        service = JarvisStorage(lambda: False)
        with self.assertRaises(OwnerAccessRequired):
            service.list_buckets()

    def test_local_file_round_trip_without_overwriting_original(self):
        service = JarvisStorage(lambda: True)
        with tempfile.TemporaryDirectory() as directory:
            original = Path(directory) / "notes.txt"
            original.write_text("classified", encoding="utf-8")
            encrypted = service.encrypt_file(original, "secret-pass")
            self.assertTrue(encrypted.exists())
            self.assertEqual(original.read_text(encoding="utf-8"), "classified")
            decrypted = service.decrypt_file(encrypted, "secret-pass", Path(directory) / "restored.txt")
            self.assertEqual(decrypted.read_text(encoding="utf-8"), "classified")

    def test_folder_round_trip(self):
        service = JarvisStorage(lambda: True)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "Project"
            root.mkdir()
            (root / "readme.txt").write_text("hello", encoding="utf-8")
            (root / "empty").mkdir()
            encrypted = service.encrypt_folder(root, "secret-pass")
            restored = service.decrypt_folder(encrypted, "secret-pass", Path(directory) / "Restored")
            self.assertEqual((restored / "readme.txt").read_text(encoding="utf-8"), "hello")
            self.assertTrue((restored / "empty").is_dir())


if __name__ == "__main__":
    unittest.main()
