"""Verify public source boundaries, the rendered website, and Skill ZIP."""

import argparse
from html.parser import HTMLParser
import json
from pathlib import PurePosixPath
import re
import subprocess
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

from publication import PRIVATE, ROOT, checksum, is_media, media_link, page_id, read_release, safe_path


WEB_ROOT_FILES = {
    "README.md", "CHANGELOG.md", "publication.json", "package.json", "package-lock.json",
    ".gitignore", ".gitattributes", "docs/index.md", "docs/guide.md", "docs/about.md",
    "docs/figures.md", "docs/methods.md",
}


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.links = []
        self.anchors = set()
        self.formulas = 0
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in {"href", "src"} and value:
                self.links.append(value)
            if key == "id":
                self.anchors.add(value)
        self.formulas += tag == "mjx-container"


def check_source(release, resources):
    skill = resources["SKILL.md"].text
    if not skill.startswith(f"---\nname: {release['name']}\n") or "\ndescription:" not in skill:
        raise ValueError("Invalid Skill metadata")
    if not {"LICENSE", "LICENSE-DOCS", "LICENSES.md", "agents/openai.yaml"} <= resources.keys():
        raise ValueError("Missing Skill licenses or metadata")
    for resource in resources.values():
        if PRIVATE.search(resource.text):
            raise ValueError(f"Potential private information: {resource.path}")
    allowed = resources.keys() | WEB_ROOT_FILES
    for path in tracked_files():
        if path not in allowed and not path.startswith(("docs/.vitepress/", "web-tools/", ".github/workflows/")):
            raise ValueError(f"Unexpected tracked file: {path}")
        if path not in resources and re.search(r"node_modules|/dist/|\.env(?:\.|$)|\.(?:pdf|xlsx|csv|docx|png|jpg|zip)$", path, re.I):
            raise ValueError(f"Unexpected tracked binary or build output: {path}")
        if PRIVATE.search(safe_path(path).read_text(encoding="utf-8", errors="replace")):
            raise ValueError(f"Potential private information in tracked file: {path}")
    print(f"Public boundary checked for {len(resources)} Skill resources.")


def tracked_files():
    if not (ROOT / ".git").exists():
        return []
    command = ["git", "-c", f"safe.directory={ROOT.as_posix()}", "ls-files", "-z"]
    output = subprocess.check_output(command, cwd=ROOT).decode("utf-8")
    return [path for path in output.split("\0") if path]


def check_built(release, resources):
    base = f"/{release['repository']}/"
    output = safe_path("docs/.vitepress/dist")
    pages = {}
    for path in output.rglob("*.html"):
        text = path.read_text(encoding="utf-8")
        if "data-mjx-error=" in text or PRIVATE.search(text):
            raise ValueError(f"Formula rendering or local path error: {path.relative_to(output)}")
        pages[path.resolve()] = Page(text)
    expected_pages = {f"content/{page_id(path)}.html" for path in resources}
    if not expected_pages <= {path.relative_to(output).as_posix() for path in pages}:
        raise ValueError("One or more approved pages are absent")
    count = 0
    for source, page in pages.items():
        for href in page.links:
            parts = urlsplit(href)
            if parts.scheme or parts.netloc or not parts.path:
                continue
            target = unquote(parts.path)
            if target.startswith("/"):
                if not target.startswith(base):
                    raise ValueError(f"Link uses wrong site base: {target}")
                candidate = output / target[len(base):]
            else:
                candidate = source.parent / target
            candidate = candidate.resolve()
            if not candidate.is_relative_to(output):
                raise ValueError("Built link escapes site directory")
            if candidate.is_dir():
                candidate /= "index.html"
            if not candidate.is_file():
                raise ValueError(f"Broken page link in {source.relative_to(output)}: {href}")
            if candidate.name in {"methods.html", "catalog.html"} and parts.fragment:
                if unquote(parts.fragment) not in pages[candidate].anchors:
                    raise ValueError(f"Broken directory anchor: {href}")
            count += 1
    for path, resource in resources.items():
        if is_media(path) and checksum((output / media_link(path).lstrip("/")).read_bytes()) != resource.digest:
            raise ValueError(f"Media digest differs: {path}")
    archive = check_archive(release, resources, output / "downloads")
    print(f"{len(pages)} HTML pages, {count} internal links and assets, {sum(p.formulas for p in pages.values())} rendered formulas.")
    print(f"{len(resources)} ZIP members matched and download SHA-256 verified for {archive.name}.")


def check_archive(release, resources, downloads):
    metadata = json.loads((downloads / "manifest.json").read_text(encoding="utf-8"))
    name = release["name"]
    archive_name = f"{name}-v{release['version']}.zip"
    archive = downloads / archive_name
    digests = {entry["path"]: (entry["sha256"], entry["bytes"]) for entry in metadata["files"]}
    expected = {path: (resource.digest, len(resource.data)) for path, resource in resources.items()}
    if digests != expected or len(metadata["files"]) != len(expected):
        raise ValueError("Download manifest differs from the public allowlist")
    digest = checksum(archive.read_bytes())
    if metadata["archive"] != archive_name or metadata["sha256"] != digest:
        raise ValueError("ZIP digest differs from download manifest")
    if (downloads / "SHA256SUMS.txt").read_text(encoding="utf-8").strip() != f"{digest}  {archive_name}":
        raise ValueError("Download checksum file differs")
    with ZipFile(archive) as bundle:
        declared = {f"{name}/{path}": data for path, data in resources.items()}
        if set(bundle.namelist()) != declared.keys() or len(bundle.namelist()) != len(declared):
            raise ValueError("Unexpected ZIP entries")
        for filename, resource in declared.items():
            if bundle.read(filename) != resource.data or PurePosixPath(filename).parts[0] != name:
                raise ValueError(f"ZIP member differs: {filename}")
    return archive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=("source", "built"))
    args = parser.parse_args()
    release, resources = read_release()
    if args.target == "source":
        check_source(release, resources)
    else:
        check_built(release, resources)


if __name__ == "__main__":
    main()
