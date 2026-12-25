import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import mtc

class AppTests(unittest.TestCase):
    def test_command_names(self):
        for filename in ('demo.mtx','demo.rs.mtx','demo.py.mtx','demo.micro.py.mtx'):
            self.assertEqual(mtc.command_name(filename),'demo')
        with patch.object(mtc,'guest',return_value=False), self.assertRaises(ValueError):
            mtc.cmndio('/apps/hello.py.mtx')

    def test_examples(self):
        for name, kind in [('hello.rs',mtc.RUST), ('hello.py',mtc.PY), ('blink.micro.py',mtc.MICRO)]:
            file = 'apps/' + name + '.mtx'
            self.assertEqual(mtc.read_app(file)[0],kind)
            self.assertTrue(Path(file).read_bytes().startswith(mtc.MAGIC))

    def test_host_refuses_before_reading(self):
        with patch.object(mtc,'guest',return_value=False), patch.object(mtc,'read_app') as read:
            with self.assertRaisesRegex(ValueError,'outside Microtuxy'):
                mtc.run('anything.mtx',[])
            read.assert_not_called()

    def test_corruption_and_overwrites(self):
        blob=Path('apps/hello.py.mtx').read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'damaged.mtx'
            for data in (blob[:8],blob[:-1],blob+b'x',blob[:-1]+bytes([blob[-1]^1])):
                f.write_bytes(data)
                with self.assertRaises(ValueError):
                    mtc.read_app(str(f))
            with self.assertRaises(ValueError):
                mtc.build('demo.py',str(f))
