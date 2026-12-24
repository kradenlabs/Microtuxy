import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import flash

USB = "USB device 001:003   Allwinner A13     01234567:12345678:11111111:22222222"
VERSION = "AWUSBFEX soc=00001625(A13) 00000001 ver=0001"


class Loader(unittest.TestCase):
    def test_bundle(self):
        files = flash.verify(flash.DIST)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            for name, data in files.items():
                (path / name).write_bytes(data)
            (path / "SHA256SUMS").write_bytes((flash.DIST / "SHA256SUMS").read_bytes())
            (path / "zImage").write_bytes(b"broken")
            with self.assertRaises(ValueError):
                flash.verify(path)

    def test_wrong_device(self):
        for listing in ("", USB + "\n" + USB, USB.replace("A13", "A10")):
            with patch("subprocess.check_output", return_value=listing), self.assertRaises(ValueError):
                flash.detect()
        with patch("subprocess.check_output", side_effect=[USB, "bad"]), self.assertRaises(ValueError):
            flash.detect()

    @patch("sys.argv", ["flash.py", "boot"])
    @patch("subprocess.run")
    def test_boot(self, run):
        for answer, second in [("no", USB), ("CHIP PRO RAM", USB.replace("003", "004"))]:
            with patch("builtins.input", return_value=answer), patch(
                    "subprocess.check_output", side_effect=[USB, VERSION, second, VERSION]
            ), self.assertRaises(ValueError):
                flash.main()
            run.assert_not_called()
        with patch("builtins.input", return_value="CHIP PRO RAM"), patch(
                "subprocess.check_output", side_effect=[USB, VERSION] * 2):
            flash.main()
        run.assert_called_once()
        self.assertEqual(run.call_args.args[0], [
            "sunxi-fel", "-d", "001:003", "uboot", flash.SPL,
            "write", "0x42000000", "zImage", "write", "0x42f00000", flash.DTB,
            "write", "0x43000000", "rootfs.gz", "write", "0x43800000", "boot.scr"])


if __name__ == "__main__":
    unittest.main()
