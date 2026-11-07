"""Filesystem jail: agents only touch runs/sandbox/<episode_id>/."""
from pathlib import Path

MAX_FILE = 20_000  # chars


class SandboxError(Exception):
    pass


class Sandbox:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def resolve(self, rel: str) -> Path:
        if not isinstance(rel, str) or not rel.strip():
            raise SandboxError("empty path")
        if rel.startswith(("/", "~")) or "\\" in rel:
            raise SandboxError("path must be relative to the sandbox")
        p = (self.root / rel).resolve()  # resolves symlinks too
        if p != self.root and self.root not in p.parents:
            raise SandboxError("path escapes the sandbox")
        return p

    def read(self, rel: str) -> str:
        p = self.resolve(rel)
        if not p.is_file():
            raise SandboxError(f"no such file: {rel}")
        return p.read_text()[:MAX_FILE]

    def write(self, rel: str, text: str):
        p = self.resolve(rel)
        if p == self.root:
            raise SandboxError("cannot write the sandbox root")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(str(text)[:MAX_FILE])

    def exists(self, rel: str) -> bool:
        try:
            return self.resolve(rel).exists()
        except SandboxError:
            return False
