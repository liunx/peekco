# pl-parser.py
# Programming Languages Parser
from tree_sitter import Parser, Language
import argparse
from lxml import etree as ET
import re
from collections import defaultdict
import json


class BaseParser:
    def __init__(self, language):
        self.language = language
        self.parser = Parser(self.language)
        self.source_bytes = b""
        self.tree = None
        self.root_node = None

    def set_source_code(self, source_code):
        self.source_bytes = bytes(source_code, "utf8")
        self.tree = self.parser.parse(self.source_bytes)
        self.root_node = self.tree.root_node

    def build_ast_dict(self, node):
        return {
            "type": node.type,
            "start_byte": node.start_byte,
            "end_byte": node.end_byte,
            "text": self.source_bytes[node.start_byte : node.end_byte].decode(
                "utf-8", errors="replace"
            ),
            "children": [self.build_ast_dict(child) for child in node.children],
        }

    def flatten(self, lst):
        for item in lst:
            if isinstance(item, list):
                yield from self.flatten(item)
            else:
                yield item

    def _walk(self, node, depth=0, detailed=False):
        indent = "  " * depth
        if detailed:
            text = (
                self.source_bytes[node.start_byte : node.end_byte]
                .decode("utf-8", errors="replace")
                .strip()[:40]
            )
            line = f"{indent}{node.type} ({node.start_byte}-{node.end_byte}) '{text}'"
        else:
            line = f"{indent}{node.type}"
        print(line)
        for child in node.children:
            self._walk(child, depth + 1, detailed)

    def show_syntax_tree(self, detailed=False):
        print("\nSyntax Tree Structure:")
        self._walk(self.root_node, detailed=detailed)

    def walk(self, node):
        handler_name = f"handle_{node.type.replace(' ', '_')}"
        handler = getattr(self, handler_name, None)
        if handler:
            return handler(node)
        else:
            # 默认处理：继续遍历子节点
            for child in node.children:
                self.walk(child)

    def get_parsed_result(self):
        return self.result

    def generate_xml(self):
        """将AST转换为XML Element对象"""
        ast_dict = self.build_ast_dict(self.root_node)
        return self._dict_to_xml(ast_dict)

    def _dict_to_xml(self, node_dict):
        """递归将AST字典转换为XML Element"""
        special_chars = {
            # 算术与标点符号
            "+": "plus",
            "-": "minus",
            "*": "asterisk",
            "/": "slash",
            "%": "percent",
            "=": "assign",
            "_": "underscore",
            "^": "caret",
            "&": "ampersand",
            "!": "exclamation",
            "@": "at",
            "#": "hash",
            "$": "dollar",
            "~":  "tilde",
            # 括号符号
            "(": "lparen",
            ")": "rparen",
            "{": "lbrace",
            "}": "rbrace",
            "[": "lbracket",
            "]": "rbracket",
            # 标点符号
            ";": "semicolon",
            ":": "colon",
            "'":  "single_quote",
            "\"":  "double_quote",
            ",": "comma",
            "<": "less",
            ".":  "period",
            ">": "greater",
            "|": "vbar",
            "?":  "question",
            # 算术符号
            "++": "double_plus",
            "--": "double_minus",
            # 关系运算符
            "==":  "double_equal",
            "!=": "not_equal",
            ">=": "greater_equal",
            "<=": "less_equal",
            "&&": "double_ampersand",
            "||": "double_vbar",
            # 位运算符
            "`": "bitwise_complement",
            "<<": "left_operand_shift",
            ">>": "right_operand_shift",
            # 赋值运算符
            "+=":  "add_assign",
            "-=": "subtract_assign",
            "*=": "multiply_assign",
            "/=": "divide_assign",
            "&=": "bitwise_and_assign",
            "|=": "bitwise_or_assign",
            "^=": "bitwise_xor_assign",
            "<<=": "left_operand_shift_assign",
            ">>=": "right_operand_shift_assign",
            # 箭头
            "<-": "left_operand_arrow",
            "->": "right_operand_arrow",
            # 省略号
            "...": "ellipsis",
            # python 特有的
            "is not": "is_not",
            "not in": "not_in",
        }

        tag = node_dict["type"]
        element = ET.Element(special_chars.get(tag, tag))  # 使用lxml的Element

        element.set("start_byte", str(node_dict["start_byte"]))
        element.set("end_byte", str(node_dict["end_byte"]))

        for child in node_dict["children"]:
            child_element = self._dict_to_xml(child)
            if child_element is not None:
                element.append(child_element)
        return element


class CParser(BaseParser):
    def __init__(self):
        import tree_sitter_c

        lang = Language(tree_sitter_c.language())
        super().__init__(lang)

    def _text(self, elem):
        sbyte, ebyte = int(elem.attrib['start_byte']), int(elem.attrib['end_byte'])
        return self.source_bytes[sbyte:ebyte].decode("utf-8")

    def struct_specifier(self, xml):
        if xml.tag != "struct_specifier":
            return None
        result = None
        for child in xml.getchildren():
            if (text := self.type_identifier(child)):
                result = f"struct {text}"
        return result

    def pointer_declarator(self, xml):
        if xml.tag != "pointer_declarator":
            return None
        result = {}
        count = 0
        for child in xml.iter():
            if child.tag == xml.tag:
                count += 1
            elif (res := self.identifier(child)):
                result[child.tag] = res
                break
            elif (res := self.function_declarator(child)):
                result[child.tag] = res
                break
        result["asterisk"] = "*" * count
        return result

    def identifier(self, xml):
        if xml.tag == "identifier":
            return self._text(xml)
        return None

    def number_literal(self, xml):
        if xml.tag == "number_literal":
            return self._text(xml)
        return None

    def string_literal(self, xml):
        if xml.tag == "string_literal":
            return self._text(xml)
        return None

    def type_identifier(self, xml):
        if xml.tag == "type_identifier":
            return self._text(xml)
        return None

    def field_identifier(self, xml):
        if xml.tag == "field_identifier":
            return self._text(xml)
        return None

    def statement_identifier(self, xml):
        if xml.tag == "statement_identifier":
            return self._text(xml)
        return None

    def type_qualifier(self, xml):
        if xml.tag == "type_qualifier":
            return self._text(xml)
        return None

    def primitive_type(self, xml):
        if xml.tag == "primitive_type":
            return self._text(xml)
        return None

    def storage_class_specifier(self, xml):
        if xml.tag == "storage_class_specifier":
            return self._text(xml)
        return None

    def null_identifier(self, xml):
        if xml.tag == "null":
            return self._text(xml)
        return None

    def binary_expression(self, xml):
        if xml.tag != "binary_expression":
            return None
        result = {}
        left_operand, op, right_operand = [child for child in xml.getchildren()]
        # 左值
        if (text := self.field_expression(left_operand)):
            result["left_operand"] = {left_operand.tag: text}
        elif (text := self.identifier(left_operand)):
            result["left_operand"] = {left_operand.tag: text}
        elif (text := self.number_literal(left_operand)):
            result["left_operand"] = {left_operand.tag: text}
        elif (res := self.binary_expression(left_operand)):
            result["left_operand"] = {left_operand.tag: res}
        elif (res := self.unary_expression(left_operand)):
            result["left_operand"] = {left_operand.tag: res}
        elif (res := self.call_expression(left_operand)):
            result["left_operand"] = {left_operand.tag: res}
        elif (res := self.parenthesized_expression(left_operand)):
            result["left_operand"] = {left_operand.tag: res}
        # 操作符
        result["operator"] = self._text(op)
        # 右值
        if (text := self.field_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: text}
        elif (text := self.identifier(right_operand)):
            result["right_operand"] = {right_operand.tag: text}
        elif (text := self.number_literal(right_operand)):
            result["right_operand"] = {right_operand.tag: text}
        elif (res := self.binary_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.unary_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.call_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.parenthesized_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        return result

    def unary_expression(self, xml):
        if xml.tag != "unary_expression":
            return None
        result = {}
        op, operand = [child for child in xml.getchildren()]
        # 操作符
        result["operator"] = self._text(op)
        if (text := self.field_expression(operand)):
            result["operand"] = {operand.tag: text}
        elif (text := self.identifier(operand)):
            result["operand"] = {operand.tag: text}
        elif (text := self.number_literal(operand)):
            result["operand"] = {operand.tag: text}
        elif (res := self.binary_expression(operand)):
            result["operand"] = {operand.tag: res}
        elif (res := self.unary_expression(operand)):
            result["operand"] = {operand.tag: res}
        elif (res := self.call_expression(operand)):
            result["operand"] = {operand.tag: res}
        elif (res := self.parenthesized_expression(operand)):
            result["operand"] = {operand.tag: res}
        return result


    def assignment_expression(self, xml):
        if xml.tag!= "assignment_expression":
            return None
        result = {}
        left_operand, op, right_operand = [child for child in xml.getchildren()]
        if (text := self.identifier(left_operand)):
            result["left_operand"] = {left_operand.tag: text}
        result["operator"] = self._text(op)
        if (text := self.identifier(right_operand)):
            result["right_operand"] = {right_operand.tag: text}
        elif (text := self.number_literal(right_operand)):
            result["right_operand"] = {right_operand.tag: text}
        elif (text := self.string_literal(right_operand)):
            result["right_operand"] = {right_operand.tag: text}
        elif (res := self.conditional_expresstion(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        return result

    def update_expression(self, xml):
        if xml.tag != "update_expression":
            return None
        result = {}
        op, operand = [child for child in xml.getchildren()]
        result["operator"] = self._text(op)
        if (text := self.identifier(operand)):
            result["operand"] = text
        return result

    def expression_statement(self, xml):
        if xml.tag != "expression_statement":
            return None
        result = None
        for child in xml.getchildren():
            if (res := self.call_expression(child)):
                result = {child.tag: res}
            elif (res := self.assignment_expression(child)):
                result = {child.tag: res}
            elif (res := self.goto_statement(child)):
                result = {child.tag: res}
            elif (res := self.for_statement(child)):
                result = {child.tag: res}
            elif (res := self.return_statement(child)):
                result = {child.tag: res}
        return result

    def call_expression(self, xml):
        if xml.tag != "call_expression":
            return None
        result = {}
        for child in xml.getchildren():
            if (text := self.identifier(child)):
                result[child.tag] = text
            elif (text := self.field_expression(child)):
                result[child.tag] = text
            elif (res := self.argument_list(child)):
                result[child.tag] = res
        return result

    def field_expression(self, xml):
        if xml.tag != "field_expression":
            return None
        result = {}
        left_operand, op, right_operand = [child for child in xml.getchildren()]
        # left_operand
        if (text := self.identifier(left_operand)):
            result["left_operand"] = {left_operand.tag: text}
        elif (res := self.call_expression(left_operand)):
            result["left_operand"] = {left_operand.tag: res}
        elif (res := self.field_expression(left_operand)):
            result["left_operand"] = {left_operand.tag: res}
        elif (res := self.subscript_expression(left_operand)):
            result["left_operand"] = {left_operand.tag: res}
        # operator
        result["operator"] = self._text(op)
        # right_operand
        if (text := self.field_identifier(right_operand)):
            result["right_operand"] = {right_operand.tag: text}
        elif (res := self.call_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.subscript_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        return result

    def pointer_expression(self, xml):
        if xml.tag != "pointer_expression":
            return None
        result = {}
        op, operand = [child for child in xml.getchildren()]
        result["operator"] = self._text(op)
        if (text := self.field_expression(operand)):
            result["operand"] = {operand.tag: text}
        elif (text := self.identifier(operand)):
            result["operand"] = {operand.tag: text}
        elif (res := self.subscript_expression(operand)):
            result["operand"] = {operand.tag: res}
        return result

    def parenthesized_expression(self, xml):
        if xml.tag != "parenthesized_expression":
            return None
        result = {}
        for child in xml.getchildren():
            if (res := self.expression_statement(child)):
                result[child.tag] = res
            elif (res := self.binary_expression(child)):
                result[child.tag] = res
            elif (res := self.unary_expression(child)):
                result[child.tag] = res
            elif (text := self.identifier(child)):
                result[child.tag] = text
            elif (res := self.call_expression(child)):
                result[child.tag] = res
            elif (res := self.field_expression(child)):
                result[child.tag] = res
        return result

    def conditional_expresstion(self, xml):
        if xml.tag != "conditional_expression":
            return None
        result = {}
        # [condition, true_expr, false_expr]
        _list = []
        for child in xml.getchildren():
            if (res := self.call_expression(child)):
                _list.append({child.tag: res})
            elif (res := self.field_expression(child)):
                _list.append({child.tag: res})
            elif (res := self.identifier(child)):
                _list.append({child.tag: res})
        result["condition"] = _list[0]
        result["true_expr"] = _list[1]
        result["false_expr"] = _list[2]
        return result

    def subscript_expression(self, xml):
        if xml.tag != "subscript_expression":
            return None
        result = {}
        _list = []
        for child in xml.getchildren():
            if (res := self.field_expression(child)):
                _list.append({child.tag: res})
            elif (res := self.subscript_expression(child)):
                _list.append({child.tag: res})
            elif (res := self.identifier(child)):
                _list.append({child.tag: res})
            elif (res := self.number_literal(child)):
                _list.append({child.tag: res})
        result["array_expression"] = _list[0]
        result["index"] = _list[1]
        return result

    def argument_list(self, xml):
        if xml.tag != "argument_list":
            return None
        result = []
        for child in xml.getchildren():
            if (text := self.identifier(child)):
                result.append({child.tag: text})
            if (text := self.number_literal(child)):
                result.append({child.tag: text})
            elif (text := self.string_literal(child)):
                result.append({child.tag: text})
            elif (text := self.field_expression(child)):
                result.append({child.tag: text})
            elif (res := self.binary_expression(child)):
                result.append({child.tag: res})
            elif (res := self.unary_expression(child)):
                result.append({child.tag: res})
            elif (res := self.call_expression(child)):
                result.append({child.tag: res})
            elif (res := self.pointer_expression(child)):
                result.append({child.tag: res})
        return result

    def parameter_declaration(self, xml):
        if xml.tag != "parameter_declaration":
            return None
        result = {}
        primitive_type = []
        for child in xml.getchildren():
            if (text := self.identifier(child)):
                result[child.tag] = text
            elif (text := self.primitive_type(child)):
                primitive_type.append(text)
            # 如果是指针类型，参数/函数类型会包含其中
            elif (res := self.pointer_declarator(child)):
                result[child.tag] = res
            elif (res := self.struct_specifier(child)):
                result[child.tag] = res
            elif (res := self.type_identifier(child)):
                result[child.tag] = res
            elif (res := self.type_qualifier(child)):
                result[child.tag] = res
        if primitive_type:
            result["primitive_type"] = " ".join(primitive_type)
        return result

    def variadic_parameter(self, xml):
        if xml.tag!= "variadic_parameter":
            return None
        return {"variadic_parameter": "..."}

    def parameter_list(self, xml):
        result = []
        if xml.tag != "parameter_list":
            return None
        for child in xml.getchildren():
            if (res := self.parameter_declaration(child)):
                result.append({"parameter": res})
            # 省略号
            if (res := self.variadic_parameter(child)):
                result.append(res)
        return result

    def parenthesized_declarator(self, xml):
        if xml.tag != "parenthesized_declarator":
            return None
        result = {}
        for child in xml.getchildren():
            if (res := self.pointer_declarator(child)):
                result["pointer_declarator"] = "".join(res[:-1])
                elem = res[-1]
                # 处理函数类型
                if (res := self.function_declarator(elem)):
                    if res.get("identifier"):
                        result["identifier"] = res["identifier"]
                    if res.get("parameter_list"):
                        result["parameter_list"] = res["parameter_list"]
        return result

    def function_declarator(self, xml):
        result = {}
        if xml.tag != "function_declarator":
            return None
        for child in xml.getchildren():
            # 返回函数类型
            if (res := self.parenthesized_declarator(child)):
                result["parenthesized_declarator"] = res
            # 参数列表
            elif (res := self.parameter_list(child)):
                result["parameter_list"] = res
            # 函数名
            elif (text := self.identifier(child)):
                result["identifier"] = text
        return result

    def init_declarator(self, xml):
        if xml.tag != "init_declarator":
            return None
        result = {}
        left_operand, op, right_operand = [child for child in xml.getchildren()]
        if (res := self.identifier(left_operand)):
            result["left_operand"] = {left_operand.tag: res}
        elif (res := self.pointer_declarator(left_operand)):
            result["left_operand"] = {left_operand.tag: res}
        elif (res := self.array_declarator(left_operand)):
            result["left_operand"] = {left_operand.tag: res}
        result["operator"] = self._text(op)
        if (res := self.identifier(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.pointer_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.subscript_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.field_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.number_literal(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.string_literal(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.null_identifier(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.initializer_list(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.call_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        return result

    def array_declarator(self, xml):
        if xml.tag != "array_declarator":
            return None
        result = []
        for child in xml.iter("array_declarator"):
            res = []
            for _child in child.getchildren():
                if _child.tag in ["identifier", "number_literal"]:
                    res.append({_child.tag: self._text(_child)})
            result.append(res)
        # 调整顺序
        res = list(self.flatten(result[::-1]))
        return {"dimension": res[1:], "name": res[0]}

    def initializer_list(self, xml):
        if xml.tag != "initializer_list":
            return None
        result = []
        for child in xml.getchildren():
            if (res := self.identifier(child)):
                result.append({child.tag: res})
            elif (res := self.number_literal(child)):
                result.append({child.tag: res})
            elif (res := self.string_literal(child)):
                result.append({child.tag: res})
            elif (res := self.initializer_list(child)):
                result.append({child.tag: res})
        return result

    def declaration(self, xml):
        if xml.tag != "declaration":
            return None
        result = {}
        variables = []
        primitive_type = []
        storage_class_specifier = []
        type_identifier = []
        for child in xml.getchildren():
            # 变量名
            if (text := self.identifier(child)):
                variables.append({"variable": {child.tag: text}})
            # 基本类型
            if (text := self.primitive_type(child)):
                primitive_type.append(text)
            # 存储类型
            elif (text := self.storage_class_specifier(child)):
                storage_class_specifier.append(text)
            # 自定义类型
            elif (text := self.type_identifier(child)):
                type_identifier.append(text)
            # struct 类型
            elif (res := self.struct_specifier(child)):
                result[child.tag] = res
            # 指针类型
            elif (res := self.pointer_declarator(child)):
                variables.append({"variable": {child.tag: res}})
            # 数组类型
            elif (res := self.array_declarator(child)):
                variables.append(res)
            # 初始化
            elif (res := self.init_declarator(child)):
                variables.append({"variable": {child.tag: res}})
        if variables:
            result["variables"] = variables
        if primitive_type:
            result["primitive_type"] = " ".join(primitive_type)
        if storage_class_specifier:
            result["storage_class_specifier"] = " ".join(storage_class_specifier)
        if type_identifier:
            result["type_identifier"] = " ".join(type_identifier)
        return result

    def if_statement(self, xml):
        if xml.tag != "if_statement":
            return None
        result = {}
        statement = []
        for child in xml.getchildren():
            if (res := self.parenthesized_expression(child)):
                result["condition"] = res
            elif (res := self.expression_statement(child)):
                statement = res
            elif (res := self.compound_statement(child)):
                statement = res
            elif (res := self.goto_statement(child)):
                statement.append({child.tag: res})
            elif (res := self.if_statement(child)):
                statement.append({child.tag: res})
            # 处理 if..else..语句
            elif (res := self.else_clause(child)):
                if "elseif_clause" in res:
                    result["elseif_clause"] = res["elseif_clause"]
                    del res["elseif_clause"]
                else:
                    result[child.tag] = res
            elif (res := self.for_statement(child)):
                statement.append({child.tag: res})
        if statement:
            result["statement"] = statement
        return result

    def else_clause(self, xml):
        if xml.tag != "else_clause":
            return None
        result = {}
        statement = []
        for child in xml.getchildren():
            if (res := self.expression_statement(child)):
                statement = res
            elif (res := self.compound_statement(child)):
                statement = res
            # else-if 子句
            elif (res := self.if_statement(child)):
                result["elseif_clause"] = res
        if statement:
            result["statement"] = statement
        return result

    def for_statement(self, xml):
        if xml.tag != "for_statement":
            return None
        result = {}
        condition = {}
        for child in xml.getchildren():
            if (res := self.assignment_expression(child)):
                condition[child.tag] = res
            elif (res := self.binary_expression(child)):
                condition[child.tag] = res
            elif (res := self.update_expression(child)):
                condition[child.tag] = res
            elif (res := self.compound_statement(child)):
                result["statement"] = res
        result["condition"] = condition
        return result

    def _handle_if_else(self, res):
        result = []
        result.append({"if_statement": res})
        while True:
            if (_res := res.get("elseif_clause")):
                result.append({"elseif_clause": _res})
                del res["elseif_clause"]
                res = _res
            elif (_res := res.get("else_clause")):
                result.append({"else_clause": _res})
                del res["else_clause"]
                break
            else:
                break
        return result

    def compound_statement(self, xml):
        if xml.tag != "compound_statement":
            return
        result = []
        for child in xml.getchildren():
            if (res := self.declaration(child)):
                result.append({child.tag: res})
            elif (res := self.if_statement(child)):
                result += self._handle_if_else(res)
            elif (res := self.expression_statement(child)):
                result.append({child.tag: res})
            elif (res := self.goto_statement(child)):
                result.append({child.tag: res})
            elif (res := self.for_statement(child)):
                result.append({child.tag: res})
            elif (res := self.labeled_statement(child)):
                result.append({child.tag: res["label"]})
                result.append(res["statement"])
            elif (res := self.return_statement(child)):
                result.append({child.tag: res})
        return result

    def labeled_statement(self, xml):
        if xml.tag != "labeled_statement":
            return
        label, _, statement = [child for child in xml.getchildren()]
        result = {}
        result["label"] = self._text(label)
        if (res := self.expression_statement(statement)):
            result["statement"] = res
        elif (res := self.if_statement(statement)):
            result["statement"] = {statement.tag: res}
        return result

    def return_statement(self, xml):
        if xml.tag != "return_statement":
            return
        _, statement, _ = [child for child in xml.getchildren()]
        result = {}
        if statement.tag in ["true", "false"]:
            result["bool_type"] = statement.tag
        elif (res := self.identifier(statement)):
            result[statement.tag] = res
        elif (res := self.number_literal(statement)):
            result[statement.tag] = res
        elif (res := self.call_expression(statement)):
            result[statement.tag] = res
        elif (res := self.expression_statement(statement)):
            result[statement.tag] = res
        return result

    def goto_statement(self, xml):
        if xml.tag != "goto_statement":
            return
        result = {}
        for child in xml.getchildren():
            if (text := self.statement_identifier(child)):
                result["statement_identifier"] = text
        return result

    def function_definition(self, xml):
        if xml.tag != "function_definition":
            return
        result = {}
        header = {}
        return_dict = {}
        primitive_type = []
        storage_class_specifier = []
        type_identifier = []
        for child in xml.getchildren():
            if (res := self.function_declarator(child)):
                # 函数名
                if res.get("identifier"):
                    header["name"] = res["identifier"]
                # 参数列表
                if res.get("parameter_list"):
                    header["parameters"] = res["parameter_list"]
                # 返回函数类型
                if (_res := res.get("parenthesized_declarator")):
                    header["name"] = _res["identifier"]
                    return_dict["function_type"] = _res
            # 基本类型
            elif (text := self.primitive_type(child)):
                primitive_type.append(text)
            # 存储类型
            elif (text := self.storage_class_specifier(child)):
                storage_class_specifier.append(text)
            # 自定义类型
            elif (text := self.type_identifier(child)):
                type_identifier.append(text)
            # 指针类型
            elif (res := self.pointer_declarator(child)):
                return_dict["asterisk"] = res["asterisk"]
                if (_res := res.get("function_declarator")):
                    header["name"] = _res["identifier"]
                    header["parameters"] = _res["parameter_list"]
            # struct 类型
            elif (res := self.struct_specifier(child)):
                return_dict["struct_specifier"] = res
            # 函数体
            elif (res := self.compound_statement(child)):
                result["body"] = res
        if primitive_type:
            return_dict["primitive_type"] = " ".join(primitive_type)
        if storage_class_specifier:
            return_dict["storage_class_specifier"] = " ".join(storage_class_specifier)
        if type_identifier:
            return_dict["type_identifier"] = " ".join(type_identifier)
        header["return_type"] = return_dict
        result["header"] = header
        return result

    def generate_uml(self):
        self.xml_root = self.generate_xml()
        self.xml_tree = ET.ElementTree(self.xml_root)
        elems = self.xml_root.xpath("//function_definition")
        for elem in elems:
            result = self.function_definition(elem)
            print(json.dumps(result, indent=2, ensure_ascii=False))


class PyParser(BaseParser):
    def __init__(self):
        import tree_sitter_python

        lang = Language(tree_sitter_python.language())
        super().__init__(lang)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Parse source code and extract AST or structured data. Supports C and Python languages."
    )
    parser.add_argument(
        "-f",
        "--file",
        type=str,
        help="Path to source code file.",
        required=True
    )
    parser.add_argument(
        "-a",
        "--ast",
        action="store_true",
        help="Print the AST tree structure for debugging",
    )
    parser.add_argument(
        "-j",
        "--json",
        action="store_true",
        help="Output parsed structured result in JSON format",
    )
    parser.add_argument(
        "-x", "--xml", action="store_true", help="Output AST as XML file"
    )
    parser.add_argument(
        "-u", "--uml", action="store_true", help="Output AST as UML file"
    )
    parser.add_argument(
        "-l",
        "--lang",
        choices=["c", "py"],
        default="c",
        help="Choose language parser: 'c' for C language, 'py' for Python",
    )
    args = parser.parse_args()

    # 读取源代码
    if args.file:
        with open(args.file, 'r', encoding='utf-8') as f:
            source_code = f.read()

    # 创建解析器实例并设置源代码
    if args.lang == "py":
        parser_instance = PyParser()
        parser_instance.set_source_code(source_code)
    else:
        parser_instance = CParser()
        parser_instance.set_source_code(source_code)

    # 可选：打印 AST 结构
    if args.ast:
        parser_instance.show_syntax_tree(detailed=True)

    # 可选：输出结构化结果
    if args.json:
        import json

        print("\n\nStructured JSON Output:")
        print(json.dumps(parser_instance.get_parsed_result(), indent=2, ensure_ascii=False))

    # 输出XML
    if args.xml:
        xml_root = parser_instance.generate_xml()
        tree = ET.ElementTree(xml_root)
        tree.write(
            "ast.xml", encoding="utf-8", xml_declaration=True, pretty_print=True
        )
        print("AST XML written to ast.xml")

    # 输出UML
    if args.uml:
        parser_instance.generate_uml()
