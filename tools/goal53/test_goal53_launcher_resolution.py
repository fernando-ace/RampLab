"""Exercise launcher package selection without starting Unreal."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
LAUNCHER = ROOT / "tools/goal53/launch_goal53_live_demo.ps1"


@unittest.skipUnless(os.name == "nt", "PowerShell launcher requires Windows")
class LauncherResolutionTest(unittest.TestCase):
    def test_package_selection(self):
        with tempfile.TemporaryDirectory(prefix="ramplab-launcher-test-") as directory:
            root = Path(directory)
            script = root / "tools/goal53" / LAUNCHER.name
            script.parent.mkdir(parents=True)
            shutil.copy2(LAUNCHER, script)

            def resolve(*args):
                return subprocess.run(
                    ["powershell", "-NoProfile", "-File", str(script), "-ResolveOnly", *args],
                    capture_output=True, text=True, check=False,
                )

            self.assertNotEqual(resolve().returncode, 0)
            paths = []
            for name in ("goal53-frontage-shipping-v807", "goal53-presenter-shipping-local",
                         "goal53-scroll-shipping-v838",
                         "goal53-hero-shipping-v839",
                         "goal53-haze-shipping-v840",
                         "goal53-telemetry-shipping-v842",
                         "goal53-fuel-shipping-v845",
                         "goal53-dual-nose-shipping-v846",
                         "goal53-pearl-shipping-v847",
                         "goal53-regional-v850d-stage",
                         "goal53-remote-aircraft-shipping-v851",
                         "goal53-apron-ready-v856",
                         "goal53-continuous-apron-v857",
                         "goal53-civic-terminal-v860",
                         "goal53-terminal-parking-v861",
                         "goal53-panorama-v870",
                         "goal53-service-pose-v873",
                         "goal53-snapshot-interpolation-v876",
                         "goal53-glazing-v879",
                         "goal53-live-demo-package", "goal53-recovery-hud-v984"):
                path = root / "artifacts" / name / "Windows/RampLabViewer.exe"
                path.parent.mkdir(parents=True)
                path.touch()
                paths.append(path)
                result = resolve()
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(str(path), result.stdout)

            result = resolve("-Executable", str(paths[0]))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(str(paths[0]), result.stdout)
            self.assertNotEqual(resolve("-Executable", str(root / "missing.exe")).returncode, 0)


if __name__ == "__main__":
    unittest.main()
