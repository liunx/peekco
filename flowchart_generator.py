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

INDENT_LAST = "   "
INDENT_CONT = "│  "

def _handle_lhs_op_rhs(node, parent_prefix="", field_expression=False):
    """处理左操作数、操作符和右操作数"""
    lines = []
    text = []
    lhs_node = None
    rhs_node = None
    # LHS
    _node = node.xpath("./left_operand/*")[0]
    if (_text := _node.text.strip()):
        text.append(_text)
    else:
        lhs_node = _node
    # operator
    _node = node.xpath("./operator")[0]
    text.append(_node.text.strip())
    _node = node.xpath("./right_operand/*")[0]
    # RHS
    if (_text := _node.text.strip()):
        text.append(_text)
    else:
        rhs_node = _node

    if field_expression:
        text = "".join(text)
    else:
        text = " ".join(text)

    connector = "└─"
    child_prefix = parent_prefix + (INDENT_LAST)
    # lhs, op, rhs
    if lhs_node is not None and rhs_node is not None:
        lines += xml_to_flowchart(lhs_node, parent_prefix, is_last=False, is_root=False)
        connector = "├─"
        lines.append({"prefix": parent_prefix, "connector": connector, "text": text})
        _lines = xml_to_flowchart(rhs_node, parent_prefix, is_last=True, is_root=False)
        connector = "└─"
        if len(_lines) == 2 and rhs_node.tag in ["binary_expression", "field_expression"]:
            lines.append({"prefix": parent_prefix, "connector": connector, "text": _lines[1]["text"]})
        else:
            lines += _lines
    # lhs, op+rhs
    elif lhs_node is not None and not rhs_node:
        _lines = xml_to_flowchart(lhs_node, parent_prefix, is_last=False, is_root=False)
        if len(_lines) == 2:
            text = _lines[1]["text"] + text
        else:
            lines += _lines
        lines.append({"prefix": parent_prefix, "connector": connector, "text": text})
    # lhs+op, rhs
    elif not lhs_node and rhs_node:
        connector = "├─"
        lines.append({"prefix": parent_prefix, "connector": connector, "text": text})
        lines += xml_to_flowchart(rhs_node, child_prefix, is_last=True, is_root=False)
    # lhs+op+rhs
    else:
        lines.append({"prefix": parent_prefix, "connector": connector, "text": text})

    return lines

def field_expression(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "field_expression":
        return lines
    connector = "└─" if is_last else "├─"
    lines.append({"prefix": parent_prefix, "connector": connector, "text": "─┐"})
    child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)
    lines += _handle_lhs_op_rhs(node, child_prefix, field_expression=True)
    return lines

def binary_expression(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "binary_expression":
        return lines
    connector = "└─" if is_last else "├─"
    lines.append({"prefix": parent_prefix, "connector": connector, "text": "─┐"})
    child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)
    lines += _handle_lhs_op_rhs(node, child_prefix)
    return lines

def call_expression(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "call_expression":
        return lines
    name = node.xpath("./identifier")[0].text.strip()
    connector = "└─" if is_last else "├─"
    text = f"{name}()"
    lines.append({"prefix": parent_prefix, "connector": connector, "text": text})
    params = node.xpath("./argument_list/*")
    text = []
    for i, child in enumerate(params):
        is_last_child = i == len(params) - 1
        child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)
        connector = "└─" if is_last_child else "├─"
        if child.tag == "identifier":
            text.append(child.text.strip())
        else:
            if len(text) > 0:
                lines.append({"prefix": child_prefix, "connector": "├─", "text": ", ".join(text)})
                text = []
            lines += xml_to_flowchart(child, child_prefix, is_last=is_last_child, is_root=False)

    if len(text) > 0:
        lines.append({"prefix": child_prefix, "connector": connector, "text": ", ".join(text)})

    return lines

def unary_expression(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "unary_expression":
        return lines
    text = node.xpath("./operator")[0].text.strip()
    _node = node.xpath("./operand/*")[0]
    _lines = xml_to_flowchart(_node, parent_prefix, is_last=True, is_root=False)
    if len(_lines) == 2 and _node.tag in ["binary_expression", "field_expression"]:
        _lines[1]["text"] = text + _lines[1]["text"]
        _lines[1]["prefix"] = parent_prefix
        lines += _lines[1:]
    else:
        _lines[0]["text"] = text + _lines[0]["text"]
        lines += _lines
    return lines

def pointer_expression(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "pointer_expression":
        return lines
    connector = "└─" if is_last else "├─"
    child_prefix = parent_prefix + (INDENT_LAST)
    text = node.xpath("./operator")[0].text.strip()
    _node = node.xpath("./operand/*")[0]
    _lines = xml_to_flowchart(_node, child_prefix, is_last=True, is_root=False)
    if len(_lines) == 2 and _node.tag in ["binary_expression", "field_expression"]:
        lines.append({"prefix": parent_prefix, "connector": connector, "text": text + _lines[1]["text"]})
    else:
        lines.append({"prefix": parent_prefix, "connector": connector, "text": text})
        lines += _lines
    return lines

def expression_statement(node, parent_prefix="", is_last=False):
    if node.tag != "expression_statement":
        return []
    _node = node.getchildren()[0]
    return xml_to_flowchart(_node, parent_prefix, is_last=is_last, is_root=False)

def goto_statement(node, parent_prefix="", is_last=False):
    if node.tag != "goto_statement":
        return []
    text = node.xpath("./statement_identifier")[0].text.strip()
    connector = "└─" if is_last else "├─"
    return [{"prefix": parent_prefix, "connector": connector, "text": f"goto {text}"}]

def parameter(node, parent_prefix="", is_last=False):
    if node.tag != "parameter":
        return []
    lines = []
    text = []
    if (_node := node.xpath("./type_qualifier")):
        text.append(_node[0].text.strip())
    if (_node := node.xpath("./struct_specifier")):
        text.append(_node[0].text.strip())
    if (_node := node.xpath("./primitive_type")):
        text.append(_node[0].text.strip())
    if (_node := node.xpath("./identifier")):
        text.append(_node[0].text.strip())
    if (_node := node.xpath("./pointer_declarator")):
        asterisk = _node[0].xpath("./asterisk")[0].text.strip()
        identifier = _node[0].xpath("./identifier")[0].text.strip()
        text.append(f"{asterisk}{identifier}")
    text = " ".join(text)

    connector = "└─" if is_last else "├─"
    lines.append({"prefix": parent_prefix, "connector": connector, "text": text})
    return lines

def return_type(node, parent_prefix="", is_last=False):
    if node.tag != "return":
        return []
    lines = []
    text = []
    if (_node := node.xpath("./storage_class_specifier")):
        text.append(_node[0].text.strip())
    if (_node := node.xpath("./primitive_type")):
        text.append(_node[0].text.strip())
    if (_node := node.xpath("./struct_specifier")):
        text.append(_node[0].text.strip())
    text = " ".join(text)

    connector = "└─" if is_last else "├─"
    lines.append({"prefix": parent_prefix, "connector": connector, "text": node.tag})
    child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)
    connector = "└─"
    lines.append({"prefix": child_prefix, "connector": connector, "text": text})
    return lines

def xml_to_flowchart(node, parent_prefix="", is_last=False, is_root=True):
    """将XML节点转换为文本流程图"""
    lines = []
    node_tag = node.tag

    if True:
        if (_lines := field_expression(node, parent_prefix, is_last)):
            lines += _lines
            return lines
        elif (_lines := binary_expression(node, parent_prefix, is_last)):
            lines += _lines
            return lines
        elif (_lines := unary_expression(node, parent_prefix, is_last)):
            lines += _lines
            return lines
        elif (_lines := pointer_expression(node, parent_prefix, is_last)):
            lines += _lines
            return lines
        elif (_lines := call_expression(node, parent_prefix, is_last)):
            lines += _lines
            return lines
        elif (_lines := expression_statement(node, parent_prefix, is_last)):
            lines += _lines
            return lines
        elif (_lines := goto_statement(node, parent_prefix, is_last)):
            lines += _lines
            return lines
        elif (_lines := parameter(node, parent_prefix, is_last)):
            lines += _lines
            return lines
        elif (_lines := return_type(node, parent_prefix, is_last)):
            lines += _lines
            return lines

    # 新增文本内容处理
    node_text = node.text.strip() if node.text else ""

    node_name = node_tag
    if node_text:
        node_name += f": {node_text}"

    if is_root:
        lines.append(f"[{node_name}]")
        child_prefix = "   " * 0
    else:
        connector = "└─" if is_last else "├─"
        lines.append({"prefix": parent_prefix, "connector": connector, "text": node_name})
        child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)

    children = list(node)
    for i, child in enumerate(children):
        is_last_child = i == len(children) - 1
        lines.extend(
            xml_to_flowchart(child, child_prefix, is_last_child, is_root=False)
        )

    return lines

def show_flowchart(flowchart):
    for line in flowchart:
        if isinstance(line, dict):
            if line["text"].startswith("─┐"):
                print(f"{line['prefix']}{line['connector']}{line['text']}")
            else:
                print(f"{line['prefix']}{line['connector']} {line['text']}")
        else:
            print(line)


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

    show_flowchart(flowchart)

if __name__ == "__main__":
    main()
