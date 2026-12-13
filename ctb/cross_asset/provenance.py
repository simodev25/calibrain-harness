"""Reproduce code fingerprints from source or a source-less Python bundle."""
from hashlib import sha256
from importlib.util import find_spec
import marshal
from pathlib import Path
from types import CodeType


def _portable(code: CodeType) -> CodeType:
    return code.replace(co_filename="<xasset>",
                        co_consts=tuple(_portable(v) if isinstance(v, CodeType) else v for v in code.co_consts))


def fingerprint(*modules: str) -> str:
    try:
        payload = [Path(__file__).with_name(name + ".py").read_bytes() for name in modules]
    except FileNotFoundError:
        payload = [b"xasset:compiled:v1\0"]
        for name in modules:
            target = f"{__package__}.{name}"
            spec = find_spec(target)
            code = spec.loader.get_code(target) if spec and hasattr(spec.loader, "get_code") else None
            if not isinstance(code, CodeType):
                raise ValueError(f"No reproducible code object for {name}")
            payload.extend([name.encode() + b"\0", marshal.dumps(_portable(code))])
    return sha256(b"".join(payload)).hexdigest()
