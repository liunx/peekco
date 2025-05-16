import json
import argparse
import lxml.etree as etree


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


zh_tags = {
    "argument_list": "参数列表",
    "condition": "满足以下条件",
    "call_expression": "调用函数",
    "declaration": "变量声明",
    "variables": "变量列表",
    "variable": "变量",
    "parameters": "参数列表",
    "parameter": "参数",
    "if_statement": "如果",
    "assignment_expression": "赋值表达式",
    "statement": "执行代码",
    "field_expression": "成员访问",
}


def handle_lhs_op_rhs(node, parent_prefix="", field_expression=False):
    """处理左操作数、操作符和右操作数"""
    lines = []
    text = []
    result = {}
    lhs = node.xpath("./left_operand/*")[0]
    # LHS
    if (_text := lhs.text.strip()):
        text.append(_text)
    else:
        result["lhs"] = lhs
    # operator
    op = node.xpath("./operator")[0]
    text.append(op.text.strip())
    # RHS
    rhs = node.xpath("./right_operand/*")[0]
    if (_text := rhs.text.strip()):
        text.append(_text)
    else:
        result["rhs"] = rhs

    if field_expression:
        text = "".join(text)
    else:
        text = " ".join(text)

    connector = "└─ "
    if (res := result.get('lhs')):
        lines.extend(
            xml_to_flowchart(res, parent_prefix, is_last=False, is_root=False)
        )
    if (res := result.get('rhs')):
        connector = "├─ "
        lines.append(f"{parent_prefix}{connector}{text}")
        lines.extend(
            xml_to_flowchart(res, parent_prefix, is_last=True, is_root=False)
        )
    else:
        lines.append(f"{parent_prefix}{connector}{text}")

    return lines

def xml_to_flowchart(node, parent_prefix="", is_last=False, is_root=True):
    """将XML节点转换为文本流程图"""
    lines = []
    node_tag = node.tag

    # 新增文本内容处理
    node_text = node.text.strip() if node.text else ""

    node_name = zh_tags.get(node_tag, node_tag)
    node_name = node_tag
    if node_text:
        # node_name += f": {node_text}"
        node_name = f"{node_text}"

    if is_root:
        lines.append(f"[{node_name}]")
        child_prefix = "    " * 0
    else:
        connector = "└─ " if is_last else "├─ "
        lines.append(f"{parent_prefix}{connector}{node_name}")
        child_prefix = parent_prefix + ("    " if is_last else "│   ")

    # 处理要折叠的节点，完全展开信息密度太低
    if node_tag in ["binary_expression", "assignment_expression"]:
        lines += handle_lhs_op_rhs(node, child_prefix)
        return lines
    elif node_tag in ["field_expression"]:
        lines += handle_lhs_op_rhs(node, child_prefix, field_expression=True)
        return lines

    children = list(node)
    for i, child in enumerate(children):
        is_last_child = i == len(children) - 1
        lines.extend(
            xml_to_flowchart(child, child_prefix, is_last_child, is_root=False)
        )

    return lines


def main():
    parser = argparse.ArgumentParser(
        description="Generate flowchart from JSON/XML data"
    )
    parser.add_argument("-f", "--file", help="Path to JSON file")
    parser.add_argument("-x", "--xml-file", help="Path to XML file")  # 新增XML参数

    args = parser.parse_args()

    if args.xml_file:  # XML处理分支
        tree = etree.parse(args.xml_file)
        flowchart = xml_to_flowchart(tree.getroot())
    elif args.file:  # 原有JSON处理分支
        with open(args.file, "r", encoding="utf-8") as f:
            json_data = json.load(f)
        flowchart = generate_flowchart(json_data, is_root=True)

    print("\n".join(flowchart))


if __name__ == "__main__":
    main()
