import json
import argparse


def generate_flowchart(data, parent_prefix="", is_last=False, is_root=False):
    lines = []
    if isinstance(data, dict):
        for key, value in data.items():
            if is_root:
                lines.append(f"[{key}]")
                child_prefix = "    " * 0
                lines.extend(generate_flowchart(value, child_prefix, False))
            else:
                connector = "└─ " if is_last else "├─ "
                if isinstance(value, (dict, list)):
                    lines.append(f"{parent_prefix}{connector}{key}")
                else:
                    lines.append(f"{parent_prefix}{connector}{key}: {value}")

                new_prefix = parent_prefix + ("    " if is_last else "│   ")
                if isinstance(value, list):
                    for i, item in enumerate(value):
                        child_is_last = i == len(value) - 1
                        if isinstance(item, dict):
                            for k, v in item.items():
                                lines.extend(
                                    generate_flowchart(
                                        {k: v}, new_prefix, child_is_last
                                    )
                                )
                        else:
                            lines.append(f"{new_prefix}└─ {item}")
                elif isinstance(value, dict):
                    for i, (k, v) in enumerate(value.items()):
                        child_is_last = i == len(value) - 1
                        lines.extend(
                            generate_flowchart({k: v}, new_prefix, child_is_last)
                        )
    elif isinstance(data, list):
        for i, item in enumerate(data):
            child_is_last = i == len(data) - 1
            lines.extend(generate_flowchart(item, parent_prefix, child_is_last))
    elif isinstance(data, str):
        connector = "└─ " if is_last else "├─ "
        lines.append(f"{parent_prefix}{connector}{data}")
    return lines


def xml_to_flowchart(root, parent_prefix="", is_last=False, is_root=True):
    """将XML节点转换为文本流程图"""
    lines = []
    node_tag = root.tag
    attrs = " ".join([f"{k}={v}" for k, v in root.attrib.items()])
    # 新增文本内容处理
    node_text = root.text.strip() if root.text else ""

    # 组合节点信息：属性 + 文本内容
    node_info = []
    if attrs:
        node_info.append(attrs)
    if node_text:
        node_info.append(node_text)

    node_name = node_tag
    if node_info:
        node_name += ": " + " ".join(node_info)

    if is_root:
        lines.append(f"[{node_name}]")
        child_prefix = "    " * 0
    else:
        connector = "└─ " if is_last else "├─ "
        lines.append(f"{parent_prefix}{connector}{node_name}")
        child_prefix = parent_prefix + ("    " if is_last else "│   ")

    children = list(root)
    for i, child in enumerate(children):
        is_last_child = i == len(children) - 1
        lines.extend(xml_to_flowchart(child, child_prefix, is_last_child, is_root=False))

    return lines


def main():
    parser = argparse.ArgumentParser(description="Generate flowchart from JSON/XML data")
    parser.add_argument("-f", "--file", help="Path to JSON file")
    parser.add_argument("-x", "--xml-file", help="Path to XML file")  # 新增XML参数

    args = parser.parse_args()

    if args.xml_file:  # XML处理分支
        import xml.etree.ElementTree as etree
        tree = etree.parse(args.xml_file)
        flowchart = xml_to_flowchart(tree.getroot())
    elif args.file:    # 原有JSON处理分支
        with open(args.file, "r", encoding="utf-8") as f:
            json_data = json.load(f)
        flowchart = generate_flowchart(json_data, is_root=True)

    print("\n".join(flowchart))


if __name__ == "__main__":
    main()
