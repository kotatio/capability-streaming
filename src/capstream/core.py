"""Content-addressed, local-first skill distribution. Never executes skill content."""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

import yaml

MAX_FILES = 512
MAX_BYTES = 16 * 1024 * 1024
MAX_MANIFEST = 1024 * 1024
MAX_SKILL = 256 * 1024
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
VERSION = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\Z")
SHA = re.compile(r"sha256:[0-9a-f]{64}\Z")
SEGMENT = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}\Z")


class CapabilityError(ValueError):
    """Invalid or unverifiable capability data."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise CapabilityError(message)


def canonical_json(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (ValueError, TypeError, RecursionError) as exc:
        raise CapabilityError("invalid canonical JSON data") from exc


def digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def hex_digest(value: str) -> str:
    require(isinstance(value, str) and SHA.fullmatch(value) is not None, "invalid SHA-256 digest")
    return value[7:]


def validate_name(value: str) -> None:
    require(isinstance(value, str) and len(value) <= 64 and NAME.fullmatch(value) is not None, "invalid skill name")


def validate_version(value: str) -> None:
    require(isinstance(value, str) and len(value) <= 64 and VERSION.fullmatch(value) is not None, "expected version MAJOR.MINOR.PATCH")


def validate_path(value: str) -> None:
    require(isinstance(value, str) and 0 < len(value) <= 512, "invalid file path")
    parts = value.split("/")
    require(len(parts) <= 16 and all(SEGMENT.fullmatch(p) and not p.endswith(".") for p in parts), "unsafe file path")
    # Avoid portable filesystem aliases and reserved Windows device names.
    devices = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
    require(not any(p.split(".")[0].upper() in devices for p in parts), "reserved file path")


class _UniqueLoader(yaml.SafeLoader):
    pass


def _mapping(loader, node, deep=False):
    out = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        require(isinstance(key, str) and key not in out, "invalid or duplicate YAML key")
        out[key] = loader.construct_object(value_node, deep=deep)
    return out


_UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


def read_frontmatter(raw: bytes) -> dict:
    require(len(raw) <= MAX_SKILL, "SKILL.md exceeds size limit")
    try:
        lines = raw.decode("utf-8").splitlines()
        require(bool(lines) and lines[0] == "---", "missing YAML frontmatter")
        end = lines.index("---", 1)
        content = "\n".join(lines[1:end])
        require(len(content.encode("utf-8")) <= 16 * 1024, "frontmatter exceeds size limit")
        # No aliases/anchors/tags: avoids alias expansion and non-portable YAML.
        for token in yaml.scan(content):
            require(not isinstance(token, (yaml.tokens.AliasToken, yaml.tokens.AnchorToken, yaml.tokens.TagToken)), "YAML aliases, anchors and explicit tags are unsupported")
        meta = yaml.load(content, Loader=_UniqueLoader)
    except (UnicodeError, ValueError, yaml.YAMLError, RecursionError) as exc:
        raise CapabilityError(f"invalid SKILL.md frontmatter: {exc}") from exc
    validate_frontmatter(meta)
    return meta


def validate_frontmatter(meta: Any) -> None:
    require(isinstance(meta, dict), "frontmatter must be a mapping")
    validate_name(meta.get("name"))
    desc = meta.get("description")
    require(isinstance(desc, str) and 0 < len(desc) <= 1024 and bool(desc.strip()), "invalid description")
    # Deliberately conservative profile: only string values and string metadata map.
    for k, v in meta.items():
        require(isinstance(k, str), "invalid frontmatter key")
        if k == "metadata":
            require(isinstance(v, dict) and all(isinstance(a, str) and isinstance(b, str) for a, b in v.items()), "metadata must map strings to strings")
        else:
            require(isinstance(v, str), "frontmatter values must be strings")
    if "compatibility" in meta:
        require(0 < len(meta["compatibility"]) <= 500, "invalid compatibility field")
    require(len(canonical_json(meta)) <= 32 * 1024, "frontmatter exceeds manifest limit")


def manifest_digest(manifest: dict) -> str:
    return digest(canonical_json(manifest))


def verify_manifest(manifest: Any, expected: str | None = None) -> str:
    require(isinstance(manifest, dict) and set(manifest) == {"schema", "name", "version", "frontmatter", "files"}, "invalid manifest fields")
    require(manifest["schema"] == "capstream/1", "unsupported manifest schema")
    validate_name(manifest["name"])
    validate_version(manifest["version"])
    validate_frontmatter(manifest["frontmatter"])
    require(manifest["frontmatter"]["name"] == manifest["name"], "frontmatter name mismatch")
    files = manifest["files"]
    require(isinstance(files, list) and 0 < len(files) <= MAX_FILES, "invalid file count")
    paths, total = [], 0
    for item in files:
        require(isinstance(item, dict) and set(item) == {"path", "digest", "size"}, "invalid file entry")
        validate_path(item["path"])
        hex_digest(item["digest"])
        require(type(item["size"]) is int and 0 <= item["size"] <= MAX_BYTES, "invalid file size")
        paths.append(item["path"])
        total += item["size"]
    require(paths == sorted(paths), "files must be sorted by path")
    folded = {p.casefold() for p in paths}
    require(len(folded) == len(paths), "duplicate or case-colliding file path")
    require(all(not any("/".join(p.split("/")[:i]).casefold() in folded for i in range(1, len(p.split("/")))) for p in paths), "file/directory path collision")
    require("SKILL.md" in paths and total <= MAX_BYTES, "missing SKILL.md or bundle exceeds limit")
    require(next(f["size"] for f in files if f["path"] == "SKILL.md") <= MAX_SKILL, "SKILL.md exceeds size limit")
    data = canonical_json(manifest)
    require(len(data) <= MAX_MANIFEST, "manifest exceeds size limit")
    actual = digest(data)
    if expected is not None:
        hex_digest(expected)
        require(actual == expected, "manifest digest mismatch")
    return actual


def verify_file(manifest: dict, path: str, data: bytes, expected: str) -> bytes:
    verify_manifest(manifest, expected)
    validate_path(path)
    record = next((f for f in manifest["files"] if f["path"] == path), None)
    require(record is not None, "file not in approved manifest")
    require(len(data) == record["size"] and digest(data) == record["digest"], "file integrity mismatch")
    if path == "SKILL.md":
        require(read_frontmatter(data) == manifest["frontmatter"], "SKILL.md frontmatter mismatch")
    return data


def parse_json(raw: bytes) -> Any:
    def unique(pairs):
        out = {}
        for k, v in pairs:
            require(k not in out, "duplicate JSON key")
            out[k] = v
        return out
    try:
        return json.loads(raw, object_pairs_hook=unique, parse_constant=lambda x: (_ for _ in ()).throw(CapabilityError("non-finite JSON value")))
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise CapabilityError("invalid JSON") from exc


def read_bounded(path: Path, limit: int) -> bytes:
    require(not path.is_symlink() and path.is_file(), "not a regular file")
    with path.open("rb") as f:
        data = f.read(limit + 1)
    require(len(data) <= limit, "file exceeds size limit")
    return data


def snapshot(source: Path, version: str) -> tuple[dict, dict[str, bytes]]:
    validate_version(version)
    require(not source.is_symlink() and source.is_dir(), "skill source must be a directory")
    validate_name(source.name)
    payload = {}
    total = 0
    for root, dirs, files in os.walk(source, followlinks=False):
        for name in dirs + files:
            path = Path(root) / name
            require(not path.is_symlink(), "symlinks are not supported")
            validate_path(path.relative_to(source).as_posix())
        for name in files:
            path = Path(root) / name
            raw = read_bounded(path, MAX_BYTES - total)
            total += len(raw)
            payload[path.relative_to(source).as_posix()] = raw
            require(len(payload) <= MAX_FILES, "too many files")
    require("SKILL.md" in payload, "missing SKILL.md")
    meta = read_frontmatter(payload["SKILL.md"])
    require(meta["name"] == source.name, "skill directory name must match frontmatter")
    manifest = {"schema": "capstream/1", "name": source.name, "version": version, "frontmatter": meta,
                "files": [{"path": p, "digest": digest(b), "size": len(b)} for p, b in sorted(payload.items())]}
    verify_manifest(manifest)
    return manifest, payload


def immutable_write(path: Path, data: bytes) -> None:
    """Atomic create, or verify identical existing bytes. Trusted local filesystem."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".pending-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(temp, path)
        except FileExistsError:
            require(read_bounded(path, len(data)) == data, "immutable object or version already exists with different bytes")
    finally:
        os.unlink(temp)


class Registry:
    """Local registry. Treat its root as trusted storage owned by the operator."""
    def __init__(self, root: str | Path):
        self.root = Path(root)

    def publish(self, source: str | Path, version: str) -> str:
        manifest, payload = snapshot(Path(source), version)
        pin = manifest_digest(manifest)
        for raw in payload.values():
            immutable_write(self.root / "blobs" / hex_digest(digest(raw)), raw)
        immutable_write(self.root / "manifests" / (hex_digest(pin) + ".json"), canonical_json(manifest))
        # Ref written last; a conflicting version cannot overwrite a published ref.
        immutable_write(self.root / "refs" / manifest["name"] / (version + ".json"), canonical_json({"digest": pin}))
        return pin

    def manifest(self, pin: str) -> dict:
        raw = read_bounded(self.root / "manifests" / (hex_digest(pin) + ".json"), MAX_MANIFEST)
        manifest = parse_json(raw)
        verify_manifest(manifest, pin)
        return manifest

    def discover(self) -> list[dict]:
        entries = []
        for path in sorted((self.root / "refs").glob("*/*.json")):
            validate_name(path.parent.name)
            validate_version(path.stem)
            ref = parse_json(read_bounded(path, 1024))
            require(isinstance(ref, dict) and set(ref) == {"digest"}, "invalid registry ref")
            pin = ref["digest"]
            m = self.manifest(pin)
            require(m["name"] == path.parent.name and m["version"] == path.stem, "registry ref mismatch")
            entries.append({"name": m["name"], "version": m["version"], "description": m["frontmatter"]["description"], "digest": pin})
        return entries

    def read(self, pin: str, path: str) -> bytes:
        manifest = self.manifest(pin)
        validate_path(path)
        record = next((f for f in manifest["files"] if f["path"] == path), None)
        require(record is not None, "file not in approved manifest")
        raw = read_bounded(self.root / "blobs" / hex_digest(record["digest"]), record["size"])
        return verify_file(manifest, path, raw, pin)
