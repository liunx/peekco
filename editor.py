# Programming Languages Parser
from pl_parser.flowchart import xml2_flowchart
import argparse
from lxml import etree
from collections import defaultdict

INDENT_LAST = "   "
INDENT_CONT = "│  "
SYMBOL_CONT = "├─"
SYMBOL_STOP = "└─"


def build_tree(data):
    tree = {}
    children = defaultdict(list)
    # 构建前缀到节点的映射
    prefix_map = {}
    for item in data:
        prefix = item["path"]
        prefix_map[prefix] = item
    # 构建树结构
    for item in data:
        prefix = item["path"]
        parts = prefix.strip("/").split("/")
        parent_prefix = "/".join(parts[:-1])
        if parent_prefix:
            parent = prefix_map.get(f"/{parent_prefix}")
            if parent:
                children[parent["path"]].append(item)
        else:
            tree = item  # 根节点
    return tree, children


def print_tree(node, children, is_last=False, prefix=""):
    # 打印当前节点
    connector = SYMBOL_STOP if is_last else SYMBOL_CONT
    # 修改：根节点特殊处理
    if node.get("is_root", False):
        print(node["text"])
    else:
        print(prefix + connector + " " + node["text"])
    # 更新前缀
    if is_last:
        new_prefix = prefix + INDENT_LAST
    else:
        new_prefix = prefix + INDENT_CONT
    if node.get("is_root", False):
        new_prefix = ""
    # 获取子节点
    child_nodes = children.get(node["path"], [])
    for i, child in enumerate(child_nodes):
        is_last_child = i == len(child_nodes) - 1
        print_tree(child, children, is_last=is_last_child, prefix=new_prefix)


def show_flowchart2(flowchart):
    tree, children = build_tree(flowchart)
    tree["is_root"] = True
    print_tree(tree, children)


def show_flowchart1(flowchart):
    for line in flowchart:
        if isinstance(line, dict):
            print(f"{line['prefix']}{line['connector']}[{line["path"]}]{line['text']}")
        else:
            print(line)


def show_raw(flowchart):
    for line in flowchart:
        print(line)


def mark_text(xml, args):
    tree = xml.getroot()
    for child in tree.xpath("//identifier[text()='{}']".format(args.text)):
        child.set("color", args.color)


def main():
    parser = argparse.ArgumentParser(
        description="Edit parsed XML file which from source code."
    )
    parser.add_argument(
        "-i", "--input", type=str, help="Path to XML file.", required=True
    )
    parser.add_argument(
        "-t", "--text", type=str, help="Text for search.", required=False
    )
    parser.add_argument("-r", "--raw", action="store_true", help="Show raw data.")
    parser.add_argument(
        "-c",
        "--color",
        choices=["red", "green", "blue"],
        default="red",
        help="Color of text.",
        required=False,
    )
    parser.add_argument(
        "-f",
        "--format",
        choices=["raw", "chart1", "chart2"],
        default="chart2",
        help="Output format.",
        required=False,
    )
    args = parser.parse_args()

    # read from xml file
    xml = etree.parse(args.input)
    tree = xml.getroot()
    if args.text:
        mark_text(xml, args)
    for child in tree.getchildren():
        flowchart = xml2_flowchart(child, is_root=True)
        if args.format == "raw":
            show_raw(flowchart)
        elif args.format == "chart1":
            show_flowchart1(flowchart)
        else:
            show_flowchart2(flowchart)


if __name__ == "__main__":
    main()
