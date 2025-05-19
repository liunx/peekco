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

CIRCLE_NUMBERS = ['➊', '➋', '➌', '➍', '➎', '➏', '➐', '➑', '➒', '➓']
CIRCLE_EMOJIS = {
    "Red": "🔴",         # U+1F534 Red Circle
    "Orange": "🟠",       # U+1F7E0 Orange Circle
    "Yellow": "🟡",      # U+1F7E1 Yellow Circle
    "Green": "🟢",       # U+1F7E2 Green Circle
    "Blue": "🔵",        # U+1F535 Blue Circle
    "Purple": "🟣",      # U+1F7E3 Purple Circle
    "Brown": "🟤",       # U+1F7E4 Brown Circle
    "Black": "⚫️",       # U+26AB Black Circle
    "White": "⚪️",       # U+26AA White Circle
    "Gray": "⚫️",        # 灰色使用与黑色相同符号（无独立灰色圆圈Emoji）
    "Pink": "🌸"         # 粉色无专用圆圈，可用樱花替代（U+1F338）
}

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
    # lhs, op, rhs
    if lhs_node is not None and rhs_node is not None:
        lines += xml_to_flowchart(lhs_node, parent_prefix, is_last=False, is_root=False)
        connector = "├─"
        lines.append({"prefix": parent_prefix, "connector": connector, "text": text})
        _lines = xml_to_flowchart(rhs_node, parent_prefix, is_last=True, is_root=False)
        connector = "└─"
        if len(_lines) == 1 and rhs_node.tag in ["binary_expression", "field_expression", "call_expression"]:
            lines.append({"prefix": parent_prefix, "connector": connector, "text": _lines[0]["text"]})
        else:
            lines += _lines
    # lhs, op+rhs
    elif lhs_node is not None:
        _lines = xml_to_flowchart(lhs_node, parent_prefix, is_last=False, is_root=False)
        if len(_lines) == 1 and lhs_node.tag in ["binary_expression", "field_expression", "call_expression"]:
            if node.tag == "binary_expression" and lhs_node.tag == "field_expression":
                text = _lines[0]["text"] + f" {text}"
            else:
                text = _lines[0]["text"] + text
            lines.append({"prefix": parent_prefix, "connector": connector, "text": text})
        else:
            lines += _lines
            lines.append({"prefix": parent_prefix, "connector": connector, "text": text})
    # lhs+op, rhs
    elif rhs_node is not None:
        connector = "├─"
        lines.append({"prefix": parent_prefix, "connector": connector, "text": text})
        lines += xml_to_flowchart(rhs_node, parent_prefix, is_last=True, is_root=False)
    # lhs+op+rhs
    else:
        lines.append({"prefix": parent_prefix, "connector": connector, "text": text})

    return lines

def field_expression(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "field_expression":
        return lines
    child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)
    connector = "└─" if is_last else "├─"
    _lines = _handle_lhs_op_rhs(node, child_prefix, field_expression=True)
    if len(_lines) == 1:
        lines.append({"prefix": parent_prefix, "connector": connector, "text": _lines[0]["text"]})
    else:
        lines.append({"prefix": parent_prefix, "connector": connector, "text": "─┐"})
        lines += _lines
    return lines

def binary_expression(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "binary_expression":
        return lines
    child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)
    connector = "└─" if is_last else "├─"
    _lines = _handle_lhs_op_rhs(node, child_prefix)
    if len(_lines) == 1:
        lines.append({"prefix": parent_prefix, "connector": connector, "text": _lines[0]["text"]})
    else:
        lines.append({"prefix": parent_prefix, "connector": connector, "text": "─┐"})
        lines += _lines
    return lines

def _to_line(prefix, connector, text):
    return {"prefix": prefix, "connector": connector, "text": text}

def call_expression(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "call_expression":
        return lines
    name = node.xpath("./identifier")[0].text.strip()
    # 获取属性，用于调整输出形式
    is_skip = node.attrib.get("skip", "false") == "true"
    if is_skip:
        connector = "└─" if is_last else "├─"
        name = node.xpath("./identifier")[0].text.strip()
        lines.append({ "prefix": parent_prefix, "connector": connector, "text": f"skip {name}()..."})
        return lines
    is_expand = node.attrib.get("expand", "false") == "true"
    _nodes = list(node.xpath("./argument_list/*"))
    params = [CIRCLE_NUMBERS[i] for i in range(len(_nodes))]
    child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)
    connector = "└─" if is_last else "├─"
    for i, _node in enumerate(_nodes):
        if _node.tag == "identifier":
            params[i] = _node.text.strip()
        elif _node.tag == "field_expression":
            _lines = xml_to_flowchart(_node, child_prefix, is_last=True, is_root=False)
            params[i] = _lines[1]["text"]
        else:
            is_last_child = i == len(params) - 1
            _lines = xml_to_flowchart(_node, child_prefix, is_last=is_last_child)
            _lines[1]["text"] = f"{params[i]} {_lines[1]['text']}"
            lines += _lines
    lines.insert(0, _to_line(parent_prefix, connector, f"{name}({', '.join(params)})"))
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
    if len(_lines) == 2 and _node.tag in ["binary_expression", "field_expression", "subscript_expression"]:
        lines.append({"prefix": parent_prefix, "connector": connector, "text": text + _lines[1]["text"]})
    else:
        lines.append({"prefix": parent_prefix, "connector": connector, "text": text})
        lines += _lines
    return lines

def subscript_expression(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "subscript_expression":
        return lines
    # 数组名
    _node = node.xpath("./array_expression/*")[0]
    if _node.tag == "identifier":
        name = _node.text.strip()
    elif _node.tag == "field_expression":
        _lines = xml_to_flowchart(_node, parent_prefix, is_last=True, is_root=False)
        name = _lines[0]["text"]
    # 多维数组
    elif _node.tag == "subscript_expression":
        _lines = xml_to_flowchart(_node, parent_prefix, is_last=True, is_root=False)
        name = _lines[0]["text"]
    # 数组下标
    _node = node.xpath("./index/*")[0]
    if _node.tag in ["identifier", "number_literal"]:
        index = _node.text.strip()
    elif _node.tag == "field_expression":
        _lines = xml_to_flowchart(_node, parent_prefix, is_last=True, is_root=False)
        index = _lines[0]["text"]

    connector = "└─" if is_last else "├─"
    lines.append({"prefix": parent_prefix, "connector": connector, "text": f"{name}[{index}]"})
    return lines

def expression_statement(node, parent_prefix="", is_last=False):
    if node.tag != "expression_statement":
        return []
    _node = node.getchildren()[0]
    return xml_to_flowchart(_node, parent_prefix, is_last=is_last, is_root=False)

def variable(node, parent_prefix="", is_last=False):
    if node.tag != "variable":
        return []
    _node = node.getchildren()[0]
    return xml_to_flowchart(_node, parent_prefix, is_last=is_last, is_root=False)

def init_declarator(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "init_declarator":
        return lines
    connector = "└─" if is_last else "├─"
    lines.append({"prefix": parent_prefix, "connector": connector, "text": "─┐"})
    child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)
    lines += _handle_lhs_op_rhs(node, child_prefix)
    return lines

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

def xml_to_flowchart(node, parent_prefix="", is_last=False, is_root=False):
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
        elif (_lines := subscript_expression(node, parent_prefix, is_last)):
            lines += _lines
            return lines
        elif (_lines := variable(node, parent_prefix, is_last)):
            lines += _lines
            return lines
        elif (_lines := init_declarator(node, parent_prefix, is_last)):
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
        flowchart = xml_to_flowchart(tree.getroot(), is_root=True)
    elif args.file:  # 原有JSON处理分支
        with open(args.file, "r", encoding="utf-8") as f:
            json_data = json.load(f)
        flowchart = generate_flowchart(json_data, is_root=True)

    show_flowchart(flowchart)

if __name__ == "__main__":
    main()
