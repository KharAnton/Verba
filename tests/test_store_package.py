import importlib.util
import unittest
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "scripts" / "prepare_store_package.py"
spec = importlib.util.spec_from_file_location("prepare_store_package", path)
package = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package)


class StorePackageTests(unittest.TestCase):
    def test_store_version(self):
        self.assertEqual(package.package_version("1.1.1"), "1.1.1.0")
        for value in ("0.1.0", "1.1.1.1", "1.65536.0", "1.2.3rc1"):
            with self.assertRaises(ValueError):
                package.package_version(value)

    def test_manifest_identity_is_exact_and_xml_escaped(self):
        tree = package.make_manifest("1234.Verba", "CN=12345678", "A & B", "Verba", "1.1.1")
        ns = {"f": package.F, "u": package.U, "r": package.R}
        self.assertEqual(tree.find("f:Identity", ns).attrib, {
            "Name": "1234.Verba", "Publisher": "CN=12345678", "Version": "1.1.1.0",
            "ProcessorArchitecture": "x64",
        })
        self.assertEqual(tree.find("f:Properties/f:PublisherDisplayName", ns).text, "A & B")
        self.assertEqual(tree.find("f:Applications/f:Application", ns).get("EntryPoint"),
                         "Windows.FullTrustApplication")
        self.assertEqual(tree.find("f:Capabilities/r:Capability", ns).get("Name"), "runFullTrust")

    def test_invalid_identity_is_rejected(self):
        with self.assertRaises(ValueError):
            package.make_manifest("bad name", "CN=Test", "Test", "Verba", "1.1.1")
        with self.assertRaises(ValueError):
            package.make_manifest("Test.Verba", "not a publisher", "Test", "Verba", "1.1.1")


if __name__ == "__main__":
    unittest.main()
