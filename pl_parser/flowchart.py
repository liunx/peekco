# flowchart.py
import sys


zh_tags = {
    "function_definition": "函数定义",
    "function_head": "函数头",
    "function_body": "函数体",
    "function_name": "函数名",
    "argument_list": "参数列表",
    "condition": "条件",
    "conditional_expression": "三元表达式",
    "true_expr": "真值表达式",
    "false_expr": "假值表达式",
    "call_expression": "调用函数",
    "declaration": "变量声明",
    "declarator_list": "变量列表",
    "init_declarator": "变量初始化",
    "variables": "变量列表",
    "variable": "变量",
    "parameter_list": "参数列表",
    "parameter": "参数",
    "if_statement": "如果",
    "elseif_clause": "或者",
    "else_clause": "否则",
    "for_statement": "循环",
    "while_statement": "循环",
    "for_condition": "循环条件",
    "switch_statement": "分支选择",
    "case_statement": "分支",
    "do_statement": "直到循环",
    "assignment_expression": "赋值表达式",
    "statement": "执行代码",
    "union_specifier": "联合体",
    "struct_specifier": "结构体",
    "field_expression": "成员访问",
    "field_declaration_list": "成员列表",
    "labeled_statement": "跳转点",
    "return_type": "返回类型",
    "iterate_macro": "迭代宏函数",
    "iterate_macro_head": "迭代宏函数头",
    "iterate_macro_body": "迭代宏函数体",
    "initializer_list": "初始化列表",
    "preproc_if": "#如果",
    "preproc_ifdef": "#如果定义",
    "#if": "#如果",
    "#ifdef": "#如果定义",
    "#ifndef": "#如果未定义",
    "preproc_elif": "#或者",
    "preproc_else": "#否则",
}

INDENT_LAST = "   "
INDENT_CONT = "│  "

SINGLE_NODES = [
    "identifier",
    "primitive_type",
    "type_identifier",
    "type_qualifier",
    "storage_class_specifier",
    "sized_type_specifier",
    "field_identifier",
    "enum_specifier",
    "abstract_pointer_declarator",
    "string_literal",
    "char_literal",
    "number_literal",
    "null",
    "asterisk",
    "bool_identifier",
    "break_statement",
    "continue_statement",
    "default",
]

CIRCLE_NUMBERS = ["➊", "➋", "➌", "➍", "➎", "➏", "➐", "➑", "➒", "➓"]
CIRCLE_EMOJIS = {
    "Red": "🔴",  # U+1F534 Red Circle
    "Orange": "🟠",  # U+1F7E0 Orange Circle
    "Yellow": "🟡",  # U+1F7E1 Yellow Circle
    "Green": "🟢",  # U+1F7E2 Green Circle
    "Blue": "🔵",  # U+1F535 Blue Circle
    "Purple": "🟣",  # U+1F7E3 Purple Circle
    "Brown": "🟤",  # U+1F7E4 Brown Circle
    "Black": "⚫️",  # U+26AB Black Circle
    "White": "⚪️",  # U+26AA White Circle
}


def _lhs_op_rhs(node, parent_prefix="", is_last=False, is_field=False):
    lines = []
    child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)
    text = ""
    # 记录 text 添加的位置
    text_index = 0
    # left operand
    _node = node.xpath("./left_operand/*")[0]
    if _node.tag in SINGLE_NODES:
        text += _node.text.strip()
    else:
        _lines = xml2_flowchart(_node, child_prefix, is_last=False)
        if len(_lines) == 1:
            text += _lines[0]["text"]
        else:
            lines += _lines
            text_index = len(lines)
    # operator
    _node = node.xpath("./operator")[0]
    if is_field:
        text += _node.text.strip()
    else:
        text += f" {_node.text.strip()} "
    # right operand
    _node = node.xpath("./right_operand/*")[0]
    if _node.tag in SINGLE_NODES:
        text += _node.text.strip()
    else:
        _lines = xml2_flowchart(_node, child_prefix, is_last=True)
        if len(_lines) == 1:
            text += _lines[0]["text"]
        else:
            lines += _lines
    # 添加 text 到 lines
    if len(lines) > 0:
        connector = "└─" if text_index else "├─"
        lines.insert(text_index, _to_line(child_prefix, connector, text))
    else:
        connector = "└─" if is_last else "├─"
        lines.append(_to_line(parent_prefix, connector, text))
    return lines


def concatenated_string(node, parent_prefix="", is_last=False):
    if node.tag != "concatenated_string":
        return []
    return _collapse_node(node, parent_prefix, is_last, separator=" ")


def field_expression(node, parent_prefix="", is_last=False):
    if node.tag != "field_expression":
        return []
    return _lhs_op_rhs(node, parent_prefix, is_last, is_field=True)


def binary_expression(node, parent_prefix="", is_last=False):
    if node.tag != "binary_expression":
        return []
    return _lhs_op_rhs(node, parent_prefix, is_last)


def _to_line(prefix, connector, text):
    return {"prefix": prefix, "connector": connector, "text": text}


def call_expression(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "call_expression":
        return lines
    _nodes = [child for child in node.getchildren()]
    argument_nodes = []
    name_node = _nodes[0]
    if len(_nodes) > 1:
        argument_nodes = _nodes[1]
    if name_node.tag in SINGLE_NODES:
        name = name_node.text.strip()
    else:
        _lines = xml2_flowchart(name_node, parent_prefix)
        if len(_lines) == 1:
            name = _lines[0]["text"]
    arguments = [CIRCLE_NUMBERS[i] for i in range(len(argument_nodes))]
    for i, _node in enumerate(argument_nodes):
        if _node.tag in SINGLE_NODES:
            arguments[i] = _node.text.strip()
        else:
            is_last_child = i == len(argument_nodes) - 1
            _lines = xml2_flowchart(_node, parent_prefix, is_last=is_last_child)
            if len(_lines) == 1:
                arguments[i] = _lines[0]["text"]
            else:
                _lines[0]["text"] = f"{arguments[i]} {_lines[0]['text']}"
                lines += _lines
    connector = "└─" if is_last else "├─"
    lines.insert(
        0, _to_line(parent_prefix, connector, f"{name}({', '.join(arguments)})")
    )
    return lines


def unary_expression(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "unary_expression":
        return lines
    text = node.xpath("./operator")[0].text.strip()
    _node = node.xpath("./operand/*")[0]
    if _node.tag in SINGLE_NODES:
        text += _node.text.strip()
    else:
        _lines = xml2_flowchart(_node, parent_prefix, is_last=True, is_root=False)
        if len(_lines) == 1:
            text += _lines[0]["text"]
        else:
            lines += _lines
    connector = "└─" if is_last else "├─"
    lines.insert(0, {"prefix": parent_prefix, "connector": connector, "text": text})
    return lines


def pointer_expression(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "pointer_expression":
        return lines
    connector = "└─" if is_last else "├─"
    child_prefix = parent_prefix + (INDENT_LAST)
    text = node.xpath("./operator")[0].text.strip()
    _node = node.xpath("./operand/*")[0]
    if _node.tag in SINGLE_NODES:
        text += _node.text.strip()
    else:
        _lines = xml2_flowchart(_node, child_prefix, is_last=False)
        if len(_lines) == 1:
            text += _lines[0]["text"]
        else:
            lines += _lines
    lines.insert(0, {"prefix": parent_prefix, "connector": connector, "text": text})
    return lines


def assignment_expression(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "assignment_expression":
        return lines
    return _lhs_op_rhs(node, parent_prefix, is_last)


def pointer_declarator(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "pointer_declarator":
        return lines
    connector = "└─" if is_last else "├─"
    text = node.xpath("./asterisk")[0].text.strip()
    text += node.xpath("./identifier")[0].text.strip()
    lines.append({"prefix": parent_prefix, "connector": connector, "text": text})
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
        _lines = xml2_flowchart(_node, parent_prefix, is_last)
        name = _lines[0]["text"]
    # 多维数组
    elif _node.tag == "subscript_expression":
        _lines = xml2_flowchart(_node, parent_prefix, is_last)
        name = _lines[0]["text"]
    # 数组下标
    _node = node.xpath("./index/*")[0]
    if _node.tag in SINGLE_NODES:
        index = _node.text.strip()
    else:
        _lines = xml2_flowchart(_node, parent_prefix, is_last=True)
        if len(_lines) == 1:
            index = _lines[0]["text"]
        else:
            return lines
    connector = "└─" if is_last else "├─"
    lines.append(
        {"prefix": parent_prefix, "connector": connector, "text": f"{name}[{index}]"}
    )
    return lines


def conditional_expression(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "conditional_expression":
        return lines
    child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)
    # condition
    text_cond = ""
    _node = node.xpath("./condition/*")[0]
    if _node.tag in SINGLE_NODES:
        text_cond += f"{_node.text.strip()}"
    else:
        _lines = xml2_flowchart(_node, child_prefix)
        if len(_lines) == 1:
            text_cond += f"{_lines[0]["text"]}"
        else:
            return lines
    # true expr
    text_true = ""
    _node = node.xpath("./true_expr/*")[0]
    if _node.tag in SINGLE_NODES:
        text_true += f"{_node.text.strip()}"
    else:
        _lines = xml2_flowchart(_node, parent_prefix)
        if len(_lines) == 1:
            text_true += f"{_lines[0]["text"]}"
        else:
            return lines
    # false expr
    text_false = ""
    _node = node.xpath("./false_expr/*")[0]
    if _node.tag in SINGLE_NODES:
        text_false += f"{_node.text.strip()}"
    else:
        _lines = xml2_flowchart(_node, parent_prefix)
        if len(_lines) == 1:
            text_false += f"{_lines[0]["text"]}"
        else:
            return lines
    # merge to single line
    text = f"{text_cond} ? {text_true} : {text_false}"
    connector = "└─" if is_last else "├─"
    return [_to_line(parent_prefix, connector, text)]


def update_expression(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "update_expression":
        return lines
    text = []
    for child in node.getchildren():
        if child.tag in SINGLE_NODES:
            text.append(child.text.strip())
        elif child.tag in ["double_plus", "double_minus"]:
            text.append(child.text.strip())
        else:
            _lines = xml2_flowchart(child, parent_prefix)
            if len(_lines) == 1:
                text.append(_lines[0]["text"])
            else:
                lines += _lines
    if len(lines) == 0:
        connector = "└─" if is_last else "├─"
        lines.append({"prefix": parent_prefix, "connector": connector, "text": "".join(text)})
    return lines


def parenthesized_expression(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "parenthesized_expression":
        return lines
    _node = node.xpath("./*")[0]
    # 括号不能省，便于后续解析
    lines = xml2_flowchart(_node, parent_prefix, is_last=is_last)
    if len(lines) == 1:
        lines[0]["text"] = f"({lines[0]['text']})"
    return lines


def cast_expression(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag!= "cast_expression":
        return lines
    _nodes = list(node.getchildren())
    type_descriptor, operand = _nodes
    types = []
    for child in type_descriptor.getchildren():
        if child.tag in SINGLE_NODES:
            types.append(child.text.strip())
    text = ""
    if operand.tag in SINGLE_NODES:
        text = operand.text.strip()
    else:
        _lines = xml2_flowchart(operand, parent_prefix)
        if len(_lines) == 1:
            text = _lines[0]["text"]
        else:
            return lines
    connector = "└─" if is_last else "├─"
    lines.append(_to_line(parent_prefix, connector, f"({' '.join(types)}) {text}"))
    return lines


def sizeof_expression(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "sizeof_expression":
        return lines
    _node = node.getchildren()[0]
    _lines = xml2_flowchart(_node, parent_prefix, is_last=True)
    is_paren = _node.tag == "parenthesized_expression"
    if len(_lines) == 1:
        connector = "└─" if is_last else "├─"
        text = f"sizeof{_lines[0]['text']}" if is_paren else f"sizeof({_lines[0]['text']})"
        lines.append(_to_line(parent_prefix, connector, text))
    return lines


def type_descriptor(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "type_descriptor":
        return lines
    _nodes = list(node.getchildren())
    types = []
    for child in _nodes:
        if child.tag in SINGLE_NODES:
            types.append(child.text.strip())
        else:
            _lines = xml2_flowchart(child, parent_prefix)
            if len(_lines) == 1:
                types.append(_lines[0]["text"])
            else:
                return lines
    connector = "└─" if is_last else "├─"
    lines.append(_to_line(parent_prefix, connector, " ".join(types)))
    return lines

def expression_statement(node, parent_prefix="", is_last=False):
    if node.tag != "expression_statement":
        return []
    _node = node.getchildren()[0]
    return xml2_flowchart(_node, parent_prefix, is_last=is_last, is_root=False)


def for_statement(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "for_statement":
        return lines
    return _condition_and_statement(node, parent_prefix, is_last)


def _condition_and_statement(node, parent_prefix="", is_last=False):
    lines = []
    # condition
    _node = node.xpath("./condition")[0]
    text = []
    for child in _node.getchildren():
        if child.tag in SINGLE_NODES:
            text.append(child.text.strip())
        else:
            _lines = xml2_flowchart(child, parent_prefix, is_last)
            if len(_lines) == 1:
                text.append(_lines[0]["text"])
            else:
                # can not merge to single line
                return lines
    node_tag = zh_tags.get(node.tag, node.tag)
    if node.tag == "for_statement":
        text = f"{node_tag}: " + "; ".join(text)
    else:
        text = f"{node_tag}: " + ", ".join(text)
    connector = "└─" if is_last else "├─"
    lines.append(_to_line(parent_prefix, connector, text))
    # if statement
    _node = node.xpath("./statement")[0]
    _nodes = list(_node.getchildren())
    child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)
    for i, child in enumerate(_nodes):
        is_last_child = i == len(_nodes) - 1
        lines += xml2_flowchart(child, child_prefix, is_last=is_last_child)
    return lines


def if_statement(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "if_statement":
        return lines
    return _condition_and_statement(node, parent_prefix, is_last)


def elseif_clause(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "elseif_clause":
        return lines
    return _condition_and_statement(node, parent_prefix, is_last)


def else_clause(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "else_clause":
        return lines
    _node = node.xpath("./statement")[0]
    _nodes = list(_node.getchildren())
    child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)
    connector = "└─" if is_last else "├─"
    node_tag = zh_tags.get(node.tag, node.tag)
    lines.append(_to_line(parent_prefix, connector, node_tag))
    for i, child in enumerate(_nodes):
        is_last_child = i == len(_nodes) - 1
        lines += xml2_flowchart(child, child_prefix, is_last=is_last_child)
    return lines


def switch_statement(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "switch_statement":
        return lines
    return _condition_and_statement(node, parent_prefix, is_last)


def case_statement(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "case_statement":
        return lines
    return _condition_and_statement(node, parent_prefix, is_last)


def do_statement(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "do_statement":
        return lines
    return _condition_and_statement(node, parent_prefix, is_last)


def while_statement(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "while_statement":
        return lines
    return _condition_and_statement(node, parent_prefix, is_last)


def variable(node, parent_prefix="", is_last=False):
    if node.tag != "variable":
        return []
    _node = node.getchildren()[0]
    return xml2_flowchart(_node, parent_prefix, is_last=is_last, is_root=False)


def init_declarator(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "init_declarator":
        return lines
    _lines = _lhs_op_rhs(node, parent_prefix, is_last)
    if len(_lines) == 1:
        return _lines
    node_tag = zh_tags.get(node.tag, node.tag)
    connector = _connector(is_last)
    lines.append(_to_line(parent_prefix, connector, node_tag))
    lines += _lines
    return lines


def initializer_pair(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "initializer_pair":
        return lines
    text = []
    _node = node.xpath("./left_operand")[0]
    text.append(_node.text.strip())
    _node = node.xpath("./operator")[0]
    text.append(_node.text.strip())
    _node = node.xpath("./right_operand/*")[0]
    if _node.tag in SINGLE_NODES:
        text.append(_node.text.strip())
    else:
        child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)
        _lines = xml2_flowchart(_node, child_prefix, is_last=False)
        if len(_lines) == 1:
            text.append(_lines[0]["text"])
        else:
            lines += _lines
    connector = "└─" if is_last else "├─"
    if len(lines) > 0:
        text = " ".join(text)
        lines.insert(0, _to_line(child_prefix, connector, text))
        lines.insert(0, _to_line(parent_prefix, connector, node.tag))
    else:
        lines.append(_to_line(parent_prefix, connector, " ".join(text)))
    return lines


def goto_statement(node, parent_prefix="", is_last=False):
    if node.tag != "goto_statement":
        return []
    text = node.xpath("./statement_identifier")[0].text.strip()
    connector = "└─" if is_last else "├─"
    return [{"prefix": parent_prefix, "connector": connector, "text": f"goto {text}"}]


def array_declarator(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "array_declarator":
        return lines
    # name
    _node = node.xpath("./array_name/*")[0]
    if _node.tag in SINGLE_NODES:
        name = _node.text.strip()
    else:
        _lines = xml2_flowchart(_node, parent_prefix, is_last)
        if len(_lines) == 1:
            name = _lines[0]["text"]
        else:
            return lines
    # dimensions
    _nodes = node.xpath("./array_size_list/*")
    _list = []
    for child in _nodes:
        if child.tag in SINGLE_NODES:
            _list.append(child.text.strip())
        else:
            _lines = xml2_flowchart(child, parent_prefix, is_last)
            if len(_lines) == 1:
                _list.append(_lines[0]["text"])
            else:
                return lines
    connector = "└─" if is_last else "├─"
    text = f"{name}["
    for l in _list:
        text += f"{l}"
    text += "]"
    return [_to_line(parent_prefix, connector, text)]


def _collapse_node(node, parent_prefix="", is_last=False, separator=" "):
    lines = []
    text = []
    _nodes = list(node.getchildren())
    connector = "└─" if is_last else "├─"
    previous_connector = "└─" if is_last else "├─"
    for i, child in enumerate(_nodes):
        is_child_last = i == len(_nodes) - 1
        current_connector = "└─" if is_child_last else "├─"
        _lines = xml2_flowchart(child, parent_prefix, is_child_last)
        if len(_lines) == 1:
            text.append(_lines[0]["text"])
        else:
            if len(text) > 0:
                lines.append(_to_line(parent_prefix, previous_connector, separator.join(text)))
                text = []
            lines += _lines
        previous_connector = current_connector
    if len(text) > 0:
        lines.append(_to_line(parent_prefix, connector, separator.join(text)))
    return lines


def declarator_type_list(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "declarator_type_list":
        return lines
    child_prefix = _child_prefix(parent_prefix, is_last)
    _lines = _collapse_node(node, child_prefix, is_last)
    if len(_lines) == 1:
        return _lines
    node_tag = zh_tags.get(node.tag, node.tag)
    connector = _connector(is_last)
    lines.append(_to_line(parent_prefix, connector, node_tag))
    lines += _lines
    return lines


def declarator_list(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "declarator_list":
        return lines
    child_prefix = _child_prefix(parent_prefix, is_last)
    _lines = _collapse_node(node, child_prefix, is_last, ", ")
    if len(_lines) == 1:
        return _lines
    node_tag = zh_tags.get(node.tag, node.tag)
    connector = _connector(is_last)
    lines.append(_to_line(parent_prefix, connector, node_tag))
    lines += _lines
    return lines


def declaration(node, parent_prefix="", is_last=False, is_root=False):
    lines = []
    if node.tag != "declaration":
        return lines
    if is_root:
        node_tag = zh_tags.get(node.tag, node.tag)
        lines.append(f"[{node_tag}]")
        parent_prefix = ""
        is_last = True
    lines += _collapse_node(node, parent_prefix, is_last)
    return lines


def parameter_list(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "parameter_list":
        return lines
    node_tag = zh_tags.get(node.tag, node.tag)
    child_prefix = _child_prefix(parent_prefix, is_last)
    _lines = _collapse_node(node, child_prefix, is_last, ", ")
    connector = _connector(is_last)
    if len(_lines) == 1:
        text = f"{node_tag}: " + _lines[0]["text"]
        return [_to_line(parent_prefix, connector, text)]
    lines.append(_to_line(parent_prefix, connector, node_tag))
    lines += _lines
    return lines


def parameter(node, parent_prefix="", is_last=False):
    if node.tag != "parameter":
        return []
    return _collapse_node(node, parent_prefix, is_last)


def return_type(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "return_type":
        return lines
    node_tag = zh_tags.get(node.tag, node.tag)
    child_prefix = _child_prefix(parent_prefix, is_last)
    _lines = _collapse_node(node, child_prefix, is_last)
    connector = _connector(is_last)
    if len(_lines) == 1:
        text = f"{node_tag}: " + _lines[0]["text"]
        return [_to_line(parent_prefix, connector, text)]
    lines.append(_to_line(parent_prefix, connector, node_tag))
    lines += _lines
    return lines


def return_statement(node, parent_prefix="", is_last=False):
    if node.tag != "return_statement":
        return []
    text = ""
    _node = node.getchildren()[0]
    if _node.tag in SINGLE_NODES:
        text += _node.text.strip()
    elif _node.tag == "bool_type":
        text += _node.text.strip()
    elif _node.tag == "semicolon":
        text += _node.text.strip()
    else:
        _lines = xml2_flowchart(_node, parent_prefix)
        if len(_lines) == 1:
            text += _lines[0]["text"]
        else:
            return _lines
    connector = "└─" if is_last else "├─"
    return [{"prefix": parent_prefix, "connector": connector, "text": f"return {text}"}]


def single_node(node, parent_prefix="", is_last=False):
    if node.tag in SINGLE_NODES:
        connector = "└─" if is_last else "├─"
        return [
            {"prefix": parent_prefix, "connector": connector, "text": node.text.strip()}
        ]


def function_definition(node, parent_prefix="", is_last=False, is_root=False):
    lines = []
    if node.tag != "function_definition":
        return lines
    _node = node.xpath("./function_head/function_name")[0]
    name = _node.text.strip()
    if is_root:
        child_prefix = "   " * 0
        node_tag = zh_tags.get(node.tag, node.tag)
        # lines.append(f"[{node_tag}]")
        lines.append(f"[{name}()]")
    else:
        child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)
    _node = node.xpath("./function_head")[0]
    lines += xml2_flowchart(_node, child_prefix, is_last=False)
    _node = node.xpath("./function_body")[0]
    lines += xml2_flowchart(_node, child_prefix, is_last=True)
    return lines


def _condition_statement(node, parent_prefix="", is_last=False):
    lines = []
    # if 条件
    _node = node.xpath("./condition/*")[0]
    _lines = xml2_flowchart(_node, parent_prefix, is_last=False)
    # 不满足单行合并的条件，就跳过
    if len(_lines) > 1:
        return lines
    if _node := node.xpath("./text"):
        text = _node[0].text.strip()
        node_tag = zh_tags.get(text, text)
    else:
        node_tag = zh_tags.get(node.tag, node.tag)
    text = f"{node_tag}: {_lines[0]["text"]}"
    connector = "└─" if is_last else "├─"
    lines.append(_to_line(parent_prefix, connector, text))
    # if statement
    _node = node.xpath("./statement")[0]
    _nodes = list(_node.getchildren())
    child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)
    for i, child in enumerate(_nodes):
        is_last_child = i == len(_nodes) - 1
        lines += xml2_flowchart(child, child_prefix, is_last=is_last_child)
    return lines


def field_declaration(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "field_declaration":
        return lines
    return _collapse_node(node, parent_prefix, is_last)


def _child_prefix(parent_prefix, is_last):
    return parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)


def _connector(is_last):
    return "└─" if is_last else "├─"


def struct_specifier(node, parent_prefix="", is_last=False, is_root=False):
    lines = []
    if node.tag != "struct_specifier":
        return lines
    node_tag = zh_tags.get(node.tag, node.tag)
    if is_root:
        lines.append(f"[{node_tag}]")
        child_prefix = ""
        is_last = True
    else:
        connector = _connector(is_last)
        lines.append(_to_line(parent_prefix, connector, node_tag))
        child_prefix = _child_prefix(parent_prefix, is_last)
    _lines = _collapse_node(node, child_prefix, is_last)
    if len(_lines) == 1:
        text = f"struct {_lines[0]['text']}"
        return [_to_line(parent_prefix, connector, text)]
    lines += _lines
    return lines


def iterate_macro_head(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "iterate_macro_head":
        return lines
    _nodes = list(node.getchildren())
    if len(_nodes) == 1:
        return xml2_flowchart(_nodes[0], parent_prefix, is_last=is_last, is_root=False)
    return lines


def iterate_macro_body(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag!= "iterate_macro_body":
        return lines
    _nodes = list(node.getchildren())
    for i, child in enumerate(_nodes):
        is_last_child = i == len(_nodes) - 1
        lines += xml2_flowchart(child, parent_prefix, is_last_child)
    return lines


def iterate_macro(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "iterate_macro":
        return lines
    # head
    _node = node.xpath("./iterate_macro_head")[0]
    _lines = xml2_flowchart(_node, parent_prefix, is_last=False)
    if len(_lines) > 1:
        return lines
    head = _lines[0]["text"]
    connector = "└─" if is_last else "├─"
    lines.append(_to_line(parent_prefix, connector, head))
    _node = node.xpath("./iterate_macro_body")[0]
    child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)
    lines += xml2_flowchart(_node, child_prefix, is_last=True)
    return lines


def preproc_if(node, parent_prefix="", is_last=False):
    if node.tag != "preproc_if":
        return []
    return _condition_statement(node, parent_prefix, is_last)


def preproc_elif(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag!= "preproc_elif":
        return lines
    return _condition_statement(node, parent_prefix, is_last)


def preproc_else(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "preproc_else":
        return lines
    node_tag = zh_tags.get(node.tag, node.tag)
    text = f"{node_tag}"
    connector = "└─" if is_last else "├─"
    lines.append(_to_line(parent_prefix, connector, text))
    # if statement
    _node = node.xpath("./statement")[0]
    _nodes = list(_node.getchildren())
    child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)
    for i, child in enumerate(_nodes):
        is_last_child = i == len(_nodes) - 1
        lines += xml2_flowchart(child, child_prefix, is_last=is_last_child)
    return lines


def preproc_ifdef(node, parent_prefix="", is_last=False):
    if node.tag != "preproc_ifdef":
        return []
    return _condition_statement(node, parent_prefix, is_last)


def preproc_defined(node, parent_prefix="", is_last=False):
    lines = []
    if node.tag != "preproc_defined":
        return lines
    _lines = _collapse_node(node, parent_prefix, is_last)
    if len(_lines) == 1:
        text = f"defined({_lines[0]['text']})"
        connector = _connector(is_last)
        return [_to_line(parent_prefix, connector, text)]
    lines += _lines
    return lines


def xml2_flowchart(node, parent_prefix="", is_last=False, is_root=False):
    """将XML节点转换为文本流程图"""
    lines = []
    node_tag = node.tag

    # 使用字典映射处理函数
    handlers = {
        "function_definition": function_definition,
        "field_expression": field_expression,
        "binary_expression": binary_expression,
        "unary_expression": unary_expression,
        "pointer_expression": pointer_expression,
        "conditional_expression": conditional_expression,
        "pointer_declarator": pointer_declarator,
        "call_expression": call_expression,
        "assignment_expression": assignment_expression,
        "expression_statement": expression_statement,
        "for_statement": for_statement,
        "subscript_expression": subscript_expression,
        "update_expression": update_expression,
        "parenthesized_expression": parenthesized_expression,
        "cast_expression": cast_expression,
        "sizeof_expression": sizeof_expression,
        "initializer_pair": initializer_pair,
        "declaration": declaration,
        "declarator_type_list": declarator_type_list,
        "declarator_list": declarator_list,
        "array_declarator": array_declarator,
        "variable": variable,
        "init_declarator": init_declarator,
        "goto_statement": goto_statement,
        "parameter_list": parameter_list,
        "parameter": parameter,
        "return_type": return_type,
        "return_statement": return_statement,
        "if_statement": if_statement,
        "elseif_clause": elseif_clause,
        "else_clause": else_clause,
        "switch_statement": switch_statement,
        "case_statement": case_statement,
        "do_statement": do_statement,
        "while_statement": while_statement,
        "type_descriptor": type_descriptor,
        # single node
        "identifier": single_node,
        "break_statement": single_node,
        "continue_statement": single_node,
        "null": single_node,
        "bool_identifier": single_node,
        "number_literal": single_node,
        "char_literal": single_node,
        "string_literal": single_node,
        "concatenated_string": concatenated_string,
        "type_qualifier": single_node,
        "type_identifier": single_node,
        "field_identifier": single_node,
        "primitive_type": single_node,
        "asterisk": single_node,
        "default": single_node,
        "storage_class_specifier": single_node,
        "sized_type_specifier": single_node,
        "struct_specifier": struct_specifier,
        "field_declaration": field_declaration,
        "iterate_macro": iterate_macro,
        "iterate_macro_head": iterate_macro_head,
        "iterate_macro_body": iterate_macro_body,
        "preproc_if": preproc_if,
        "preproc_elif": preproc_elif,
        "preproc_else": preproc_else,
        "preproc_ifdef": preproc_ifdef,
        "preproc_defined": preproc_defined,
    }

    if handler := handlers.get(node_tag):
        if node_tag in ["function_definition", "declaration", "struct_specifier"]:
            lines = handler(node, parent_prefix, is_last, is_root)
        else:
            lines = handler(node, parent_prefix, is_last)
        if len(lines) > 0:
            return lines

    # 新增文本内容处理
    node_text = node.text.strip() if node.text else ""

    node_name = zh_tags.get(node_tag, node_tag)
    if node_text:
        node_name += f": {node_text}"

    if is_root:
        child_prefix = "   " * 0
        if node.tag == "root":
            _node = node.xpath("./*")[0]
            # 跳过 root 节点
            lines += xml2_flowchart(_node, child_prefix, is_root=True)
            return lines
    else:
        connector = "└─" if is_last else "├─"
        lines.append(
            {"prefix": parent_prefix, "connector": connector, "text": node_name}
        )
        child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)

    children = list(node)
    for i, child in enumerate(children):
        is_last_child = i == len(children) - 1
        lines.extend(
            xml2_flowchart(child, child_prefix, is_last_child, is_root=False)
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
