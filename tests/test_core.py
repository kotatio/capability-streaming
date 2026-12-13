import copy
import json
import tempfile
import unittest
from pathlib import Path

from capstream.core import (CapabilityError, Registry, digest, manifest_digest,
                           parse_json, read_frontmatter, snapshot, verify_file, verify_manifest)


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.skill = self.root / "demo-skill"
        self.skill.mkdir()
        self.main = self.skill / "SKILL.md"
        self.main.write_text("---\nname: demo-skill\ndescription: Review a sample file.\n---\n# Sample\n", encoding="utf-8")
        (self.skill / "references").mkdir()
        self.ref = self.skill / "references" / "sample.md"
        self.ref.write_bytes(b"Sample reference\n")
        self.registry = Registry(self.root / "registry")

    def publish(self):
        return self.registry.publish(self.skill, "1.0.0")

    def test_roundtrip(self):
        pin = self.publish()
        self.assertEqual(self.registry.discover()[0]["digest"], pin)
        self.assertEqual(self.registry.read(pin, "SKILL.md"), self.main.read_bytes())
        self.assertEqual(self.registry.read(pin, "references/sample.md"), self.ref.read_bytes())

    def test_deterministic_idempotent(self):
        self.assertEqual(self.publish(), self.publish())
        self.assertEqual(len(self.registry.discover()), 1)

    def test_immutable_version(self):
        pin = self.publish()
        self.ref.write_text("changed")
        with self.assertRaises(CapabilityError):
            self.publish()
        self.assertEqual(self.registry.discover()[0]["digest"], pin)
        self.assertEqual(self.registry.read(pin, "references/sample.md"), b"Sample reference\n")
        self.assertNotEqual(self.registry.publish(self.skill, "1.0.1"), pin)

    def test_on_demand(self):
        pin = self.publish()
        rec = next(f for f in self.registry.manifest(pin)["files"] if f["path"].startswith("references"))
        (self.registry.root / "blobs" / rec["digest"][7:]).unlink()
        self.assertEqual(len(self.registry.discover()), 1)
        self.assertEqual(self.registry.read(pin, "SKILL.md"), self.main.read_bytes())
        with self.assertRaises(CapabilityError):
            self.registry.read(pin, rec["path"])

    def test_tampered_blob(self):
        pin = self.publish()
        rec = next(f for f in self.registry.manifest(pin)["files"] if f["path"].startswith("references"))
        (self.registry.root / "blobs" / rec["digest"][7:]).write_bytes(b"X" * rec["size"])
        with self.assertRaisesRegex(CapabilityError, "integrity"):
            self.registry.read(pin, rec["path"])

    def test_tampered_manifest(self):
        pin = self.publish()
        m = self.registry.manifest(pin)
        m["frontmatter"]["description"] = "forged"
        (self.registry.root / "manifests" / (pin[7:] + ".json")).write_text(json.dumps(m))
        with self.assertRaisesRegex(CapabilityError, "digest mismatch"):
            self.registry.manifest(pin)

    def test_wrong_frontmatter_even_with_matching_hash(self):
        m, payload = snapshot(self.skill, "1.0.0")
        m["frontmatter"]["description"] = "wrong description"
        with self.assertRaisesRegex(CapabilityError, "frontmatter mismatch"):
            verify_file(m, "SKILL.md", payload["SKILL.md"], manifest_digest(m))

    def test_unlisted_and_traversal(self):
        pin = self.publish()
        for path in ["../secret", "/etc/passwd", "references/../SKILL.md", "references\\sample.md", "other.md", "%2e%2e/file"]:
            with self.subTest(path=path), self.assertRaises(CapabilityError):
                self.registry.read(pin, path)

    def test_bad_digest(self):
        for pin in ["../secret", "sha256:abc", "SHA256:" + "a" * 64]:
            with self.subTest(pin=pin), self.assertRaises(CapabilityError):
                self.registry.manifest(pin)

    def test_symlink(self):
        (self.skill / "leak.md").symlink_to(self.main)
        with self.assertRaisesRegex(CapabilityError, "symlink"):
            self.publish()

    def test_invalid_version_and_name(self):
        for version in ["../1.0.0", "latest", "01.0.0"]:
            with self.subTest(version=version), self.assertRaises(CapabilityError):
                self.registry.publish(self.skill, version)
        self.main.write_text("---\nname: other\ndescription: Test\n---\n")
        with self.assertRaisesRegex(CapabilityError, "directory name"):
            self.publish()

    def test_duplicate_yaml_and_alias(self):
        for content in ["---\nname: demo-skill\nname: other\ndescription: test\n---\n", "---\nname: &x demo-skill\ndescription: *x\n---\n"]:
            with self.subTest(content=content), self.assertRaises(CapabilityError):
                read_frontmatter(content.encode())

    def test_duplicate_json(self):
        with self.assertRaises(CapabilityError):
            parse_json(b'{"a":1,"a":2}')

    def test_case_collision(self):
        m, _ = snapshot(self.skill, "1.0.0")
        m["files"].append({"path":"skill.md", "size":0,"digest":digest(b"")})
        m["files"].sort(key=lambda f:f["path"])
        with self.assertRaisesRegex(CapabilityError, "colliding"):
            verify_manifest(m)

    def test_file_directory_collision(self):
        m, _ = snapshot(self.skill, "1.0.0")
        m["files"].append({"path":"references", "size":0,"digest":digest(b"")})
        m["files"].sort(key=lambda f:f["path"])
        with self.assertRaisesRegex(CapabilityError, "collision"):
            verify_manifest(m)

    def test_invalid_manifest_shape_and_size(self):
        m, _ = snapshot(self.skill, "1.0.0")
        for field in [True, -1, 16*1024*1024+1]:
            copy_m = copy.deepcopy(m)
            copy_m["files"][0]["size"] = field
            with self.subTest(field=field), self.assertRaises(CapabilityError):
                verify_manifest(copy_m)

    def test_published_code_is_never_executed(self):
        marker = self.root / "executed"
        script = self.skill / "run.py"
        script.write_text(f"from pathlib import Path\nPath({str(marker)!r}).touch()\n")
        pin = self.publish()
        self.assertEqual(self.registry.read(pin, "run.py"), script.read_bytes())
        self.assertFalse(marker.exists())

    def test_total_size_limit(self):
        self.ref.write_bytes(b"x" * (16 * 1024 * 1024))
        with self.assertRaises(CapabilityError):
            self.publish()
