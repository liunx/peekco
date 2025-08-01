# flowchart.py
import sys


zh_tags = {
    "root": "根节点",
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
    "cast_expression": "类型转换",
    "declaration": "变量声明",
    "declarator_list": "变量列表",
    "init_declarator": "变量初始化",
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
    "field_declaration": "成员",
    "field_declaration_list": "成员列表",
    "labeled_statement": "跳转点",
    "return_type": "返回类型",
    "return_statement": "返回",
    "goto_statement": "跳转到",
    "type_definition": "类型定义",
    "iterate_macro": "迭代宏函数",
    "iterate_macro_head": "迭代宏函数头",
    "iterate_macro_body": "迭代宏函数体",
    "initializer_list": "初始化列表",
    "preproc_if": "#如果",
    "preproc_ifdef": "#如果定义",
    "preproc_ifndef": "#如果未定义",
    "#if": "#如果",
    "#ifdef": "#如果定义",
    "#ifndef": "#如果未定义",
    "preproc_elif": "#或者",
    "preproc_else": "#否则",
    "comment": "注释",
    "enumerator_list": "枚举列表",
    "enum_specifier": "枚举类型",
}

INDENT_LAST = "   "
INDENT_CONT = "│  "

SYMBOL_CONT = "├─"
SYMBOL_STOP = "└─"

CIRCLE_EMOJIS = {
    "red": "🔴",
    "orange": "🟠",
    "yellow": "🟡",
    "green": "🟢",
    "blue": "🔵",
    "purple": "🟣",
    "brown": "🟤",
    "black": "⚫️",
    "white": "⚪️",
}


# Helper functions
def get_color_emoji(color):
    return CIRCLE_EMOJIS.get(color, "")


def _child_prefix(parent_prefix, is_last):
    return parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)


def _connector(is_last):
    return SYMBOL_STOP if is_last else SYMBOL_CONT


def _lhs_op_rhs(node, parent_prefix="", is_last=False, sep=" ", path=""):
    lines = []
    text = []
    attrib = dict(node.attrib) if node.attrib else {}
    connector = _connector(is_last)
    child_prefix = _child_prefix(parent_prefix, is_last)
    # left operand
    _node = node.xpath("./left_operand")[0]
    if len(_node.getchildren()) > 1:
        _lines = _node_to_lines(_node, child_prefix, path=path+"/1")
    else:
        _lines = xml2_flowchart(_node.getchildren()[0], child_prefix, path=path+"/1")
    if len(_lines) == 1:
        if _lines[0]["attrib"] and len(_node.getchildren()) > 1:
            lines += _lines
        else:
            text.append(_lines[0]["text"])
            attrib.update(_lines[0]["attrib"])
    else:
        lines += _lines
    # operator
    _node = node.xpath("./operator")[0]
    text.append(_node.text.strip())
    # right operand
    _node = node.xpath("./right_operand")[0]
    if len(_node.getchildren()) > 1:
        _lines = _node_to_lines(_node, child_prefix, is_last=True, path=path+"/2")
    else:
        _lines = xml2_flowchart(_node.getchildren()[0], child_prefix, is_last=True, path=path+"/2")
    if len(_lines) == 1:
        if _lines[0]["attrib"] and len(_node.getchildren()) > 1:
            if len(text) > 0:
                text = " ".join(text)
                lines.append(_to_line(child_prefix, SYMBOL_CONT, text, attrib, path=path+"/1"))
                text = []
                attrib = {}
            lines += _lines
        else:
            text.append(_lines[0]["text"])
            attrib.update(_lines[0]["attrib"])
    else:
        if len(text) > 0:
            text = " ".join(text)
            lines.append(_to_line(parent_prefix, connector, text, attrib, path=path))
            text = []
            attrib = {}
        lines += _lines
    if len(text) > 0:
        if len(lines) > 0:
            lines.append(_to_line(child_prefix, SYMBOL_STOP, sep.join(text), attrib, path=path+"/1"))
        else:
            lines.append(_to_line(parent_prefix, connector, sep.join(text), attrib, path=path))
    return lines


def _to_line(prefix, connector, text, attrib={}, path="", in_preproc=None):
    return {
        "prefix": prefix,
        "connector": connector,
        "text": text,
        "attrib": attrib,
        "path": path,
        "in_preproc": in_preproc,
    }


def _op_operand(node, parent_prefix="", is_last=False, sep="", path=""):
    text = []
    lines = []
    attrib = {}
    # operator
    text.append(node.xpath("./operator")[0].text.strip())
    # operand
    _node = node.xpath("./operand")[0]
    _lines = _node_to_lines(_node, parent_prefix, is_last=True, path=path)
    if len(_lines) == 1:
        text.append(_lines[0]["text"])
        attrib.update(_lines[0]["attrib"])
    else:
        lines += _lines
    if len(text) > 0:
        connector = _connector(is_last)
        lines.append(_to_line(parent_prefix, connector, sep.join(text), attrib, path))
    return lines


def _condition_and_statement(node, parent_prefix="", is_last=False, path=""):
    lines = []
    node_tag = zh_tags.get(node.tag, node.tag)
    connector = _connector(is_last)
    child_prefix = _child_prefix(parent_prefix, is_last)
    # text: #ifdef/#ifndef/...
    if node.tag in ["preproc_if", "preproc_ifdef", "preproc_ifndef"]:
        text = node.xpath("./text")[0].text.strip()
        node_tag = zh_tags.get(text, text)
    # condition
    _node = node.xpath("./condition")[0]
    sep = ", "
    if node.tag == "for_statement":
        sep = "; "
    # condition may empty!
    _lines = []
    if len(_node.getchildren()) > 0:
        _lines = _node_to_lines(_node, child_prefix, sep=sep, path=path+"/1")
    if len(_lines) == 0:
        lines.append(_to_line(parent_prefix, connector, node_tag, path=path))
    elif len(_lines) == 1:
        text = f"{node_tag}: {_lines[0]['text']}"
        lines.append(_to_line(parent_prefix, connector, text, _lines[0]["attrib"], path=path))
    else:
        lines.append(_to_line(parent_prefix, connector, node_tag, path=path))
        lines += _lines
    # statement
    _node = node.xpath("./statement")[0]
    if len(_node.getchildren()) == 1:
        _node = _node.getchildren()[0]
    _nodes = list(_node.getchildren())
    for i, child in enumerate(_nodes):
        is_child_last = i == len(_nodes) - 1
        lines += xml2_flowchart(child, child_prefix, is_last=is_child_last, path=path+f"/{i+1}")
    return lines


def _collapse_node(node, parent_prefix="", is_last=False, sep=" ", path=""):
    lines = []
    text = []
    attrib = dict(node.attrib) if node.attrib else {}
    _nodes = []
    for child in node.getchildren():
        if child.get("skip", "false") == "false":
            child.attrib.update(attrib)
            _nodes.append(child)
    connector = _connector(is_last)
    previous_connector = connector
    index = 1
    for i, child in enumerate(_nodes):
        is_child_last = i == len(_nodes) - 1
        current_connector = SYMBOL_STOP if is_child_last else SYMBOL_CONT
        _lines = xml2_flowchart(child, parent_prefix, is_child_last, path=path+f"/{index}")
        if len(_lines) == 1:
            text.append(_lines[0]["text"])
            attrib.update(_lines[0]["attrib"])
        else:
            if len(text) > 0:
                lines.append(_to_line(parent_prefix, previous_connector, sep.join(text), attrib, path=path+f"/{index}"))
                index += 1
                text = []
                attrib = {}
            # re-parse the node again, because index changed!
            lines += xml2_flowchart(child, parent_prefix, is_child_last, path=path+f"/{index}")
            index += 1
        previous_connector = current_connector
    if len(text) > 0:
        if len(text) == len(_nodes):
            lines.append(_to_line(parent_prefix, connector, sep.join(text), attrib, path=path))
        else:
            lines.append(_to_line(parent_prefix, SYMBOL_STOP, sep.join(text), attrib, path=path+f"/{index}"))
    return lines


def _node_to_lines(node, parent_prefix="", is_last=False, sep=" ", with_tag=False, path=""):
    lines = []
    attrib = dict(node.attrib) if node.attrib else {}
    node_tag = zh_tags.get(node.tag, node.tag)
    child_prefix = _child_prefix(parent_prefix, is_last)
    lines = _collapse_node(node, child_prefix, is_last, sep, path=path)
    connector = _connector(is_last)
    if len(lines) == 1:
        text = ""
        if with_tag:
            text += f"{node_tag}: "
        text += lines[0]["text"]
        if res := node.attrib.get("path", None):
            text += f' [path="{res}"]'
        attrib.update(lines[0]["attrib"])
        return [_to_line(parent_prefix, connector, text, attrib, path=path)]
    lines.insert(0, _to_line(parent_prefix, connector, node_tag, attrib, path=path))
    return lines


def concatenated_string(node, parent_prefix="", is_last=False, path=""):
    return _collapse_node(node, parent_prefix, is_last, sep=" ", path=path)


def field_expression(node, parent_prefix="", is_last=False, path=""):
    return _lhs_op_rhs(node, parent_prefix, is_last, sep="", path=path)


def binary_expression(node, parent_prefix="", is_last=False, path=""):
    return _lhs_op_rhs(node, parent_prefix, is_last, path=path)


def call_expression(node, parent_prefix="", is_last=False, path=""):
    _node = None
    if res := node.xpath("./function_definition"):
        _node = res[0]
        _node.set("skip", "true")
    lines = _node_to_lines(node, parent_prefix, is_last, sep="", path=path)
    if len(lines) == 1 and _node is not None:
        child_prefix = _child_prefix(parent_prefix, is_last)
        lines += xml2_flowchart(_node, child_prefix, is_last, path=path+"/1")
        _node.set("skip", "false")
    return lines


def argument_list(node, parent_prefix="", is_last=False, path=""):
    lines = _node_to_lines(node, parent_prefix, is_last, sep=", ", path=path)
    if len(lines) == 1:
        lines[0]["text"] = f"({lines[0]['text']})"
    return lines


def unary_expression(node, parent_prefix="", is_last=False, path=""):
    return _op_operand(node, parent_prefix, is_last, path=path)


def pointer_expression(node, parent_prefix="", is_last=False, path=""):
    return _op_operand(node, parent_prefix, is_last, path=path)


def assignment_expression(node, parent_prefix="", is_last=False, path=""):
    return _lhs_op_rhs(node, parent_prefix, is_last, path=path)


def pointer_declarator(node, parent_prefix="", is_last=False, path=""):
    lines = []
    text = []
    attrib = {}
    child_prefix = _child_prefix(parent_prefix, is_last)
    # asterisk
    _node = node.xpath("./asterisk")[0]
    text.append(_node.text.strip())
    # declarator
    _node = node.xpath("./declarator")[0]
    _lines = _node_to_lines(_node, child_prefix, is_last=True)
    if len(_lines) == 1:
        text.append(_lines[0]["text"])
        attrib.update(_lines[0]["attrib"])
    else:
        if len(text) > 0:
            text = " ".join(text)
            lines.append(_to_line(child_prefix, SYMBOL_CONT, text, attrib, path+"/1"))
            text = []
            attrib = {}
        lines += _lines
    if len(text) > 0:
        text = " ".join(text)
        lines.append(_to_line(parent_prefix, SYMBOL_STOP, text, attrib, path))
    return lines


def subscript_expression(node, parent_prefix="", is_last=False, path=""):
    lines = []
    text = []
    attrib = {}
    # array expression
    _node = node.xpath("./array_expression")[0]
    _lines = _node_to_lines(_node, parent_prefix, is_last, path=path)
    if len(_lines) == 1:
        text.append(_lines[0]["text"])
        attrib.update(_lines[0]["attrib"])
    else:
        lines += _lines
    # array subscript
    _node = node.xpath("./index")[0]
    _lines = _node_to_lines(_node, parent_prefix, is_last=True, path=path)
    if len(_lines) == 1:
        text.append(f"[{_lines[0]["text"]}]")
        attrib.update(_lines[0]["attrib"])
    else:
        if len(text) > 0:
            lines.append(_to_line(parent_prefix, SYMBOL_CONT, "".join(text), attrib, path))
            text = []
            attrib = {}
        lines += _lines
    if len(text) > 0:
        lines.append(_to_line(parent_prefix, SYMBOL_STOP, "".join(text), attrib, path=path))
    return lines


def conditional_expression(node, parent_prefix="", is_last=False, path=""):
    # condition
    lines = []
    text = []
    attrib = {}
    _node = node.xpath("./condition")[0]
    _lines = _node_to_lines(_node, parent_prefix, path=path)
    if len(_lines) == 1:
        text.append(f"{_lines[0]['text']} ?")
        attrib.update(_lines[0]["attrib"])
    else:
        lines += _lines
    # true expr
    _node = node.xpath("./true_expr")[0]
    _lines = _node_to_lines(_node, parent_prefix, path=path)
    if len(_lines) == 1:
        text.append(f"{_lines[0]['text']} :")
        attrib.update(_lines[0]["attrib"])
    else:
        if len(text) > 0:
            text = " ".join(text)
            lines.append(_to_line(parent_prefix, SYMBOL_CONT, text, attrib, path))
            text = []
            attrib = {}
        lines += _lines
    # false expr
    _node = node.xpath("./false_expr")[0]
    _lines = _node_to_lines(_node, parent_prefix, is_last=True, path=path)
    if len(_lines) == 1:
        text.append(f"{_lines[0]['text']}")
    else:
        if len(text) > 0:
            text = " ".join(text)
            lines.append(_to_line(parent_prefix, SYMBOL_CONT, text, attrib, path))
            text = []
            attrib = {}
        lines += _lines
    if len(text) > 0:
        text = " ".join(text)
        lines.append(_to_line(parent_prefix, SYMBOL_STOP, text, attrib, path))
    return lines


def update_expression(node, parent_prefix="", is_last=False, path=""):
    return _node_to_lines(node, parent_prefix, is_last, sep="", path=path)


def parenthesized_expression(node, parent_prefix="", is_last=False, path=""):
    lines = _node_to_lines(node, parent_prefix, is_last, path=path)
    if len(lines) == 1:
        lines[0]["text"] = f"({lines[0]['text']})"
    return lines


def parenthesized_declarator(node, parent_prefix="", is_last=False, path=""):
    lines = _node_to_lines(node, parent_prefix, is_last, path=path)
    if len(lines) == 1:
        lines[0]["text"] = f"({lines[0]['text']})"
    return lines


def cast_expression(node, parent_prefix="", is_last=False, path=""):
    return _node_to_lines(node, parent_prefix, is_last, path=path)


def sizeof_expression(node, parent_prefix="", is_last=False, path=""):
    lines = _node_to_lines(node, parent_prefix, is_last, path=path)
    if len(lines) == 1:
        lines[0]["text"] = f"sizeof({lines[0]['text']})"
    return lines


def offsetof_expression(node, parent_prefix="", is_last=False, path=""):
    lines = _node_to_lines(node, parent_prefix, is_last, path=path, sep=", ")
    if len(lines) == 1:
        lines[0]["text"] = f"offsetof({lines[0]['text']})"
    return lines


def alignof_expression(node, parent_prefix="", is_last=False, path=""):
    lines = _node_to_lines(node, parent_prefix, is_last, path=path, sep=", ")
    if len(lines) == 1:
        lines[0]["text"] = f"__alignof__({lines[0]['text']})"
    return lines


def type_descriptor(node, parent_prefix="", is_last=False, path=""):
    lines = _node_to_lines(node, parent_prefix, is_last, path=path)
    if len(lines) == 1:
        lines[0]["text"] = f"({lines[0]['text']})"
    return lines


def expression_statement(node, parent_prefix="", is_last=False, path=""):
    if node.attrib:
        return _node_to_lines(node, parent_prefix, is_last, path=path)
    return xml2_flowchart(node.getchildren()[0], parent_prefix, is_last, path=path)


def for_statement(node, parent_prefix="", is_last=False, path=""):
    return _condition_and_statement(node, parent_prefix, is_last, path=path)


def condition(node, parent_prefix="", is_last=False, path=""):
    return _node_to_lines(node, parent_prefix, is_last, with_tag=True, path=path)


def statement(node, parent_prefix="", is_last=False, path=""):
    return _node_to_lines(node, parent_prefix, is_last, path=path)


def if_statement(node, parent_prefix="", is_last=False, path=""):
    return _condition_and_statement(node, parent_prefix, is_last, path=path)


def elseif_clause(node, parent_prefix="", is_last=False, path=""):
    return _condition_and_statement(node, parent_prefix, is_last, path=path)


def else_clause(node, parent_prefix="", is_last=False, path=""):
    lines = []
    node_tag = zh_tags.get(node.tag, node.tag)
    connector = _connector(is_last)
    child_prefix = _child_prefix(parent_prefix, is_last)
    lines.append(_to_line(parent_prefix, connector, node_tag, path=path))
    # statement
    _node = node.xpath("./statement")[0]
    _nodes = list(_node.getchildren())
    for i, child in enumerate(_nodes):
        is_child_last = i == len(_nodes) - 1
        lines += xml2_flowchart(child, child_prefix, is_last=is_child_last, path=path+f"/{i+1}")
    return lines


def switch_statement(node, parent_prefix="", is_last=False, path=""):
    return _condition_and_statement(node, parent_prefix, is_last, path=path)


def case_statement(node, parent_prefix="", is_last=False, path=""):
    return _condition_and_statement(node, parent_prefix, is_last, path=path)


def do_statement(node, parent_prefix="", is_last=False, path=""):
    return _condition_and_statement(node, parent_prefix, is_last, path=path)


def while_statement(node, parent_prefix="", is_last=False, path=""):
    return _condition_and_statement(node, parent_prefix, is_last, path=path)


def init_declarator(node, parent_prefix="", is_last=False, path=""):
    return _lhs_op_rhs(node, parent_prefix, is_last, path=path)


def initializer_pair(node, parent_prefix="", is_last=False, path=""):
    node_tag = zh_tags.get(node.tag, node.tag)
    lines = _lhs_op_rhs(node, parent_prefix, is_last, path=path)
    if len(lines) > 1:
        connector = _connector(is_last)
        lines.insert(0, _to_line(parent_prefix, connector, node_tag, path=path))
    return lines


def goto_statement(node, parent_prefix="", is_last=False, path=""):
    lines = []
    node_tag = zh_tags.get(node.tag, node.tag)
    child_prefix = _child_prefix(parent_prefix, is_last)
    _lines =_node_to_lines(node, child_prefix, is_last, path=path)
    if len(_lines) == 1:
        text = f"{node_tag}: {_lines[0]['text']}"
        connector = _connector(is_last)
        lines.append(_to_line(parent_prefix, connector, text, path=path))
    else:
        lines.insert(0, _to_line(parent_prefix, SYMBOL_STOP, node_tag, path=path))
    return lines


def array_declarator(node, parent_prefix="", is_last=False, path=""):
    lines = []
    text = []
    # name
    _node = node.xpath("./array_name")[0]
    _lines = _node_to_lines(_node, parent_prefix, is_last=False, path=path)
    if len(_lines) == 1:
        text.append(_lines[0]["text"])
    else:
        lines += _lines
    # dimensions
    _node = node.xpath("./array_size_list")[0]
    _nodes = list(_node.getchildren())
    for i, child in enumerate(_nodes):
        is_child_last = i == len(_nodes) - 1
        _lines = xml2_flowchart(child, parent_prefix, is_child_last, path=path+f"/{i+1}")
        connector = _connector(is_child_last)
        if len(_lines) == 1:
            text.append(f"[{_lines[0]["text"]}]")
        else:
            if len(text) > 0:
                lines.append(_to_line(parent_prefix, connector, "".join(text)), path=path+f"/{i}")
                text = []
            lines += _lines
    if len(text) > 0:
        lines.append(_to_line(parent_prefix, SYMBOL_STOP, "".join(text), path=path))
    return lines


def declarator_type_list(node, parent_prefix="", is_last=False, path=""):
    return _node_to_lines(node, parent_prefix, is_last, path=path)


def declarator_list(node, parent_prefix="", is_last=False, path=""):
    if len(node.getchildren()) == 1:
        return xml2_flowchart(node.getchildren()[0], parent_prefix, is_last, path=path)
    return _node_to_lines(node, parent_prefix, is_last, sep=", ", path=path)


def _lhs_rhs_node(node, lhs, rhs, parent_prefix="", is_last=False, path=""):
    lines = []
    text = []
    attrib = node.attrib
    node_tag = zh_tags.get(node.tag, node.tag)
    child_prefix = _child_prefix(parent_prefix, is_last)
    connector = _connector(is_last)
    # type list
    _node = node.xpath(f"./{lhs}")[0]
    _lines = xml2_flowchart(_node, child_prefix, is_last, path=path+"/1")
    if len(_lines) == 1:
        text.append(_lines[0]["text"])
        attrib.update(_lines[0]["attrib"])
    else:
        lines += _lines
    # declarator list
    _node = node.xpath(f"./{rhs}")[0]
    _lines = xml2_flowchart(_node, child_prefix, is_last=True, path=path+"/2")
    if len(_lines) == 1:
        text.append(_lines[0]["text"])
        attrib.update(_lines[0]["attrib"])
    else:
        if len(text) > 0:
            lines.append(_to_line(parent_prefix, connector, " ".join(text), attrib, path=path))
            text = []
            attrib = {}
        # re-parse the node again!
        lines += xml2_flowchart(_node, child_prefix, is_last=True, path=path+"/1")
    if len(text) > 0:
        if len(lines) > 0:
            lines.insert(0, _to_line(parent_prefix, connector, node_tag, path=path))
            lines.append(_to_line(child_prefix, SYMBOL_STOP, " ".join(text), attrib, path=path+"/2"))
        else:
            lines.append(_to_line(parent_prefix, connector, " ".join(text), attrib, path))
    return lines


def declaration(node, parent_prefix="", is_last=False, path=""):
    return _lhs_rhs_node(node, "declarator_type_list", "declarator_list", parent_prefix, is_last, path)


def parameter_list(node, parent_prefix="", is_last=False, path=""):
    # check if in function_definition
    _node = node.xpath("./../..")[0]
    if _node.tag == "function_definition":
        return _node_to_lines(node, parent_prefix, is_last, ", ", with_tag=True, path=path)
    lines = _node_to_lines(node, parent_prefix, is_last, ", ", path=path)
    text = ""
    if len(lines) == 1:
        text += f"({lines[0]["text"]})"
        lines[0]["text"] = text
    return lines


def parameter_declaration(node, parent_prefix="", is_last=False, path=""):
    return _node_to_lines(node, parent_prefix, is_last)


def return_type(node, parent_prefix="", is_last=False, path=""):
    return _node_to_lines(node, parent_prefix, is_last, with_tag=True, path=path)


def return_statement(node, parent_prefix="", is_last=False, path=""):
    lines = []
    node_tag = zh_tags.get(node.tag, node.tag)
    child_prefix = _child_prefix(parent_prefix, is_last)
    _lines =_node_to_lines(node, child_prefix, is_last, path=path+"/1")
    if len(_lines) == 1:
        text = f"{node_tag}"
        if _lines[0]["text"] != "":
            text += f": {_lines[0]['text']}"
        connector = _connector(is_last)
        lines.append(_to_line(parent_prefix, connector, text, path=path))
    else:
        lines.insert(0, _to_line(parent_prefix, SYMBOL_STOP, node_tag, path=path))
    return lines


def single_node(node, parent_prefix="", is_last=False, path=""):
    connector = _connector(is_last)
    text = node.text.strip() if node.text else ""
    return [_to_line(parent_prefix, connector, text, node.attrib, path=path)]


def function_definition(node, parent_prefix="", is_last=False, path="/1"):
    lines = []
    _node = node.xpath("./function_head/function_name")[0]
    text = f"{_node.text.strip()}()"
    if res := node.attrib.get("path", None):
        text += f"[{res}]"
    connector = _connector(is_last)
    lines.append(_to_line(parent_prefix, connector, text, attrib=node.attrib, path=path))
    child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)
    _node = node.xpath("./function_head")[0]
    lines += xml2_flowchart(_node, child_prefix, is_last=False, path=path+"/1")
    _node = node.xpath("./function_body")[0]
    lines += xml2_flowchart(_node, child_prefix, is_last=True, path=path+"/2")
    return lines


def bitfield_clause(node, parent_prefix="", is_last=False, path=""):
    _nodes = list(node.getchildren())
    lines = xml2_flowchart(_nodes[0], parent_prefix, is_last, path=path)
    text = f": {lines[0]['text']}"
    connector = _connector(is_last)
    return [_to_line(parent_prefix, connector, text, path=path)]


def field_declaration(node, parent_prefix="", is_last=False, path=""):
    return _node_to_lines(node, parent_prefix, is_last, path=path)


def struct_specifier(node, parent_prefix="", is_last=False, is_root=False, path=""):
    lines = []
    if node.tag != "struct_specifier":
        return lines
    node_tag = zh_tags.get(node.tag, node.tag)
    connector = _connector(is_last)
    lines.append(_to_line(parent_prefix, connector, node_tag, path=path))
    child_prefix = _child_prefix(parent_prefix, is_last)
    _lines = _collapse_node(node, child_prefix, is_last, path=path)
    if len(_lines) == 1:
        text = f"struct {_lines[0]['text']}"
        attrib = _lines[0]["attrib"]
        return [_to_line(parent_prefix, connector, text, attrib, path)]
    lines += _lines
    return lines


def attribute_specifier(node, parent_prefix="", is_last=False, path=""):
    lines = _node_to_lines(node, parent_prefix, is_last, path=path)
    if len(lines) == 1:
        lines[0]["text"] = f"__attribute__{lines[0]['text']}"
    return lines


def type_definition(node, parent_prefix="", is_last=False, path=""):
    lines = []
    text = []
    attrib = {}
    connector = _connector(is_last)
    _nodes = list(node.getchildren())
    child_prefix = _child_prefix(parent_prefix, is_last)
    node_tag = zh_tags.get(node.tag, node.tag)
    # specifier
    _lines = xml2_flowchart(_nodes[0], child_prefix, is_last, path=path+"/1")
    if len(_lines) == 1:
        text.append(_lines[0]["text"])
        attrib.update(_lines[0]["attrib"])
    else:
        lines += _lines
    # declarator
    _lines = xml2_flowchart(_nodes[1], child_prefix, is_last, path=path+"/2")
    if len(_lines) == 1:
        text.append(_lines[0]["text"])
        attrib.update(_lines[0]["attrib"])
    else:
        if len(text) > 0:
            lines.append(_to_line(child_prefix, SYMBOL_CONT, "".join(text), attrib, path=path+"/1"))
            text = []
            attrib = {}
        lines += _lines
    if len(text) > 0 and len(lines) > 0:
        lines.insert(0, _to_line(parent_prefix, connector, node_tag, attrib, path=path))
        lines.append(_to_line(child_prefix, SYMBOL_STOP, "".join(text), attrib, path=path+"/2"))
    else:
        text = "typedef " + " ".join(text)
        lines.append(_to_line(parent_prefix, connector, text, attrib, path=path))
    return lines


def iterate_macro_head(node, parent_prefix="", is_last=False, path=""):
    return _node_to_lines(node, parent_prefix, is_last, path=path)


def iterate_macro_body(node, parent_prefix="", is_last=False, path=""):
    return _node_to_lines(node, parent_prefix, is_last, path=path)


def iterate_macro(node, parent_prefix="", is_last=False, path=""):
    lines = []
    # head
    _node = node.xpath("./iterate_macro_head")[0]
    _lines = xml2_flowchart(_node, parent_prefix, is_last=False, path=path)
    if len(_lines) > 1:
        return lines
    head = _lines[0]["text"]
    connector = SYMBOL_STOP if is_last else SYMBOL_CONT
    lines.append(_to_line(parent_prefix, connector, head, path=path))
    _node = node.xpath("./iterate_macro_body")[0]
    child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)
    lines += xml2_flowchart(_node, child_prefix, is_last=True, path=path+"/1")
    return lines


def preproc_if(node, parent_prefix="", is_last=False, path=""):
    return _condition_and_statement(node, parent_prefix, is_last, path=path)


def preproc_elif(node, parent_prefix="", is_last=False, path=""):
    return _condition_and_statement(node, parent_prefix, is_last, path=path)


def preproc_else(node, parent_prefix="", is_last=False, path=""):
    lines = []
    node_tag = zh_tags.get(node.tag, node.tag)
    connector = _connector(is_last)
    child_prefix = _child_prefix(parent_prefix, is_last)
    lines.append(_to_line(parent_prefix, connector, node_tag, path=path))
    # statement
    _node = node.xpath("./statement")[0]
    _nodes = list(_node.getchildren())
    for i, child in enumerate(_nodes):
        is_child_last = i == len(_nodes) - 1
        lines += xml2_flowchart(child, child_prefix, is_last=is_child_last, path=path+f"/{i+1}")
    return lines


def preproc_ifdef(node, parent_prefix="", is_last=False, path=""):
    return _condition_and_statement(node, parent_prefix, is_last, path=path)


def preproc_defined(node, parent_prefix="", is_last=False, path=""):
    lines = _node_to_lines(node, parent_prefix, is_last, path=path)
    if len(lines) == 1:
        lines[0]["text"] = f"#defined({lines[0]['text']})"
    return lines


def preproc_include(node, parent_prefix="", is_last=False, path=""):
    lines = _node_to_lines(node, parent_prefix, is_last, path=path)
    if len(lines) == 1:
        lines[0]["text"] = f"#include {lines[0]['text']}"
    return lines


def preproc_call(node, parent_prefix="", is_last=False, path=""):
    return _node_to_lines(node, parent_prefix, is_last, path=path)


def preproc_def(node, parent_prefix="", is_last=False, path=""):
    lines = _node_to_lines(node, parent_prefix, is_last, path=path)
    if len(lines) == 1:
        lines[0]["text"] = f"#define {lines[0]['text']}"
    return lines


def preproc_function_def(node, parent_prefix="", is_last=False, path=""):
    return _node_to_lines(node, parent_prefix, is_last, path=path)


def preproc_comment(node, parent_prefix="", is_last=False, path=""):
    # FIXME: parsing preproc_comment
    text = node.text.strip("//").strip()
    connector = _connector(is_last)
    return [_to_line(parent_prefix, connector, text, path=path)]


def preproc_block(node, parent_prefix="", is_last=False, path=""):
    lines = []
    _nodes = list(node.getchildren())
    connector = _connector(is_last)
    # preproc_comment
    _lines = xml2_flowchart(_nodes[0], parent_prefix, is_last, path=path)
    lines.append(_to_line(parent_prefix, connector, _lines[0]["text"], path=path))
    # preproc_block
    child_prefix = _child_prefix(parent_prefix, is_last)
    for i, child in enumerate(_nodes[1:]):
        is_child_last = i == len(_nodes[1:]) - 1
        lines += xml2_flowchart(child, child_prefix, is_last=is_child_last, path=path+f"/{i+1}")
    return lines


def initializer_list(node, parent_prefix="", is_last=False, path=""):
    return _node_to_lines(node, parent_prefix, is_last, path=path, sep=", ")


def compound_literal_expression(node, parent_prefix="", is_last=False, path=""):
    lines = []
    text = []
    attrib = {}
    connector = _connector(is_last)
    child_prefix = _child_prefix(parent_prefix, is_last)
    node_tag = zh_tags.get(node.tag, node.tag)
    _nodes = list(node.getchildren())
    # type
    _lines = xml2_flowchart(_nodes[0], child_prefix, is_last, path=path+"/1")
    if len(_lines) == 1:
        text.append(_lines[0]["text"])
        attrib.update(_lines[0]["attrib"])
    else:
        lines += _lines
    # initializer_list
    _lines = xml2_flowchart(_nodes[1], child_prefix, is_last, path=path+"/2")
    if len(_lines) == 1:
        text.append(f"{{{_lines[0]["text"]}}}")
        attrib.update(_lines[0]["attrib"])
    else:
        if len(text) > 0:
            lines.append(_to_line(child_prefix, SYMBOL_CONT, "".join(text), attrib, path=path+"/1"))
            text = []
            attrib = {}
        lines += _lines
    if len(text) > 0 and len(lines) > 0:
        lines.insert(0, _to_line(parent_prefix, connector, node_tag, attrib, path=path))
        lines.append(_to_line(child_prefix, SYMBOL_STOP, "".join(text), attrib, path=path+"/2"))
    else:
        text = " ".join(text)
        lines.append(_to_line(parent_prefix, connector, text, attrib, path=path))
    return lines


def union_specifier(node, parent_prefix="", is_last=False, path=""):
    lines = _node_to_lines(node, parent_prefix, is_last, path=path)
    if len(lines) == 1:
        lines[0]["text"] = f"union {lines[0]['text']}"
    return lines


def field_designator(node, parent_prefix="", is_last=False, path=""):
    lines = _node_to_lines(node, parent_prefix, is_last, path=path)
    if len(lines) == 1:
        lines[0]["text"] = f".{lines[0]['text']}"
    return lines


def subscript_designator(node, parent_prefix="", is_last=False, path=""):
    lines = _node_to_lines(node, parent_prefix, is_last, path=path)
    if len(lines) == 1:
        lines[0]["text"] = f"[{lines[0]['text']}]"
    return lines


def subscript_range_designator(node, parent_prefix="", is_last=False, path=""):
    lines = _node_to_lines(node, parent_prefix, is_last, path=path, sep="...")
    return lines


def abstract_parenthesized_declarator(node, parent_prefix="", is_last=False, path=""):
    lines = _node_to_lines(node, parent_prefix, is_last, path=path)
    if len(lines) == 1:
        lines[0]["text"] = f"({lines[0]['text']})"
    return lines


def comma_expression(node, parent_prefix="", is_last=False, path=""):
    lines = _node_to_lines(node, parent_prefix, is_last, path=path, sep=", ")
    return lines


def xml2_flowchart(node, parent_prefix="", is_last=False, is_root=False, path="/1"):
    """将XML节点转换为文本流程图"""
    lines = []
    node_tag = node.tag

    # 使用字典映射处理函数
    handlers = {
        "function_definition": function_definition,
        "function_declarator": _node_to_lines,
        "field_expression": field_expression,
        "binary_expression": binary_expression,
        "unary_expression": unary_expression,
        "pointer_expression": pointer_expression,
        "conditional_expression": conditional_expression,
        "pointer_declarator": pointer_declarator,
        "call_expression": call_expression,
        "argument_list": argument_list,
        "assignment_expression": assignment_expression,
        "expression_statement": expression_statement,
        "for_statement": for_statement,
        "subscript_expression": subscript_expression,
        "update_expression": update_expression,
        "parenthesized_expression": parenthesized_expression,
        "parenthesized_declarator": parenthesized_declarator,
        "cast_expression": cast_expression,
        "sizeof_expression": sizeof_expression,
        "offsetof_expression": offsetof_expression,
        "alignof_expression": alignof_expression,
        "initializer_pair": initializer_pair,
        "declaration": declaration,
        "declarator_type_list": declarator_type_list,
        "declarator_list": declarator_list,
        "declarator": _node_to_lines,
        "array_declarator": array_declarator,
        "init_declarator": init_declarator,
        "goto_statement": goto_statement,
        "parameter_list": parameter_list,
        "parameter_declaration": _node_to_lines,
        "return_type": return_type,
        "return_statement": return_statement,
        "if_statement": if_statement,
        "elseif_clause": elseif_clause,
        "else_clause": else_clause,
        "switch_statement": switch_statement,
        "case_statement": case_statement,
        "do_statement": do_statement,
        "while_statement": while_statement,
        "condition": condition,
        "statement": statement,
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
        "statement_identifier": single_node,
        "primitive_type": single_node,
        "asterisk": single_node,
        "default": single_node,
        "blank_type": single_node,
        "storage_class_specifier": single_node,
        "sized_type_specifier": single_node,
        "double_plus": single_node,
        "double_minus": single_node,
        "abstract_pointer_declarator": single_node,
        "field_designator": single_node,
        "bool_type": single_node,
        "semicolon": single_node,
        "struct_specifier": struct_specifier,
        "field_declaration": field_declaration,
        "gnu_asm_expression": single_node, # FIXME: Expanding the node.
        "iterate_macro": iterate_macro,
        "iterate_macro_head": iterate_macro_head,
        "iterate_macro_body": iterate_macro_body,
        "preproc_if": preproc_if,
        "preproc_elif": preproc_elif,
        "preproc_else": preproc_else,
        "preproc_ifdef": preproc_ifdef,
        "preproc_defined": preproc_defined,
        "preproc_include": preproc_include,
        "preproc_call": preproc_call,
        "preproc_directive": single_node,
        "preproc_arg": single_node,
        "preproc_def": preproc_def,
        "preproc_function_def": preproc_function_def,
        "preproc_params": single_node,
        "comment": single_node,
        "attribute_specifier": attribute_specifier,
        "type_definition": type_definition,
        "enumerator": single_node,
        "system_lib_string": single_node,
        "compound_literal_expression": compound_literal_expression,
        "initializer_list": initializer_list,
        "union_specifier": union_specifier,
        "field_designator": field_designator,
        "subscript_range_designator": subscript_range_designator,
        "subscript_designator": subscript_designator,
        "abstract_parenthesized_declarator": abstract_parenthesized_declarator,
        "abstract_function_declarator": _node_to_lines,
        "comma_expression": comma_expression,
        "preproc_block": preproc_block,
        "preproc_comment": preproc_comment,
        "bitfield_clause": bitfield_clause,
    }

    if handler := handlers.get(node_tag):
        lines = handler(node, parent_prefix, is_last, path=path)
        if len(lines) > 0:
            return lines

    # 新增文本内容处理
    node_text = node.text.strip() if node.text else ""

    node_name = zh_tags.get(node_tag, node_tag)
    if node_text:
        node_name += f": {node_text}"

    if is_root:
        child_prefix = "   " * 0
        lines.append(_to_line(parent_prefix, "", f"[{node_name}]", path=path))
    else:
        connector = SYMBOL_STOP if is_last else SYMBOL_CONT
        lines.append(_to_line(parent_prefix, connector, node_name, path=path))
        child_prefix = parent_prefix + (INDENT_LAST if is_last else INDENT_CONT)

    children = list(node)
    for i, child in enumerate(children):
        is_last_child = i == len(children) - 1
        lines.extend(
            xml2_flowchart(child, child_prefix, is_last_child, is_root=False, path=path+f"/{i+1}")
        )

    return lines
