from tree_sitter import Language
from lxml import etree as ET
from .base import BaseParser


class CParser(BaseParser):
    def __init__(self):
        import tree_sitter_c

        lang = Language(tree_sitter_c.language())
        super().__init__(lang)

    def _text(self, elem):
        sbyte, ebyte = int(elem.attrib['start_byte']), int(elem.attrib['end_byte'])
        return self.source_bytes[sbyte:ebyte].decode("utf-8")

    def bitfield_clause(self, xml):
        if xml.tag != "bitfield_clause":
            return None
        result = []
        for child in xml.getchildren():
            if res := self.number_literal(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["colon"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def field_declaration(self, xml):
        if xml.tag != "field_declaration":
            return None
        result = []
        for child in xml.getchildren():
            if res := self.identifier(child):
                result.append({child.tag: res})
            elif res := self.primitive_type(child):
                result.append({child.tag: res})
            elif res := self.struct_specifier(child):
                result.append({child.tag: res})
            elif res := self.enum_specifier(child):
                result.append({child.tag: res})
            elif res := self.type_identifier(child):
                result.append({child.tag: res})
            elif res := self.sized_type_specifier(child):
                result.append({child.tag: res})
            elif res := self.type_qualifier(child):
                result.append({child.tag: res})
            elif res := self.union_specifier(child):
                result.append({child.tag: res})
            elif res := self.error_expression(child):
                result.append(res)
            elif res := self.field_identifier(child):
                result.append({child.tag: res})
            elif res := self.pointer_declarator(child):
                result.append({"asterisk": res["asterisk"]})
                result.append({"declarator": res["declarator"]})
            elif res := self.function_declarator(child):
                result.append({child.tag: res})
            elif res := self.array_declarator(child):
                result.append({child.tag: res})
            elif res := self.bitfield_clause(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["semicolon"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def field_declaration_list(self, xml):
        if xml.tag != "field_declaration_list":
            return None
        result = []
        for child in xml.getchildren():
            if res := self.field_declaration(child):
                result.append({child.tag: res})
            elif res := self.comment(child):
                result.append({child.tag: res})
            elif res := self.preproc_ifdef(child):
                result.append(res)
            elif res := self.preproc_if(child):
                result.append(res)
            else:
                if child.tag not in ["lbrace", "rbrace"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def struct_specifier(self, xml):
        if xml.tag != "struct_specifier":
            return None
        result = {}
        for child in xml.getchildren():
            if res := self.type_identifier(child):
                result[child.tag] = res
            elif res := self.field_declaration_list(child):
                result[child.tag] = res
            else:
                if child.tag not in ["struct"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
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
        elif (res := self.update_expression(left_operand)):
            result["left_operand"] = {left_operand.tag: res}
        elif res := self.pointer_expression(left_operand):
            result["left_operand"] = {left_operand.tag: res}
        elif res := self.sizeof_expression(left_operand):
            result["left_operand"] = {left_operand.tag: res}
        elif res := self.cast_expression(left_operand):
            result["left_operand"] = {left_operand.tag: res}
        elif res := self.subscript_expression(left_operand):
            result["left_operand"] = {left_operand.tag: res}
        elif res := self.preproc_defined(left_operand):
            result["left_operand"] = {left_operand.tag: res}
        elif res := self.null_identifier(left_operand):
            result["left_operand"] = {left_operand.tag: res}
        elif res := self.bool_identifier(left_operand):
            result["left_operand"] = {left_operand.tag: res}
        else:
            raise ValueError(f"Unhandled left operand: {left_operand.tag}")
        # 操作符
        result["operator"] = self._text(op)
        # 右值
        if (text := self.field_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: text}
        elif (text := self.identifier(right_operand)):
            result["right_operand"] = {right_operand.tag: text}
        elif (text := self.number_literal(right_operand)):
            result["right_operand"] = {right_operand.tag: text}
        elif res := self.char_literal(right_operand):
            result["right_operand"] = {right_operand.tag: res}
        elif (text := self.null_identifier(right_operand)):
            result["right_operand"] = {right_operand.tag: text}
        elif (res := self.binary_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.unary_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.call_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.parenthesized_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif res := self.pointer_expression(right_operand):
            result["right_operand"] = {right_operand.tag: res}
        elif res := self.sizeof_expression(right_operand):
            result["right_operand"] = {right_operand.tag: res}
        elif res := self.cast_expression(right_operand):
            result["right_operand"] = {right_operand.tag: res}
        elif res := self.subscript_expression(right_operand):
            result["right_operand"] = {right_operand.tag: res}
        elif res := self.preproc_defined(right_operand):
            result["right_operand"] = {right_operand.tag: res}
        elif res := self.bool_identifier(right_operand):
            result["right_operand"] = {right_operand.tag: res}
        elif res := self.update_expression(right_operand):
            result["right_operand"] = {right_operand.tag: res}
        else:
            raise ValueError(f"Unhandled right operand: {right_operand.tag}")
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
        elif res := self.update_expression(operand):
            result["operand"] = {operand.tag: res}
        elif res := self.preproc_defined(operand):
            result["operand"] = {operand.tag: res}
        elif res := self.subscript_expression(operand):
            result["operand"] = {operand.tag: res}
        else:
            raise ValueError(f"Unhandled operand: {operand.tag}")
        return result

    def assignment_expression(self, xml):
        if xml.tag!= "assignment_expression":
            return None
        result = {}
        left_operand, op, right_operand = [child for child in xml.getchildren()]
        if (text := self.identifier(left_operand)):
            result["left_operand"] = {left_operand.tag: text}
        elif (res := self.field_expression(left_operand)):
            result["left_operand"] = {left_operand.tag: res}
        elif (res := self.pointer_expression(left_operand)):
            result["left_operand"] = {left_operand.tag: res}
        elif res := self.subscript_expression(left_operand):
            result["left_operand"] = {left_operand.tag: res}
        elif res := self.parenthesized_expression(left_operand):
            result["left_operand"] = {left_operand.tag: res}
        elif res := self.call_expression(left_operand):
            result["left_operand"] = {left_operand.tag: res}
        else:
            raise ValueError(f"Unhandled node: {left_operand.tag}")
        result["operator"] = self._text(op)
        if (text := self.identifier(right_operand)):
            result["right_operand"] = {right_operand.tag: text}
        elif (text := self.number_literal(right_operand)):
            result["right_operand"] = {right_operand.tag: text}
        elif (text := self.string_literal(right_operand)):
            result["right_operand"] = {right_operand.tag: text}
        elif (text := self.null_identifier(right_operand)):
            result["right_operand"] = {right_operand.tag: text}
        elif res := self.bool_identifier(right_operand):
            result["right_operand"] = {"bool_identifier": res}
        elif (res := self.field_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.call_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.conditional_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.unary_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.binary_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif res := self.pointer_expression(right_operand):
            result["right_operand"] = {right_operand.tag: res}
        elif res := self.cast_expression(right_operand):
            result["right_operand"] = {right_operand.tag: res}
        elif res := self.parenthesized_expression(right_operand):
            result["right_operand"] = {right_operand.tag: res}
        elif res := self.char_literal(right_operand):
            result["right_operand"] = {right_operand.tag: res}
        elif res := self.subscript_expression(right_operand):
            result["right_operand"] = {right_operand.tag: res}
        elif res := self.sizeof_expression(right_operand):
            result["right_operand"] = {right_operand.tag: res}
        elif res := self.assignment_expression(right_operand):
            result["right_operand"] = {right_operand.tag: res}
        elif res := self.compound_literal_expression(right_operand):
            result["right_operand"] = {right_operand.tag: res}
        elif res := self.update_expression(right_operand):
            result["right_operand"] = {right_operand.tag: res}
        else:
            raise ValueError(f"Unhandled node: {right_operand.tag}")
        return result

    def update_expression(self, xml):
        if xml.tag != "update_expression":
            return None
        result = []
        for child in xml.getchildren():
            if (res := self.identifier(child)):
                result.append({child.tag: res})
            elif (res := self.update_expression(child)):
                result.append({child.tag: res})
            elif (res := self.field_expression(child)):
                result.append({child.tag: res})
            elif res := self.subscript_expression(child):
                result.append({child.tag: res})
            elif child.tag in ["double_plus", "double_minus"]:
                result.append({child.tag: self._text(child)})
            elif res := self.parenthesized_expression(child):
                result.append({child.tag: res})
            else:
                raise ValueError(f"Unhandled node: {child.tag}")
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
            if res := self.identifier(child):
                result.append({child.tag: res})
            elif res := self.call_expression(child):
                result.append({child.tag: res})
            elif res := self.assignment_expression(child):
                result.append({child.tag: res})
            elif res := self.update_expression(child):
                result.append({child.tag: res})
            elif res := self.cast_expression(child):
                result.append({child.tag: res})
            elif res := self.gnu_asm_expression(child):
                result.append({child.tag: res})
            elif res := self.subscript_expression(child):
                result.append({child.tag: res})
            elif res := self.goto_statement(child):
                result.append({child.tag: res})
            elif res := self.break_statement(child):
                result.append({child.tag: res})
            elif res := self.continue_statement(child):
                result.append({child.tag: res})
            elif res := self.expression_statement(child):
                result.append({child.tag: res})
            elif res := self.conditional_expression(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["semicolon"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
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
        result = {}
        for child in xml.getchildren():
            if (text := self.identifier(child)):
                result[child.tag] = text
            elif (text := self.field_expression(child)):
                result[child.tag] = text
            elif (res := self.argument_list(child)):
                result[child.tag] = res
            elif res := self.parenthesized_expression(child):
                result[child.tag] = res
            elif res := self.subscript_expression(child):
                result[child.tag] = res
            elif res := self.call_expression(child):
                result[child.tag] = res
            else:
                raise ValueError(f"Unhandled node: {child.tag}")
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
        elif res := self.parenthesized_expression(left_operand):
            result["left_operand"] = {left_operand.tag: res}
        else:
            raise ValueError(f"Unhandled node: {left_operand.tag}")
        # operator
        result["operator"] = self._text(op)
        # right_operand
        if (text := self.field_identifier(right_operand)):
            result["right_operand"] = {right_operand.tag: text}
        elif (res := self.call_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        elif (res := self.subscript_expression(right_operand)):
            result["right_operand"] = {right_operand.tag: res}
        else:
            raise ValueError(f"Unhandled node: {right_operand.tag}")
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
        elif res := self.call_expression(operand):
            result["operand"] = {operand.tag: res}
        elif res := self.parenthesized_expression(operand):
            result["operand"] = {operand.tag: res}
        elif res := self.cast_expression(operand):
            result["operand"] = {operand.tag: res}
        elif res := self.update_expression(operand):
            result["operand"] = {operand.tag: res}
        else:
            raise ValueError(f"Unhandled node: {operand.tag}")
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
            elif res := self.pointer_expression(child):
                result[child.tag] = res
            elif res := self.assignment_expression(child):
                result[child.tag] = res
            elif res := self.number_literal(child):
                result[child.tag] = res
            elif res := self.conditional_expression(child):
                result[child.tag] = res
            elif res := self.cast_expression(child):
                result[child.tag] = res
            elif res := self.subscript_expression(child):
                result[child.tag] = res
            elif res := self.parenthesized_expression(child):
                result[child.tag] = res
            elif res := self.update_expression(child):
                result[child.tag] = res
            elif res := self.bool_identifier(child):
                result[child.tag] = res
            elif res := self.string_literal(child):
                result[child.tag] = res
            elif res := self.comma_expression(child):
                result[child.tag] = res
            elif res := self.concatenated_string(child):
                result[child.tag] = res
            else:
                if child.tag not in ["lparen", "rparen"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def sizeof_expression(self, xml):
        if xml.tag!= "sizeof_expression":
            return None
        result = []
        for child in xml.getchildren():
            if res := self.type_descriptor(child):
                result.append({child.tag: res})
            elif res := self.parenthesized_expression(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["lparen", "rparen", "sizeof"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def abstract_parenthesized_declarator(self, xml):
        if xml.tag != "abstract_parenthesized_declarator":
            return None
        result = []
        for child in xml.getchildren():
            if res := self.abstract_pointer_declarator(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["lparen", "rparen"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def abstract_function_declarator(self, xml):
        if xml.tag != "abstract_function_declarator":
            return None
        result = []
        for child in xml.getchildren():
            if res := self.abstract_parenthesized_declarator(child):
                result.append({child.tag: res})
            elif res := self.abstract_pointer_declarator(child):
                result.append({child.tag: res})
            elif res := self.parameter_list(child):
                result.append({child.tag: res})
            else:
                raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def type_descriptor(self, xml):
        if xml.tag != "type_descriptor":
            return None
        result = []
        for child in xml.getchildren():
            if text := self.identifier(child):
                result.append({child.tag: text})
            elif res := self.primitive_type(child):
                result.append({child.tag: res})
            elif text := self.type_identifier(child):
                result.append({child.tag: text})
            elif res := self.abstract_pointer_declarator(child):
                result.append({child.tag: res})
            elif res := self.struct_specifier(child):
                result.append({child.tag: res})
            elif res := self.enum_specifier(child):
                result.append({child.tag: res})
            elif res := self.type_qualifier(child):
                result.append({child.tag: res})
            elif res := self.sized_type_specifier(child):
                result.append({child.tag: res})
            elif res := self.union_specifier(child):
                result.append({child.tag: res})
            elif res := self.error_expression(child):
                result.append({child.tag: res})
            elif res := self.abstract_function_declarator(child):
                result.append({child.tag: res})
            else:
                raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def cast_expression(self, xml):
        if xml.tag!= "cast_expression":
            return None
        result = []
        for child in xml.getchildren():
            if res := self.identifier(child):
                result.append({child.tag: res})
            elif res := self.null_identifier(child):
                result.append({child.tag: res})
            elif res := self.number_literal(child):
                result.append({child.tag: res})
            elif res := self.type_descriptor(child):
                result.append({child.tag: res})
            elif res := self.pointer_expression(child):
                result.append({child.tag: res})
            elif res := self.type_identifier(child):
                result.append({child.tag: res})
            elif res := self.field_expression(child):
                result.append({child.tag: res})
            elif res := self.storage_class_specifier(child):
                result.append({child.tag: res})
            elif res := self.subscript_expression(child):
                result.append({child.tag: res})
            elif res := self.call_expression(child):
                result.append({child.tag: res})
            elif res := self.cast_expression(child):
                result.append({child.tag: res})
            elif res := self.parenthesized_expression(child):
                result.append({child.tag: res})
            elif res := self.unary_expression(child):
                result.append({child.tag: res})
            elif res := self.string_literal(child):
                result.append({child.tag: res})
            elif res := self.sizeof_expression(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["lparen", "rparen"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def conditional_expression(self, xml):
        if xml.tag != "conditional_expression":
            return None
        result = {}
        # [condition, true_expr, false_expr]
        _list = []
        for child in xml.getchildren():
            if res := self.identifier(child):
                _list.append({child.tag: res})
            elif res := self.number_literal(child):
                _list.append({child.tag: res})
            elif res := self.string_literal(child):
                _list.append({child.tag: res})
            elif res := self.null_identifier(child):
                _list.append({child.tag: res})
            elif res := self.call_expression(child):
                _list.append({child.tag: res})
            elif res := self.field_expression(child):
                _list.append({child.tag: res})
            elif res := self.cast_expression(child):
                _list.append({child.tag: res})
            elif res := self.unary_expression(child):
                _list.append({child.tag: res})
            elif res := self.parenthesized_expression(child):
                _list.append({child.tag: res})
            elif res := self.binary_expression(child):
                _list.append({child.tag: res})
            elif res := self.bool_identifier(child):
                _list.append({child.tag: res})
            elif res := self.pointer_expression(child):
                _list.append({child.tag: res})
            elif res := self.char_literal(child):
                _list.append({child.tag: res})
            else:
                if child.tag not in ["question", "colon"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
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
            if (res := self.field_expression(child)):
                _list.append({child.tag: res})
            elif (res := self.subscript_expression(child)):
                _list.append({child.tag: res})
            elif (res := self.identifier(child)):
                _list.append({child.tag: res})
            elif (res := self.number_literal(child)):
                _list.append({child.tag: res})
            elif res := self.binary_expression(child):
                _list.append({child.tag: res})
            elif res := self.update_expression(child):
                _list.append({child.tag: res})
            elif res := self.call_expression(child):
                _list.append({child.tag: res})
            elif res := self.parenthesized_expression(child):
                _list.append({child.tag: res})
            elif res := self.unary_expression(child):
                _list.append({child.tag: res})
            elif res := self.cast_expression(child):
                _list.append({child.tag: res})
            elif res := self.pointer_expression(child):
                _list.append({child.tag: res})
            else:
                if child.tag not in ["lbracket", "rbracket"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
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
            elif (text := self.number_literal(child)):
                result.append({child.tag: text})
            elif (text := self.string_literal(child)):
                result.append({child.tag: text})
            elif res := self.char_literal(child):
                result.append({child.tag: res})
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
            elif (res := self.error_expression(child)):
                result.append(res)
            elif (res := self.subscript_expression(child)):
                result.append({child.tag: res})
            elif res := self.sizeof_expression(child):
                result.append({child.tag: res})
            elif res := self.null_identifier(child):
                result.append({child.tag: res})
            elif res := self.bool_identifier(child):
                result.append({"bool_identifier": res})
            elif res := self.cast_expression(child):
                result.append({child.tag: res})
            elif res := self.concatenated_string(child):
                result.append({child.tag: res})
            elif res := self.conditional_expression(child):
                result.append({child.tag: res})
            elif res := self.comment(child):
                result.append({child.tag: res})
            elif res := self.parenthesized_expression(child):
                result.append({child.tag: res})
            elif res := self.update_expression(child):
                result.append({child.tag: res})
            elif res := self.assignment_expression(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["lparen", "rparen", "comma"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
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
            if res := self.identifier(child):
                result.append({child.tag: res})
            elif res := self.primitive_type(child):
                result.append({child.tag: res})
            elif res := self.pointer_declarator(child):
                result.append({child.tag: res})
            elif res := self.struct_specifier(child):
                result.append({child.tag: res})
            elif res := self.enum_specifier(child):
                result.append({child.tag: res})
            elif res := self.type_identifier(child):
                result.append({child.tag: res})
            elif res := self.sized_type_specifier(child):
                result.append({child.tag: res})
            elif res := self.type_qualifier(child):
                result.append({child.tag: res})
            elif res := self.function_declarator(child):
                result.append({child.tag: res})
            elif res := self.error_expression(child):
                result.append(res)
            elif res := self.abstract_pointer_declarator(child):
                result.append({child.tag: res})
            elif res := self.array_declarator(child):
                result.append({child.tag: res})
            else:
                raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def variadic_parameter(self, xml):
        if xml.tag != "variadic_parameter":
            return None
        return {"variadic_parameter": "..."}

    def parameter_list(self, xml):
        result = []
        if xml.tag != "parameter_list":
            return None
        for child in xml.getchildren():
            if (res := self.parameter_declaration(child)):
                result.append({child.tag: res})
            # 省略号
            elif (res := self.variadic_parameter(child)):
                result.append(res)
            elif res := self.comment(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["lparen", "rparen", "comma"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        if not result:
            result.append({"blank_type": ""})
        return result

    def parenthesized_declarator(self, xml):
        if xml.tag != "parenthesized_declarator":
            return None
        result = []
        for child in xml.getchildren():
            if res := self.identifier(child):
                result.append({child.tag: res})
            elif res := self.pointer_declarator(child):
                result.append({child.tag: res})
            elif res := self.function_declarator(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["lparen", "rparen"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def function_declarator(self, xml):
        result = {}
        if xml.tag != "function_declarator":
            return None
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
            ptr.append(self._process_node(child))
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
                if _res := self.identifier(_child):
                    res.append({_child.tag: _res})
                elif _res := self.number_literal(_child):
                    res.append({_child.tag: _res})
                elif _res := self.binary_expression(_child):
                    res.append({_child.tag: _res})
                elif _res := self.field_identifier(_child):
                    res.append({_child.tag: _res})
                else:
                    if _child.tag not in ["lbracket", "rbracket", "array_declarator"]:
                        raise ValueError(f"Unhandled node: {_child.tag}")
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

    def _initializer_list_node(self, node):
        skip_list = ["lbrace", "rbrace", "comma"]
        handlers = {
            "identifier": self.identifier,
            "number_literal": self.number_literal,
            "string_literal": self.string_literal,
            "char_literal": self.char_literal,
            "initializer_list": self.initializer_list,
            "initializer_pair": self.initializer_pair,
            "call_expression": self.call_expression,
            "pointer_expression": self.pointer_expression,
            "sizeof_expression": self.sizeof_expression,
            "binary_expression": self.binary_expression,
            "unary_expression": self.unary_expression,
            "null": self.null_identifier,
        }
        handler = handlers.get(node.tag, None)
        if handler != None:
            return handler(node)
        else:
            if node.tag not in skip_list:
                raise ValueError(f"Unhandled node: {node.tag}")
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
            if res := self._initializer_list_node(child):
                if in_preproc:
                    preproc_block.append({child.tag: res})
                else:
                    result.append({child.tag: res})
        if not result:
            result.append({"blank_type": "{}"})
        return result

    def subscript_designator(self, xml):
        if xml.tag != "subscript_designator":
            return None
        result = []
        for child in xml.getchildren():
            if res := self.binary_expression(child):
                result.append({child.tag: res})
            elif res := self.call_expression(child):
                result.append({child.tag: res})
            elif res := self.identifier(child):
                result.append({child.tag: res})
            elif res := self.number_literal(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["lbracket", "rbracket"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def subscript_range_designator(self, xml):
        if xml.tag != "subscript_range_designator":
            return None
        result = []
        for child in xml.getchildren():
            if res := self.number_literal(child):
                result.append({child.tag: res})
            elif res := self.parenthesized_expression(child):
                result.append({child.tag: res})
            elif res := self.call_expression(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["lbracket", "rbracket", "ellipsis"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def _process_node(self, node):
        result = None
        if res := self.identifier(node):
            result = {node.tag: res}
        elif res := self.pointer_expression(node):
            result = {node.tag: res}
        elif res := self.subscript_expression(node):
            result = {node.tag: res}
        elif res := self.field_expression(node):
            result = {node.tag: res}
        elif res := self.number_literal(node):
            result = {node.tag: res}
        elif res := self.string_literal(node):
            result = {node.tag: res}
        elif res := self.concatenated_string(node):
            result = {node.tag: res}
        elif res := self.null_identifier(node):
            result = {node.tag: res}
        elif res := self.bool_identifier(node):
            result = {node.tag: res}
        elif res := self.initializer_list(node):
            result = {node.tag: res}
        elif res := self.initializer_pair(node):
            result = {node.tag: res}
        elif res := self.call_expression(node):
            result = {node.tag: res}
        elif res := self.conditional_expression(node):
            result = {node.tag: res}
        elif res := self.sizeof_expression(node):
            result = {node.tag: res}
        elif res := self.field_designator(node):
            result = {node.tag: res}
        elif res := self.subscript_designator(node):
            result = {node.tag: res}
        elif res := self.subscript_range_designator(node):
            result = {node.tag: res}
        elif res := self.binary_expression(node):
            result = {node.tag: res}
        elif res := self.unary_expression(node):
            result = {node.tag: res}
        elif res := self.cast_expression(node):
            result = {node.tag: res}
        elif res := self.parenthesized_expression(node):
            result = {node.tag: res}
        elif res := self.sizeof_expression(node):
            result = {node.tag: res}
        elif res := self.pointer_declarator(node):
            result = {node.tag: res}
        elif res := self.array_declarator(node):
            result = {node.tag: res}
        else:
            raise ValueError(f"Unhandled node: {node.tag}")
        return result

    def field_designator(self, xml):
        if xml.tag != "field_designator":
            return None
        result = []
        for child in xml.getchildren():
            if (res := self.field_identifier(child)):
                result.append({child.tag: res})
            else:
                if child.tag not in ["period"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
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
            ptr.append(self._process_node(child))
        result["left_operand"] = lhs
        result["right_operand"] = rhs
        return result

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
            if res := self.assignment_expression(child):
                result.append({child.tag: res})
            elif res := self.update_expression(child):
                result.append({child.tag: res})
            elif res := self.string_literal(child):
                result.append({child.tag: res})
            elif res := self.field_expression(child):
                result.append({child.tag: res})
            elif res := self.concatenated_string(child):
                result.append({child.tag: res})
            elif res := self.comma_expression(child):
                result.append({child.tag: res})
            elif res := self.identifier(child):
                result.append({child.tag: res})
            elif res := self.pointer_expression(child):
                result.append({child.tag: res})
            elif res := self.pointer_expression(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["comma"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def for_statement(self, xml):
        if xml.tag != "for_statement":
            return None
        result = {}
        condition = []
        statement = []
        for child in xml.getchildren():
            if (res := self.assignment_expression(child)):
                condition.append({child.tag: res})
            elif (res := self.binary_expression(child)):
                condition.append({child.tag: res})
            elif (res := self.update_expression(child)):
                condition.append({child.tag: res})
            elif res := self.identifier(child):
                condition.append({child.tag: res})
            elif res := self.field_expression(child):
                condition.append({child.tag: res})
            elif res := self.comma_expression(child):
                condition.append({child.tag: res})
            elif (res := self.declaration(child)):
                condition.append({child.tag: res})
            elif (res := self.parenthesized_expression(child)):
                condition.append({child.tag: res})
            elif res := self.expression_statement(child):
                statement.append({child.tag: res})
            elif (res := self.compound_statement(child)):
                statement = res
            elif res := self.subscript_expression(child):
                statement.append({child.tag: res})
            else:
                if child.tag not in ["for", "lparen", "rparen", "semicolon"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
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
            elif res := self.identifier(child):
                _nodes.append({child.tag: res})
            elif res := self.number_literal(child):
                _nodes.append({child.tag: res})
            elif res := self.char_literal(child):
                _nodes.append({child.tag: res})
            elif res := self.expression_statement(child):
                _nodes.append(res)
            elif res := self.compound_statement(child):
                _nodes.append(res)
            elif res := self.break_statement(child):
                _nodes.append({child.tag: res})
            elif res := self.goto_statement(child):
                _nodes.append({child.tag: res})
            elif res := self.if_statement(child):
                _nodes += self._handle_if_else(res)
            elif res := self.comment(child):
                _nodes.append({child.tag: res})
            elif res := self.return_statement(child):
                _nodes.append({child.tag: res})
            elif res := self.for_statement(child):
                _nodes.append({child.tag: res})
            elif res := self.switch_statement(child):
                _nodes.append({child.tag: res})
            elif res := self.labeled_statement(child):
                _nodes.append({child.tag: res})
            else:
                if child.tag not in ["case", "colon"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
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
            elif (res := self.while_statement(child)):
                result.append({child.tag: res})
            elif (res := self.labeled_statement(child)):
                result.append({child.tag: res["label"]})
                result.append(res["statement"])
            elif (res := self.return_statement(child)):
                result.append({child.tag: res})
            elif (res := self.expression_statement(child)):
                result.append({child.tag: res})
            elif (res := self.preproc_ifdef(child)):
                result += res
            elif (res := self.preproc_if(child)):
                result += res
            elif (res := self.compound_statement(child)):
                if not child.attrib.get("skip"):
                    result.append({child.tag: res})
            elif (res := self.break_statement(child)):
                result.append({child.tag: res})
            elif (res := self.continue_statement(child)):
                result.append({child.tag: res})
            elif res := self.do_statement(child):
                result.append({child.tag: res})
            elif res := self.switch_statement(child):
                result.append({child.tag: res})
            elif res := self.case_statement(child):
                result.append({child.tag: res})
            elif res := self.comment(child):
                result.append({child.tag: res})
            elif res := self.preproc_def(child):
                result.append({child.tag: res})
            elif res := self.preproc_call(child):
                result.append({child.tag: res})
            elif res := self.enum_specifier(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["lbrace", "rbrace", "semicolon"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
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
        if (res := self.expression_statement(statement)):
            result["statement"] = res
        elif (res := self.if_statement(statement)):
            result["statement"] = {statement.tag: res}
        elif (res := self.return_statement(statement)):
            result["statement"] = {statement.tag: res}
        elif res := self.for_statement(statement):
            result["statement"] = {statement.tag: res}
        elif res := self.while_statement(statement):
            result["statement"] = {statement.tag: res}
        else:
            raise ValueError(f"Unhandled node: {statement.tag}")
        return result

    def return_statement(self, xml):
        if xml.tag != "return_statement":
            return
        _nodes = [child for child in xml.getchildren()]
        statement = _nodes[1]
        result = {}
        if statement.tag in ["true", "false"]:
            result["bool_type"] = statement.tag
        elif statement.tag == "semicolon":
            result[statement.tag] = ""
        elif (res := self.identifier(statement)):
            result[statement.tag] = res
        elif (res := self.number_literal(statement)):
            result[statement.tag] = res
        elif (res := self.call_expression(statement)):
            result[statement.tag] = res
        elif (res := self.expression_statement(statement)):
            result[statement.tag] = res
        elif (res := self.unary_expression(statement)):
            result[statement.tag] = res
        elif res := self.binary_expression(statement):
            result[statement.tag] = res
        elif res := self.null_identifier(statement):
            result[statement.tag] = res
        elif res := self.field_expression(statement):
            result[statement.tag] = res
        elif res := self.subscript_expression(statement):
            result[statement.tag] = res
        elif res := self.cast_expression(statement):
            result[statement.tag] = res
        elif res := self.conditional_expression(statement):
            result[statement.tag] = res
        elif res := self.pointer_expression(statement):
            result[statement.tag] = res
        elif res := self.parenthesized_expression(statement):
            result[statement.tag] = res
        elif res := self.string_literal(statement):
            result[statement.tag] = res
        elif res := self.char_literal(statement):
            result[statement.tag] = res
        else:
            raise ValueError(f"Unhandled node: {statement.tag}")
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
            if res := self.struct_specifier(child):
                result.append({child.tag: res})
            elif res := self.type_identifier(child):
                result.append({child.tag: res})
            elif res := self.enum_specifier(child):
                result.append({child.tag: res})
            elif res := self.primitive_type(child):
                result.append({child.tag: res})
            elif res := self.pointer_declarator(child):
                result.append({child.tag: res})
            elif res := self.function_declarator(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["typedef", "semicolon"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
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
        if res := self.identifier(_node):
            _result["condition"] = {_node.tag: res}
        elif res := self.binary_expression(_node):
            _result["condition"] = {_node.tag: res}
        elif res := self.preproc_defined(_node):
            _result["condition"] = {_node.tag: res}
        elif res := self.parenthesized_expression(_node):
            _result["condition"] = {_node.tag: res}
        elif res := self.unary_expression(_node):
            _result["condition"] = {_node.tag: res}
        else:
            raise ValueError(f"Unhandled node: {_node.tag}")
        # statement
        statement = []
        for child in _nodes[2:]:
            if (res := self.if_statement(child)):
                statement += self._handle_if_else(res)
            elif (res := self.call_expression(child)):
                statement.append({child.tag: res})
            elif (res := self.declaration(child)):
                statement.append({child.tag: res})
            elif (res := self.assignment_expression(child)):
                statement.append({child.tag: res})
            elif (res := self.expression_statement(child)):
                statement.append({child.tag: res})
            elif res := self.case_statement(child):
                statement.append({child.tag: res})
            elif res := self.preproc_ifdef(child):
                statement += res
            elif res := self.preproc_elif(child):
                statement += res
            elif res := self.preproc_else(child):
                statement.append({child.tag: res})
            elif res := self.function_definition(child):
                statement.append({child.tag: res})
            elif res := self.preproc_include(child):
                statement.append({child.tag: res})
            elif res := self.preproc_call(child):
                statement.append({child.tag: res})
            elif res := self.preproc_if(child):
                statement += res
            elif res := self.preproc_def(child):
                statement.append({child.tag: res})
            elif res := self.preproc_function_def(child):
                statement.append({child.tag: res})
            elif res := self.comment(child):
                statement.append({child.tag: res})
            elif res := self.type_definition(child):
                statement.append({child.tag: res})
            elif res := self.return_statement(child):
                statement.append({child.tag: res})
            elif res := self.while_statement(child):
                statement.append({child.tag: res})
            elif res := self.for_statement(child):
                statement.append({child.tag: res})
            elif res := self.labeled_statement(child):
                statement.append({child.tag: res})
            elif res := self.do_statement(child):
                statement.append({child.tag: res})
            elif res := self.compound_statement(child):
                statement.append({child.tag: res})
            elif res := self.field_declaration(child):
                statement.append({child.tag: res})
            elif res := self.struct_specifier(child):
                statement.append({child.tag: res})
            elif res := self.switch_statement(child):
                statement.append({child.tag: res})
            else:
                if child.tag not in ["endif", "semicolon", "comma"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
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
            if (res := self.if_statement(child)):
                statement.append({child.tag: res})
            elif (res := self.call_expression(child)):
                statement.append({child.tag: res})
            elif (res := self.declaration(child)):
                statement.append({child.tag: res})
            elif (res := self.assignment_expression(child)):
                statement.append({child.tag: res})
            elif (res := self.expression_statement(child)):
                statement.append({child.tag: res})
            elif res := self.function_definition(child):
                statement.append({child.tag: res})
            elif res := self.preproc_def(child):
                statement.append({child.tag: res})
            elif res := self.for_statement(child):
                statement.append({child.tag: res})
            elif res := self.break_statement(child):
                statement.append({child.tag: res})
            elif res := self.preproc_function_def(child):
                statement.append({child.tag: res})
            elif res := self.return_statement(child):
                statement.append({child.tag: res})
            elif res := self.comment(child):
                statement.append({child.tag: res})
            elif res := self.preproc_include(child):
                statement.append({child.tag: res})
            else:
                if child.tag not in ["else"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        result["statement"] = statement
        return result

    def preproc_defined(self, xml):
        if xml.tag != "preproc_defined":
            return None
        result = []
        for child in xml.getchildren():
            if (res := self.identifier(child)):
                result.append({child.tag: res})
            elif res := self.comment(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["defined", "lparen", "rparen"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def preproc_def(self, xml):
        if xml.tag != "preproc_def":
            return None
        result = []
        for child in xml.getchildren():
            if res := self.identifier(child):
                result.append({child.tag: res})
            elif res := self.preproc_arg(child):
                result.append({child.tag: res})
            elif res := self.comment(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["define"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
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
            if res := self.identifier(child):
                result.append({child.tag: res})
            elif res := self.preproc_params(child):
                result.append({child.tag: res})
            elif res := self.preproc_arg(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["define"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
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
            if res := self.string_literal(child):
                result.append({child.tag: res})
            elif res := self.system_lib_string(child):
                result.append({child.tag: res})
            elif res := self.comment(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["include"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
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
        result = {}
        for child in xml.getchildren():
            if res := self.preproc_directive(child):
                result[child.tag] = res
            elif res := self.preproc_arg(child):
                result[child.tag] = res
            else:
                raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def comment(self, xml):
        if xml.tag != "comment":
            return None
        return self._text(xml)

    def parse(self):
        xml_root = self.generate_xml()
        result = []
        for child in xml_root.getchildren():
            if res := self.function_definition(child):
                result.append({child.tag: res})
            elif res := self.declaration(child):
                result.append({child.tag: res})
            elif res := self.struct_specifier(child):
                result.append({child.tag: res})
            elif res := self.expression_statement(child):
                result.append({child.tag: res})
            elif res := self.comment(child):
                result.append({child.tag: res})
            elif res := self.preproc_ifdef(child):
                result += res
            elif res := self.preproc_if(child):
                result += res
            elif res := self.preproc_include(child):
                result.append({child.tag: res})
            elif res := self.preproc_def(child):
                result.append({child.tag: res})
            elif res := self.preproc_function_def(child):
                result.append({child.tag: res})
            elif res := self.preproc_call(child):
                result.append({child.tag: res})
            elif res := self.type_identifier(child):
                result.append({child.tag: res})
            elif res := self.type_definition(child):
                result.append({child.tag: res})
            elif res := self.enum_specifier(child):
                result.append({child.tag: res})
            else:
                if child.tag not in ["semicolon"]:
                    raise ValueError(f"Unhandled node: {child.tag}")
        return result
