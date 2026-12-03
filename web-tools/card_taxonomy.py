"""Classification shared by the website, card headers and offline navigation."""

from pathlib import PurePosixPath
import re


GROUPS = {
    "design": ("问题、数据与研究设计", "定义问题、观测单位与验证方式"),
    "forecast": ("回归、统计与预测", "按响应类型、时间结构和预测目标选方法"),
    "learning": ("分类、聚类与降维", "检查学习效果、分组稳定性与高维表示"),
    "decision": ("优化、评价与决策", "明确目标、约束、偏好和可行性"),
    "mechanism": ("机理、仿真与数值计算", "用方程、网络或模拟表达过程"),
    "signals": ("文本、信号与图像", "依原始数据形态选择表示和验证单位"),
    "evidence": ("验证、论文与交付", "对应任务逐项检查结果、图表与交付证据"),
    "frontier": ("前沿候选与来源辨析", "了解候选机制与原始来源"),
    "figures": ("论文图表", "根据模型输出和论文主张安排图与表"),
}

CARD_FIELDS = ("适用任务", "输入与产出", "实现要点", "验证与边界")
CARD_HEADER = "## 使用速查"


def card_key(file):
    name = PurePosixPath(file).stem
    if match := re.match(r"(\d+[A-Z]?)_", name):
        return match[1]
    return next((key for key in ("IceNODE", "MFTabPFN", "RankReg", "近期论文") if name.startswith(key)), name)


def is_card(file):
    path = PurePosixPath(file)
    if path.suffix != ".md":
        return False
    if re.match(r"\d+[A-Z]?_", path.name):
        return path.parent.name in {
            "基础方法", "进阶方法", "方法依据", "模型审查", "论文与交付", "论文图表",
        }
    return (
        path.parent.name == "前沿算法" and path.name.startswith(("IceNODE_", "MFTabPFN_", "RankReg_", "近期论文"))
        or path.parent.name == "论文图表" and path.name != "README.md"
        or path.parent.name == "模型审查" and path.name == "分模型检查要点.md"
        or path.parent.name == "论文与交付" and path.name in {"交付审计.md", "交付检查.md"}
    )


def read_card(text, file):
    match = re.search(
        r"\A# ([^\n]+)\n\n\*\*分类\*\*　([^\n]+)\n\n## 使用速查\n\n"
        + "".join(rf"- \*\*{field}\*\*　([^\n]+)\n" for field in CARD_FIELDS),
        text,
    )
    if not match:
        raise ValueError(f"Malformed method card: {file}")
    title, category, task, outcome, implementation, check = match.groups()
    group = next((key for key, (name, _) in GROUPS.items() if category == name), None)
    if group is None:
        raise ValueError(f"Unknown method card category: {category}")
    return {
        "title": title, "group": group, "category": category, "task": task,
        "outcome": outcome, "implementation": implementation, "check": check,
    }
