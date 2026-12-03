"""Read the approved Skill sources and adapt them for the documentation site."""

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
from urllib.parse import unquote


ROOT = Path(__file__).absolute().parents[1]
NAMES = {"math-modeling-library", "math-modeling-review"}
LINK = re.compile(r"(!?)\[([^\]\n]+)\]\(([^)\n]+)\)")
PRIVATE = re.compile(
    r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----"
    r"|\bgh[pousr]_[A-Za-z0-9]{30,}\b|\bgithub_pat_[A-Za-z0-9_]{30,}\b"
    r"|\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}\b"
    r"|(?:[A-Za-z]:[\\/](?:Users|数学建模)[\\/]|file://(?:/[A-Za-z]|[A-Za-z]:|localhost/))"
)


@dataclass(frozen=True)
class Resource:
    path: str
    data: bytes
    digest: str

    @property
    def text(self):
        return self.data.decode("utf-8", errors="replace")

    @property
    def title(self):
        if self.path.endswith(".md"):
            heading = re.search(r"^# +(.+)$", self.text, re.M)
            if heading:
                return heading[1].strip()
        return PurePosixPath(self.path).name


def checksum(data):
    return sha256(data).hexdigest()


def safe_path(relative, root=ROOT):
    if not relative or ":" in relative or "\\" in relative or any(
        part in {"", ".", ".."} for part in relative.split("/")
    ):
        raise ValueError(f"Invalid repository-relative path: {relative}")
    target = root
    for part in (None, *relative.split("/")):
        if part:
            target /= part
        if target.is_symlink() or (hasattr(target, "is_junction") and target.is_junction()):
            raise ValueError(f"Linked release path: {relative}")
    if not target.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Release path escaped repository: {relative}")
    return target


def read_release():
    metadata = json.loads((ROOT / "publication.json").read_text(encoding="utf-8"))
    name = metadata["name"]
    if name not in NAMES or metadata["repository"] != name:
        raise ValueError("Unknown publication target")
    if not re.fullmatch(r"\d+\.\d+\.\d+", metadata["version"]):
        raise ValueError("Invalid release version")
    entries = metadata["files"]
    if not entries:
        raise ValueError("Empty release allowlist")
    seen = set()
    resources = {}
    for entry in entries:
        relative = entry["path"]
        if relative.casefold() in seen:
            raise ValueError(f"Duplicate release resource: {relative}")
        seen.add(relative.casefold())
        data = safe_path(relative).read_bytes()
        digest = checksum(data)
        if digest != entry["sha256"]:
            raise ValueError(f"Review the changed public resource: {relative}")
        resources[relative] = Resource(relative, data, digest)
    return metadata, resources


def write_file(relative, data):
    target = safe_path(relative)
    target.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, bytes):
        target.write_bytes(data)
    else:
        target.write_text(data, encoding="utf-8", newline="\n")


def dump_json(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def chapter_key(file):
    return re.sub(r"(^|/)(\d+)([A-Z]*)_", lambda m: f"{m[1]}{int(m[2]):05d}!{m[3]}!", file)


def page_id(file):
    return "p-" + checksum(file.encode())[:16]


def page_link(file):
    return f"/content/{page_id(file)}.html"


def media_link(file):
    return f"/media/{page_id(file)}{PurePosixPath(file).suffix.lower()}"


def is_media(file):
    return PurePosixPath(file).suffix.lower() in {".png", ".svg", ".pdf"}


def prose_transform(text, transform):
    result = []
    fence = None
    for line in text.split("\n"):
        delimiter = re.match(r"^\s*(" + chr(96) + r"{3,}|~{3,})", line)
        if delimiter:
            marker = delimiter[1]
            if not fence:
                fence = marker
            elif line.strip() == marker and marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
            result.append(line)
        elif fence:
            result.append(line)
        else:
            backtick = chr(96)
            fragments = re.split(rf"({backtick}+[^{backtick}\n]*{backtick}+)", line)
            result.append("".join(part if part.startswith(backtick) else transform(part) for part in fragments))
    return "\n".join(result)


def adapt_markdown(text, file, approved):
    text = re.sub(r"\A---\r?\n.*?\r?\n---\r?\n", "", text, count=1, flags=re.S)
    text = text.replace("\r\n", "\n")

    def rewrite_link(match):
        image, label, target = match.groups()
        if re.match(r"^(https?://|mailto:|#)", target, re.I):
            return match[0]
        path = unquote(target.strip("<>").split("#", 1)[0]).replace("\\", "/")
        resolved = posixpath.normpath(posixpath.join(posixpath.dirname(file), path))
        if resolved not in approved:
            raise ValueError(f"Unapproved link in {file}: {resolved}")
        if image and PurePosixPath(resolved).suffix.lower() not in {".svg", ".png"}:
            raise ValueError(f"Non-image embed in {file}: {resolved}")
        link = media_link(resolved) if is_media(resolved) else page_link(resolved)
        return f"{image}[{label}]({link})"

    def segment(value):
        for interval, delimiter in ((r"\[", "$$"), (r"\]", "$$"), (r"\(", "$"), (r"\)", "$")):
            value = value.replace(interval, delimiter)
        value = re.sub(r"\{\{([^{}\n]+)\}\}", r"&#123;&#123;\1&#125;&#125;", value)
        return LINK.sub(rewrite_link, value)

    return prose_transform(text, segment)


def figure_rows(markdown, approved, directory):
    rows = []
    for line in markdown.splitlines():
        if not line.startswith("|") or re.fullmatch(r"\|[- :|]+", line):
            continue
        cells = [part.strip() for part in line.split("|")[1:-1]]
        if cells and cells[0] == "使用模型或任务":
            continue
        if len(cells) != 4 or not (link := LINK.search(cells[3])):
            raise ValueError("Figure mapping table schema has changed")
        _, group, href = link.groups()
        target = posixpath.normpath(posixpath.join(directory, href))
        if target not in approved:
            raise ValueError(f"Unapproved figure guide: {target}")
        rows.append(dict(
            model=cells[0], figure=cells[1], table=cells[2], group=group,
            condition=cells[3].replace(link[0], "", 1).lstrip("：: ") or group, link=page_link(target),
        ))
    return rows
