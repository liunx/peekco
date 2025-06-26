from tree_sitter import Language
from lxml import etree as ET
from .base import BaseParser


class CParser(BaseParser):
    def __init__(self):
        import tree_sitter_c

        lang = Language(tree_sitter_c.language())
        super().__init__(lang)
        self.handlers = {
            # literals
            "char_literal": self.char_literal,
            "number_literal": self.number_literal,
            "string_literal": self.string_literal,
            # strings
            "concatenated_string": self.concatenated_string,
            "system_lib_string": self.system_lib_string,
            # identifiers
            "identifier": self.identifier,
            "type_identifier": self.type_identifier,
            "field_identifier": self.field_identifier,
            "null": self.null_identifier,
            "true": self.bool_identifier,
            "false": self.bool_identifier,
            "statement_identifier": self.statement_identifier,
            # types
            "primitive_type": self.primitive_type,
            # specifiers
            "struct_specifier": self.struct_specifier,
            "union_specifier": self.union_specifier,
            "enum_specifier": self.enum_specifier,
            "attribute_specifier": self.attribute_specifier,
            "storage_class_specifier": self.storage_class_specifier,
            "sized_type_specifier": self.sized_type_specifier,
            # qualifiers
            "type_qualifier": self.type_qualifier,
            # declarators
            "pointer_declarator": self.pointer_declarator,
            "function_declarator": self.function_declarator,
            "array_declarator": self.array_declarator,
            "abstract_parenthesized_declarator": self.abstract_parenthesized_declarator,
            "abstract_function_declarator": self.abstract_function_declarator,
            "abstract_pointer_declarator": self.abstract_pointer_declarator,
            "parenthesized_declarator": self.parenthesized_declarator,
            "init_declarator": self.init_declarator,
            # designators
            "subscript_designator": self.subscript_designator,
            "subscript_range_designator": self.subscript_range_designator,
            "field_designator": self.field_designator,
            # descriptors
            "type_descriptor": self.type_descriptor,
            # condition clauses
            "bitfield_clause": self.bitfield_clause,
            "else_clause": self.else_clause,
            # statements
            "return_statement": self.return_statement,
            "if_statement": self.if_statement,
            "while_statement": self.while_statement,
            "switch_statement": self.switch_statement,
            "case_statement": self.case_statement,
            "labeled_statement": self.labeled_statement,
            "break_statement": self.break_statement,
            "continue_statement": self.continue_statement,
            "do_statement": self.do_statement,
            "for_statement": self.for_statement,
            "goto_statement": self.goto_statement,
            "expression_statement": self.expression_statement,
            "compound_statement": self.compound_statement,
            # expressions
            "binary_expression": self.binary_expression,
            "unary_expression": self.unary_expression,
            "assignment_expression": self.assignment_expression,
            "cast_expression": self.cast_expression,
            "field_expression": self.field_expression,
            "update_expression": self.update_expression,
            "gnu_asm_expression": self.gnu_asm_expression,
            "call_expression": self.call_expression,
            "pointer_expression": self.pointer_expression,
            "parenthesized_expression": self.parenthesized_expression,
            "sizeof_expression": self.sizeof_expression,
            "conditional_expression": self.conditional_expression,
            "subscript_expression": self.subscript_expression,
            "comma_expression": self.comma_expression,
            "compound_literal_expression": self.compound_literal_expression,
            "ERROR": self.error_expression,
            # definitions
            "function_definition": self.function_definition,
            "type_definition": self.type_definition,
            # declarations
            "declaration": self.declaration,
            "field_declaration": self.field_declaration,
            "parameter_declaration": self.parameter_declaration,
            # initializers
            "initializer_list": self.initializer_list,
            "initializer_pair": self.initializer_pair,
            # lists
            "field_declaration_list": self.field_declaration_list,
            "enumerator_list": self.enumerator_list,
            "argument_list": self.argument_list,
            "parameter_list": self.parameter_list,
            # preproc
            "preproc_ifdef": self.preproc_ifdef,
            "preproc_if": self.preproc_if,
            "preproc_elif": self.preproc_elif,
            "preproc_else": self.preproc_else,
            "preproc_defined": self.preproc_defined,
            "preproc_def": self.preproc_def,
            "preproc_params": self.preproc_params,
            "preproc_function_def": self.preproc_function_def,
            "preproc_include": self.preproc_include,
            "preproc_directive": self.preproc_directive,
            "preproc_arg": self.preproc_arg,
            "preproc_call": self.preproc_call,
            # others
            "variadic_parameter": self.variadic_parameter,
            "enumerator": self.enumerator,
            "comment": self.comment,
        }

    def _text(self, elem):
        sbyte, ebyte = int(elem.attrib['start_byte']), int(elem.attrib['end_byte'])
        return self.source_bytes[sbyte:ebyte].decode("utf-8")

    def _parse_node(self, node, skip_list=[]):
        result = []
        if res := self.bool_identifier(node):
            result.append({"bool_identifier": res})
        elif node.tag in ["double_plus", "double_minus"]:
            result.append({node.tag: self._text(node)})
        elif res := self.error_expression(node):
            result.append(res)
        elif res := self.preproc_ifdef(node):
            result += res
        elif res := self.preproc_if(node):
            result += res
        elif res := self.preproc_elif(node):
            result += res
        elif res := self.pointer_declarator(node):
            result.append({"asterisk": res["asterisk"]})
            result.append({"declarator": res["declarator"]})
        elif res := self.if_statement(node):
            result += self._handle_if_else(res)
        elif handler := self.handlers.get(node.tag):
            result.append({node.tag: handler(node)})
        else:
            if node.tag not in skip_list:
                raise ValueError(f"Unhandled node: {node.tag}")
        return result

    def bitfield_clause(self, xml):
        if xml.tag != "bitfield_clause":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["colon"])
        return result

    def field_declaration(self, xml):
        if xml.tag != "field_declaration":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["semicolon"])
        return result

    def field_declaration_list(self, xml):
        if xml.tag != "field_declaration_list":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["lbrace", "rbrace"])
        return result

    def struct_specifier(self, xml):
        if xml.tag != "struct_specifier":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["struct"])
        return result

    def union_specifier(self, xml):
        if xml.tag != "union_specifier":
            return None
        result = {}
        for child in xml.getchildren():
            if res := self.field_declaration_list(child):
                result[child.tag] = res
            elif res := self.type_identifier(child):
                result[child.tag] = res
            else:
                if child.tag not in ["union"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def enumerator(self, xml):
        if xml.tag != "enumerator":
            return None
        return self._text(xml)

    def enumerator_list(self, xml):
        if xml.tag != "enumerator_list":
            return None
        result = []
        for child in xml.getchildren():
            if res := self.enumerator(child):
                result.append({child.tag: res})
            elif res := self.preproc_ifdef(child):
                result.append({child.tag: res})
            elif res := self.comment(child):
                # FIXME: handle preproc staff.
                result.append({child.tag: res})
            else:
                if child.tag not in ["lbrace", "rbrace", "comma"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def enum_specifier(self, xml):
        if xml.tag!= "enum_specifier":
            return None
        result = []
        for child in xml.getchildren():
            if res := self.enumerator_list(child):
                result.append({child.tag: res})
            elif res := self.type_identifier(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["enum"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def attribute_specifier(self, xml):
        if xml.tag != "attribute_specifier":
            return None
        result = {}
        for child in xml.getchildren():
            if res := self.argument_list(child):
                result[child.tag] = res
            else:
                if child.tag not in ["__attribute__", "lparen", "rparen"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def pointer_declarator(self, xml):
        if xml.tag != "pointer_declarator":
            return None
        result = {}
        count = 0
        declarator = None
        for child in xml.iter():
            if child.tag == xml.tag:
                count += 1
            elif (res := self.identifier(child)):
                declarator = {child.tag: res}
                break
            elif res := self.type_identifier(child):
                declarator = {child.tag: res}
                break
            elif (res := self.function_declarator(child)):
                declarator = {child.tag: res}
                break
            elif res := self.field_identifier(child):
                declarator = {child.tag: res}
                break
        result["asterisk"] = "*" * count
        result["declarator"] = declarator
        return result

    def identifier(self, xml):
        if xml.tag == "identifier":
            return self._text(xml)
        return None

    def number_literal(self, xml):
        if xml.tag == "number_literal":
            return self._text(xml)
        return None

    def char_literal(self, xml):
        if xml.tag == "char_literal":
            return self._text(xml)
        return None

    def string_literal(self, xml):
        if xml.tag == "string_literal":
            return self._text(xml)
        return None

    def concatenated_string(self, xml):
        if xml.tag != "concatenated_string":
            return None
        result = []
        for child in xml.getchildren():
            if res := self.string_literal(child):
                result.append({child.tag: res})
            elif res := self.identifier(child):
                result.append({child.tag: res})
            elif res := self.comment(child):
                result.append({child.tag: res})
        return result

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

    def sized_type_specifier(self, xml):
        if xml.tag == "sized_type_specifier":
            return self._text(xml)
        return None

    def null_identifier(self, xml):
        if xml.tag == "null":
            return self._text(xml)
        return None

    def bool_identifier(self, xml):
        if xml.tag in ["true", "false"]:
            return self._text(xml)

    def break_statement(self, xml):
        if xml.tag == "break_statement":
            return "break"
        return None

    def continue_statement(self, xml):
        if xml.tag == "continue_statement":
            return "continue"
        return None

    def binary_expression(self, xml):
        if xml.tag != "binary_expression":
            return None
        result = {}
        # 过滤掉注释
        _nodes = []
        for child in xml.getchildren():
            if child.tag != "comment":
                _nodes.append(child)
        left_operand, op, right_operand = _nodes
        # 左值
        result["left_operand"] = self._parse_node(left_operand)[0]
        # 操作符
        result["operator"] = self._text(op)
        # 右值
        result["right_operand"] = self._parse_node(right_operand)[0]
        return result

    def unary_expression(self, xml):
        if xml.tag != "unary_expression":
            return None
        result = {}
        op, operand = [child for child in xml.getchildren()]
        # 操作符
        result["operator"] = self._text(op)
        result["operand"] = self._parse_node(operand)[0]
        return result

    def assignment_expression(self, xml):
        if xml.tag!= "assignment_expression":
            return None
        result = {}
        left_operand, op, right_operand = list(xml.getchildren())
        result["left_operand"] = self._parse_node(left_operand)[0]
        result["operator"] = self._text(op)
        result["right_operand"] = self._parse_node(right_operand)[0]
        return result

    def update_expression(self, xml):
        if xml.tag != "update_expression":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child)
        return result

    def gnu_asm_expression(self, xml):
        if xml.tag == "gnu_asm_expression":
            return self._text(xml)
        return None

    def expression_statement(self, xml):
        if xml.tag != "expression_statement":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["semicolon"])
        # handle empty situation
        if not result:
            return {"blank_type": ""}
        _nodes = list(xml.getchildren())
        last_node = _nodes[-1]
        if last_node.tag == "semicolon" and not self._text(last_node):
            next_node = xml.getnext()
            if res := self.compound_statement(next_node):
                next_node.attrib["skip"] = "true"
                return {"iterate_macro": {
                    "iterate_macro_head": result,
                    "iterate_macro_body": res
                }}
            raise ValueError(f"Unhandled node: {next_node.tag}")
        return result

    def call_expression(self, xml):
        if xml.tag != "call_expression":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child)
        return result

    def field_expression(self, xml):
        if xml.tag != "field_expression":
            return None
        result = {}
        left_operand, op, right_operand = list(xml.getchildren())
        # left_operand
        result["left_operand"] = self._parse_node(left_operand)[0]
        # operator
        result["operator"] = self._text(op)
        # right_operand
        result["right_operand"] = self._parse_node(right_operand)[0]
        return result

    def pointer_expression(self, xml):
        if xml.tag != "pointer_expression":
            return None
        result = {}
        op, operand = list(xml.getchildren())
        result["operator"] = self._text(op)
        result["operand"] = self._parse_node(operand)[0]
        return result

    def parenthesized_expression(self, xml):
        if xml.tag != "parenthesized_expression":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["lparen", "rparen"])
        return result

    def sizeof_expression(self, xml):
        if xml.tag!= "sizeof_expression":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["lparen", "rparen", "sizeof"])
        return result

    def abstract_parenthesized_declarator(self, xml):
        if xml.tag != "abstract_parenthesized_declarator":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["lparen", "rparen"])
        return result

    def abstract_function_declarator(self, xml):
        if xml.tag != "abstract_function_declarator":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child)
        return result

    def type_descriptor(self, xml):
        if xml.tag != "type_descriptor":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child)
        return result

    def cast_expression(self, xml):
        if xml.tag!= "cast_expression":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["lparen", "rparen"])
        return result

    def conditional_expression(self, xml):
        if xml.tag != "conditional_expression":
            return None
        result = {}
        # [condition, true_expr, false_expr]
        _list = []
        for child in xml.getchildren():
            _list += self._parse_node(child, ["question", "colon"])
        # GCC support condition? : false_expr
        result["condition"] = _list[0]
        if len(_list) > 2:
            result["true_expr"] = _list[1]
            result["false_expr"] = _list[2]
        else:
            result["true_expr"] = _list[0]
            result["false_expr"] = _list[1]
        return result

    def subscript_expression(self, xml):
        if xml.tag != "subscript_expression":
            return None
        result = {}
        _list = []
        for child in xml.getchildren():
            _list += self._parse_node(child, ["lbracket", "rbracket"])
        result["array_expression"] = _list[0]
        result["index"] = _list[1]
        return result

    def argument_list(self, xml):
        if xml.tag != "argument_list":
            return None
        result = []
        skip_list = ["lparen", "rparen", "comma"]
        for child in xml.getchildren():
            result += self._parse_node(child, skip_list)
        if not result:
            return [{"blank_type": ""}]
        return result

    def abstract_pointer_declarator(self, xml):
        if xml.tag != "abstract_pointer_declarator":
            return None
        return self._text(xml)

    def parameter_declaration(self, xml):
        if xml.tag != "parameter_declaration":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child)
        return result

    def variadic_parameter(self, xml):
        if xml.tag != "variadic_parameter":
            return None
        return {"variadic_parameter": "..."}

    def parameter_list(self, xml):
        if xml.tag != "parameter_list":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["lparen", "rparen", "comma"])
        if not result:
            result.append({"blank_type": ""})
        return result

    def parenthesized_declarator(self, xml):
        if xml.tag != "parenthesized_declarator":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["lparen", "rparen"])
        return result

    def function_declarator(self, xml):
        if xml.tag != "function_declarator":
            return None
        result = {}
        for child in xml.getchildren():
            # 返回函数类型
            if (res := self.parenthesized_declarator(child)):
                result[child.tag] = res
            # 参数列表
            elif (res := self.parameter_list(child)):
                result[child.tag] = res
            # 函数名
            elif (text := self.identifier(child)):
                result[child.tag] = text
            # __attribute__
            elif res := self.attribute_specifier(child):
                result[child.tag] = res
            else:
                if child.tag not in ["lparen", "rparen"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def init_declarator(self, xml):
        if xml.tag != "init_declarator":
            return None
        result = {}
        lhs = []
        rhs = []
        ptr = lhs
        for child in xml.getchildren():
            if child.tag == "assign":
                result["operator"] = self._text(child)
                ptr = rhs
                continue
            if res := self.comment(child):
                # FIXME: handle the comment
                continue
            ptr += self._parse_node(child)
        result["left_operand"] = lhs
        result["right_operand"] = rhs
        return result

    def array_declarator(self, xml):
        if xml.tag != "array_declarator":
            return None
        result = []
        for child in xml.iter("array_declarator"):
            res = []
            for _child in child.getchildren():
                res += self._parse_node(_child, ["lbracket", "rbracket", "array_declarator"])
            result.append(res)
        # 调整顺序
        res = list(self.flatten(result[::-1]))
        return {"array_size_list": res[1:], "array_name": res[0]}

    def _preproc_comment(self, text):
        if text.find("#ifdef") > 0:
            return "start"
        elif text.find("#ifndef") > 0:
            return "start"
        elif text.find("#elif") > 0:
            return "start"
        elif text.find("#if") > 0:
            return "start"
        elif text.find("#else") > 0:
            return "start"
        elif text.find("#endif") > 0:
            return "stop"
        return None

    def initializer_list(self, xml):
        if xml.tag != "initializer_list":
            return None
        result = []
        preproc_block = []
        in_preproc = False
        for child in xml.getchildren():
            if res := self.comment(child):
                if self._preproc_comment(res) == "start":
                    preproc_block.append({"preproc_comment": res})
                    in_preproc = True
                elif self._preproc_comment(res) == "stop":
                    if len(preproc_block) > 0:
                        result.append({"preproc_block": preproc_block})
                        preproc_block = []
                        in_preproc = False
                else:
                    result.append({child.tag: res})
                continue
            if res := self._parse_node(child, ["lbrace", "rbrace", "comma"]):
                if in_preproc:
                    preproc_block += res
                else:
                    result += res
        if not result:
            result.append({"blank_type": "{}"})
        return result

    def subscript_designator(self, xml):
        if xml.tag != "subscript_designator":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["lbracket", "rbracket"])
        return result

    def subscript_range_designator(self, xml):
        if xml.tag != "subscript_range_designator":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["lbracket", "rbracket", "ellipsis"])
        return result

    def field_designator(self, xml):
        if xml.tag != "field_designator":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["period"])
        return result

    def initializer_pair(self, xml):
        if xml.tag != "initializer_pair":
            return None
        result = {}
        lhs = []
        rhs = []
        ptr = lhs
        for child in xml.getchildren():
            if child.tag == "assign":
                result["operator"] = "="
                ptr = rhs
                continue
            ptr += self._parse_node(child)
        result["left_operand"] = lhs
        result["right_operand"] = rhs
        return result
    # FIXME: refactor declaration
    def declaration(self, xml):
        if xml.tag != "declaration":
            return None
        types = []
        declarator = []
        for child in xml.getchildren():
            # types
            if res := self.primitive_type(child):
                types.append({child.tag: res})
            elif res := self.storage_class_specifier(child):
                types.append({child.tag: res})
            elif res := self.type_identifier(child):
                types.append({child.tag: res})
            elif res := self.sized_type_specifier(child):
                types.append({child.tag: res})
            elif res := self.type_qualifier(child):
                types.append({child.tag: res})
            elif res := self.struct_specifier(child):
                types.append({child.tag: res})
            elif res := self.enum_specifier(child):
                types.append({child.tag: res})
            elif res := self.error_expression(child):
                types.append({child.tag: res})
            elif res := self.attribute_specifier(child):
                types.append({child.tag: res})
            elif res := self.union_specifier(child):
                types.append({child.tag: res})
            # declarators
            elif res := self.identifier(child):
                declarator.append({child.tag: res})
            elif res := self.pointer_declarator(child):
                declarator.append({child.tag: res})
            elif res := self.array_declarator(child):
                declarator.append({child.tag: res})
            elif res := self.init_declarator(child):
                declarator.append({child.tag: res})
            elif res := self.function_declarator(child):
                declarator.append({child.tag: res})
            elif res := self.parenthesized_declarator(child):
                declarator.append({child.tag: res})
            # comment
            elif res := self.comment(child):
                # FIXME: handle comment
                declarator.append({child.tag: res})
            else:
                if child.tag not in ["semicolon", "comma"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return {"declarator_type_list": types, "declarator_list": declarator}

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
            elif res := self.comment(child):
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
            elif (res := self.return_statement(child)):
                statement.append({child.tag: res})
            elif (res := self.break_statement(child)):
                statement.append({child.tag: res})
            elif (res := self.continue_statement(child)):
                statement.append({child.tag: res})
            else:
                if child.tag not in ["if"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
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
            elif (res := self.goto_statement(child)):
                statement.append({child.tag: res})
            elif res := self.comment(child):
                statement.append({child.tag: res})
            elif res := self.return_statement(child):
                statement.append({child.tag: res})
            else:
                if child.tag not in ["else"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        if statement:
            result["statement"] = statement
        return result

    def comma_expression(self, xml):
        if xml.tag != "comma_expression":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["comma"])
        return result

    def for_statement(self, xml):
        if xml.tag != "for_statement":
            return None
        result = {}
        condition = []
        statement = []
        _nodes = list(xml.getchildren())
        for child in _nodes[:-1]:
            condition += self._parse_node(child, ["for", "lparen", "rparen", "semicolon"])
        statement = self._parse_node(_nodes[-1])
        result["condition"] = condition
        result["statement"] = statement
        return result

    def while_statement(self, xml):
        if xml.tag != "while_statement":
            return None
        result = {}
        condition = {}
        statement = []
        for child in xml.getchildren():
            if (res := self.parenthesized_expression(child)):
                condition[child.tag] = res
            elif res := self.expression_statement(child):
                statement = res
            elif (res := self.compound_statement(child)):
                statement = res
            else:
                if child.tag not in ["while"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        result["condition"] = condition
        result["statement"] = statement
        return result

    def do_statement(self, xml):
        if xml.tag != "do_statement":
            return None
        result = {}
        _nodes = []
        for child in xml.getchildren():
            if child.tag in ["compound_statement", "parenthesized_expression"]:
                _nodes.append(child)
            else:
                if child.tag not in ["do", "while", "semicolon"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        # condition
        _node = _nodes[1]
        if res := self.parenthesized_expression(_node):
            result["condition"] = res
        else:
            raise ValueError(f"Unhandled node: {child.tag}")
        # statement
        _node = _nodes[0]
        if res := self.compound_statement(_node):
            result["statement"] = res
        else:
            raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def switch_statement(self, xml):
        if xml.tag != "switch_statement":
            return None
        _nodes = []
        for child in xml.getchildren():
            if child.tag in ["compound_statement", "parenthesized_expression"]:
                _nodes.append(child)
            else:
                if child.tag not in ["switch"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        result = {}
        # condition
        _node = _nodes[0]
        if res := self.parenthesized_expression(_node):
            result["condition"] = res
        else:
            raise ValueError(f"Unhandled node: {child.tag}")
        # statement
        _node = _nodes[1]
        if res := self.compound_statement(_node):
            result["statement"] = res
        else:
            raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def case_statement(self, xml):
        if xml.tag!= "case_statement":
            return None
        _nodes = []
        for child in xml.getchildren():
            if child.tag == "default":
                _nodes.append({child.tag: "default"})
            else:
                _nodes += self._parse_node(child, ["case", "colon"])
        result = {}
        # condition
        result["condition"] = _nodes[0]
        # statement
        result["statement"] = _nodes[1:]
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
            if (res := self.labeled_statement(child)):
                result.append({child.tag: res["label"]})
                result.append(res["statement"])
            else:
                result += self._parse_node(child, ["lbrace", "rbrace", "semicolon"])
        if not result:
            result.append({"blank_type": ""})
        return result

    def compound_literal_expression(self, xml):
        if xml.tag != "compound_literal_expression":
            return
        result = []
        for child in xml.getchildren():
            if res := self.type_descriptor(child):
                result.append({child.tag: res})
            elif res := self.initializer_list(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["lparen", "rparen"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def labeled_statement(self, xml):
        if xml.tag != "labeled_statement":
            return
        _nodes = []
        for child in xml.getchildren():
            if child.tag in ["colon", "comment"]:
                continue
            _nodes.append(child)
        label, statement = _nodes
        result = {}
        result["label"] = self._text(label)
        result["statement"] = self._parse_node(statement)[0]
        return result

    def return_statement(self, xml):
        if xml.tag != "return_statement":
            return
        _nodes = list(xml.getchildren())
        statement = _nodes[1]
        result = {}
        if statement.tag == "semicolon":
            result[statement.tag] = ""
        elif res := self._parse_node(statement):
            result = res[0]
        return result

    def goto_statement(self, xml):
        if xml.tag != "goto_statement":
            return
        result = {}
        for child in xml.getchildren():
            if (text := self.statement_identifier(child)):
                result["statement_identifier"] = text
            else:
                if child.tag not in ["goto", "semicolon"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def function_definition(self, xml):
        if xml.tag != "function_definition":
            return
        types = []
        result = {"function_body": []}
        for child in xml.getchildren():
            if res := self.struct_specifier(child):
                types.append({child.tag: res})
            elif res := self.primitive_type(child):
                types.append({child.tag: res})
            elif res := self.storage_class_specifier(child):
                types.append({child.tag: res})
            elif res := self.type_identifier(child):
                types.append({child.tag: res})
            elif res := self.type_qualifier(child):
                types.append({child.tag: res})
            elif res := self.enum_specifier(child):
                types.append({child.tag: res})
            elif res := self.attribute_specifier(child):
                types.append({child.tag: res})
            elif res := self.sized_type_specifier(child):
                types.append({child.tag: res})
            elif res := self.comment(child):
                types.append({child.tag: res})
            elif res := self.pointer_declarator(child):
                types.append({"asterisk": res["asterisk"]})
                fun = res["declarator"]["function_declarator"]
            elif res := self.error_expression(child):
                types.append(res)
            elif res := self.function_declarator(child):
                fun = res
            elif res := self.compound_statement(child):
                result["function_body"] = res
            else:
                raise ValueError(f"Unhandled node: {child.tag}")
        result["function_head"] = {
            "function_name": fun["identifier"],
            "parameter_list": fun.get("parameter_list", []),
            "return_type": types,
        }
        return result

    def type_definition(self, xml):
        if xml.tag != "type_definition":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["typedef", "semicolon"])
        return result

    def error_expression(self, xml):
        if xml.tag != "ERROR":
            return None
        result = {}
        for child in xml.getchildren():
            if (text := self.identifier(child)):
                result[child.tag] = text
            elif res := self.number_literal(child):
                result[child.tag] = res
            elif res := self.field_identifier(child):
                result[child.tag] = res
            elif child.tag == "asterisk":
                result[child.tag] = self._text(child)
            elif res := self.gnu_asm_expression(child):
                result[child.tag] = res
            else:
                raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def _condition_statement(self, node):
        result = []
        _result = {}
        _nodes = list(node.getchildren())
        # attrib
        _result["text"] = self._text(_nodes[0])
        # condition
        _node = _nodes[1]
        _result["condition"] = self._parse_node(_node)
        # statement
        statement = []
        for child in _nodes[2:]:
            statement += self._parse_node(child, ["semicolon", "comma", "endif"])
        _result["statement"] = statement
        result.insert(0, {node.tag: _result})
        return result

    def preproc_ifdef(self, xml):
        if xml.tag != "preproc_ifdef":
            return None
        return self._condition_statement(xml)

    def preproc_if(self, xml):
        if xml.tag != "preproc_if":
            return None
        return self._condition_statement(xml)

    def preproc_elif(self, xml):
        if xml.tag != "preproc_elif":
            return None
        return self._condition_statement(xml)

    def preproc_else(self, xml):
        if xml.tag != "preproc_else":
            return None
        result = {}
        statement = []
        for child in xml.getchildren():
            statement += self._parse_node(child, ["else"])
        result["statement"] = statement
        return result

    def preproc_defined(self, xml):
        if xml.tag != "preproc_defined":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["defined", "lparen", "rparen"])
        return result

    def preproc_def(self, xml):
        if xml.tag != "preproc_def":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["define"])
        return result

    def preproc_params(self, xml):
        if xml.tag != "preproc_params":
            return None
        return self._text(xml)

    def preproc_function_def(self, xml):
        if xml.tag != "preproc_function_def":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["define"])
        return result

    def system_lib_string(self, xml):
        if xml.tag != "system_lib_string":
            return None
        return self._text(xml)

    def preproc_include(self, xml):
        if xml.tag != "preproc_include":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child, ["include"])
        return result

    def preproc_directive(self, xml):
        if xml.tag != "preproc_directive":
            return None
        return self._text(xml)

    def preproc_arg(self, xml):
        if xml.tag != "preproc_arg":
            return None
        return self._text(xml)

    def preproc_call(self, xml):
        if xml.tag != "preproc_call":
            return None
        result = []
        for child in xml.getchildren():
            result += self._parse_node(child)
        return result

    def comment(self, xml):
        if xml.tag != "comment":
            return None
        return self._text(xml)

    def parse(self):
        xml_root = self.generate_xml()
        result = []
        for child in xml_root.getchildren():
            result += self._parse_node(child, ["semicolon"])
        return result
