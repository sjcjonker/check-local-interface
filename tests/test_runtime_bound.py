import fcntl
import pathlib
import subprocess
import sys
import tempfile
import unittest
import importlib.util
PLUGIN = pathlib.Path(__file__).resolve().parents[1] / 'check_local_interface.py'
spec = importlib.util.spec_from_file_location('check_local_interface', PLUGIN)
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)

class RuntimeTests(unittest.TestCase):
    def test_contended_lock_preserves_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            iface = root / 'eth0'
            (iface / 'statistics').mkdir(parents=True)
            (iface / 'operstate').write_text('up')
            for name in plugin.METRICS.values():
                (iface / 'statistics' / name).write_text('0')
            state = root / 'eth0.json'
            state.write_text('unchanged')
            with (root / 'eth0.lock').open('a+') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                result = subprocess.run([sys.executable, plugin.__file__, 'eth0', '--sysfs', tmp, '--state-dir', tmp], capture_output=True, text=True, timeout=3)
            self.assertEqual(result.returncode, 3)
            self.assertIn('another interface check', result.stdout)
            self.assertEqual(state.read_text(), 'unchanged')
