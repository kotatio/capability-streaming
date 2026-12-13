from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import CapabilityError, Registry
from .transport import RemoteRegistry, make_server


def main(argv=None):
    parser = argparse.ArgumentParser(prog="capstream", description="Publish and retrieve pinned skill files without executing them.")
    parser.add_argument("--registry", type=Path, default=Path(".capstream"))
    subs = parser.add_subparsers(dest="command", required=True)
    p = subs.add_parser("publish")
    p.add_argument("source", type=Path)
    p.add_argument("--version", required=True)
    subs.add_parser("list")
    for cmd in ("manifest", "read", "remote-manifest", "remote-read"):
        p = subs.add_parser(cmd)
        if cmd.startswith("remote"):
            p.add_argument("--origin", required=True)
        p.add_argument("--pin", required=True, help="independently reviewed sha256 manifest digest")
        if cmd.endswith("read"):
            p.add_argument("path")
    p = subs.add_parser("remote-list")
    p.add_argument("--origin", required=True)
    p = subs.add_parser("serve")
    p.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)
    try:
        registry = RemoteRegistry(args.origin) if args.command.startswith("remote-") else Registry(args.registry)
        if args.command == "publish":
            print(registry.publish(args.source, args.version))
        elif args.command.endswith("list"):
            print(json.dumps(registry.discover(), ensure_ascii=False, indent=2))
        elif args.command.endswith("manifest"):
            print(json.dumps(registry.manifest(args.pin), ensure_ascii=False, indent=2))
        elif args.command.endswith("read"):
            sys.stdout.buffer.write(registry.read(args.pin, args.path))
        elif args.command == "serve":
            with make_server(registry, args.port) as server:
                print(f"Read-only demo registry listening at http://127.0.0.1:{server.server_port}", file=sys.stderr, flush=True)
                server.serve_forever()
        return 0
    except KeyboardInterrupt:
        return 130
    except (CapabilityError, OSError) as exc:
        print(f"capstream: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
