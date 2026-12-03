"""Build the approved pages, method directory and downloadable Skill."""

from pathlib import PurePosixPath
import re
from urllib.parse import quote
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from card_taxonomy import GROUPS, card_key, is_card, read_card
from home_routes import homepage_routes
from publication import (
    adapt_markdown, chapter_key, checksum, dump_json, figure_rows,
    is_media, media_link, page_id, page_link, read_release, safe_path, write_file,
)


LIBRARY_SECTIONS = (
    ("foundation", "问题、数据与基础方法", r"/基础方法/"),
    ("advanced", "进阶模型与方法", r"/进阶方法/"),
    ("delivery", "验证、交付与案例", r"竞赛论文|项目经验|工程工具|竞赛规则"),
    ("standards", "规范与入口", r"^references/(?:知识库/)?README\.md$|规范/|SKILL\.md|AGENTS\.md|阅读导航|公开版维护|方法卡目录"),
)
REVIEW_SECTIONS = (
    ("audit", "模型审查与验证", r"模型审查|通用规范"),
    ("figures", "模型与论文图表", r"/论文图表/"),
    ("delivery", "论文表达、交付与案例", r"论文与交付|案例反例"),
    ("standards", "规范与入口", r"^references/README\.md$|SKILL\.md|AGENTS\.md|审查导航|方法卡目录"),
)
COMMON_SECTIONS = (
    ("frontier", "前沿算法", r"^前沿算法/"),
    ("sources", "来源与许可", r"来源依据|^LICENSE"),
    ("tools", "工具与模板", r"^(scripts|assets|agents)/|^routing-manifest\.yaml$"),
)


def catalog_markdown(release, pages, review):
    zones = (REVIEW_SECTIONS if review else LIBRARY_SECTIONS) + COMMON_SECTIONS
    remaining = dict.fromkeys(pages)
    lines = [
        f"# {release['title']} · 资源目录", "",
        "[先按研究任务查方法卡](/methods.html) · [下载 Skill](/download.html)", "",
        f"这里收录 {len(pages)} 个发布资源，包括方法正文、背景资料、模板和工具。",
    ]
    for key, title, pattern in zones:
        paths = [path for path in remaining if re.search(pattern, path)]
        lines.extend(["", f"## {title} {{#{key}}}", ""])
        for path in paths:
            lines.append(f"- [{pages[path]['title']}]({pages[path]['link']})")
            del remaining[path]
    if remaining:
        raise ValueError(f"Uncategorized public resources: {', '.join(remaining)}")
    return "\n".join(lines) + "\n"


def make_zip(release, files):
    name = release["name"]
    archive = f"{name}-v{release['version']}.zip"
    destination = safe_path(f"docs/public/downloads/{archive}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(destination, "w", compression=ZIP_DEFLATED, compresslevel=9) as bundle:
        for file in files:
            member = ZipInfo(f"{name}/{file.path}", (2026, 1, 1, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            bundle.writestr(member, file.data, compress_type=ZIP_DEFLATED, compresslevel=9)
    digest = checksum(destination.read_bytes())
    manifest = {
        "name": name,
        "version": release["version"],
        "archive": archive,
        "sha256": digest,
        "files": [dict(path=f.path, sha256=f.digest, bytes=len(f.data)) for f in files],
    }
    write_file("docs/public/downloads/manifest.json", dump_json(manifest))
    write_file("docs/public/downloads/SHA256SUMS.txt", f"{digest}  {archive}\n")
    return manifest


def download_page(release, manifest):
    tick = chr(96)
    name = release["name"]
    return f"""# 下载与安装

## {release['title']} · v{release['version']}

[下载 Skill ZIP](/downloads/{manifest['archive']}) · [SHA-256](/downloads/SHA256SUMS.txt) · [文件清单](/downloads/manifest.json)

1. 解压后保留完整的 {tick}{name}/{tick} 文件夹。
2. 在 Codex 项目的 {tick}.agents/skills/{tick} 下放入该文件夹。
3. 在新的对话中输入 {tick}{chr(36)}{name}{tick}，描述当前任务与已有资料。

[使用指南](/guide.html) · [Skill 入口]({page_link('SKILL.md')}) · [许可证]({page_link('LICENSES.md')})
"""


def write_resource(release, resource, approved):
    path = resource.path
    if is_media(path):
        media = media_link(path)
        write_file(f"docs/public{media}", resource.data)
        image = f"![{resource.title}]({media})\n\n" if path.lower().endswith((".png", ".svg")) else ""
        content = f"# {resource.title}\n\n{image}[下载文件]({media})"
    elif path.endswith(".md"):
        content = adapt_markdown(resource.text, path, approved)
    else:
        languages = {".py": "python", ".ps1": "powershell", ".json": "json", ".yaml": "yaml"}
        language = languages.get(PurePosixPath(path).suffix, "text")
        fence = chr(96) * 6
        content = f"# {resource.title}\n\n{fence}{language}\n{resource.text}\n{fence}"
    source = f"https://github.com/Strider002/{release['repository']}/blob/main/{quote(path)}"
    page_class = "pageClass: method-page\n" if is_card(path) else ""
    metadata = f"---\ntitle: {dump_json(resource.title).strip()}\n{page_class}---\n\n"
    write_file(
        f"docs/content/{page_id(path)}.md",
        f"{metadata}{content.rstrip()}\n\n---\n\n[查看源文件]({source}) · [资源目录](/catalog.html)\n",
    )


def clean_outputs():
    for relative in ("docs/content", "docs/public/downloads", "docs/public/media"):
        directory = safe_path(relative)
        if directory.exists():
            for child in directory.iterdir():
                file = safe_path(f"{relative}/{child.name}")
                if not file.is_file():
                    raise ValueError(f"Unexpected directory in generated output: {child.name}")
                file.unlink()


def main():
    release, resources = read_release()
    review = release["name"] == "math-modeling-review"
    paths = sorted(resources, key=chapter_key)
    pages = {p: dict(path=p, title=resources[p].title, link=page_link(p)) for p in paths}
    if len({page["link"] for page in pages.values()}) != len(pages):
        raise ValueError("Duplicate resource URL")
    cards = [
        dict(read_card(resources[p].text, p), link=page_link(p), key=card_key(p))
        for p in paths if is_card(p)
    ]
    groups = [
        dict(id=key, label=label, note=note)
        for key, (label, note) in GROUPS.items() if any(c["group"] == key for c in cards)
    ]
    master = "references/论文图表/00_模型与图表总表.md"
    figures = figure_rows(resources[master].text, resources, "references/论文图表") if review else []
    catalog = catalog_markdown(release, pages, review)

    clean_outputs()
    for path in paths:
        write_resource(release, resources[path], resources)
    manifest = make_zip(release, [resources[p] for p in paths])
    write_file("docs/catalog.md", catalog)
    write_file("docs/download.md", download_page(release, manifest))
    write_file("docs/.vitepress/theme/figures.json", dump_json(figures))
    write_file("docs/.vitepress/theme/cards.generated.json", dump_json(dict(
        cards=cards, groups=groups, routes=homepage_routes(cards, review), review=review,
        title=release["title"], name=release["name"], archive=manifest["archive"], version=release["version"],
    )))
    write_file(".release/pages.json", dump_json(dict(
        pages=list(pages.values()), zip=manifest["archive"], sha256=manifest["sha256"],
    )))
    print(f"{release['name']}: {len(pages)} resources, {len(cards)} cards, {len(figures)} figure mappings.")


if __name__ == "__main__":
    main()
