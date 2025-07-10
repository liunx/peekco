import sys
from tree_sitter import Parser
from lxml import etree as ET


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

    def _walk(self, node, depth=0, detailed=False, error_only=False):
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
        if error_only:
            if node.type == "ERROR":
                if self.error_count > 3:
                    sys.exit(-1)
                self.error_count += 1
                self.error_lines = 0
            if self.error_lines < 5:
                print(line)
                self.error_lines += 1
        else:
            print(line)
        for child in node.children:
            self._walk(child, depth + 1, detailed, error_only)

    def show_syntax_tree(self, detailed=False, error_only=False):
        print("\nSyntax Tree Structure:")
        self.error_lines = 99
        self.error_count = 0
        self._walk(self.root_node, detailed=detailed, error_only=error_only)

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

    def generate_ast(self):
        """将AST转换为XML Element对象"""
        ast_dict = self.build_ast_dict(self.root_node)
        return ast_dict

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
            "%=": "modulus_assign",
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
            # 宏定义
            "#define": "define",
            "#ifdef": "ifdef",
            "#ifndef": "ifndef",
            "#include": "include",
            "#undef": "undef",
            "#if": "if",
            "#elif": "elif",
            "#else": "else",
            "#endif": "endif",
            # python 特有的
            "is not": "is_not",
            "not in": "not_in",
        }

        tag = node_dict["type"].strip()
        if not tag:
            return None
        element = ET.Element(special_chars.get(tag, tag))  # 使用lxml的Element

        element.set("start_byte", str(node_dict["start_byte"]))
        element.set("end_byte", str(node_dict["end_byte"]))

        for child in node_dict["children"]:
            child_element = self._dict_to_xml(child)
            if child_element is not None:
                element.append(child_element)
        return element
