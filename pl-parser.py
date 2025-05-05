# pl-parser.py
# Programming Languages Parser
from tree_sitter import Parser, Language
import argparse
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
            "<<": "left_shift",
            ">>": "right_shift",
            # 赋值运算符
            "+=":  "add_assign",
            "-=": "subtract_assign",
            "*=": "multiply_assign",
            "/=": "divide_assign",
            "&=": "bitwise_and_assign",
            "|=": "bitwise_or_assign",
            "^=": "bitwise_xor_assign",
            "<<=": "left_shift_assign",
            ">>=": "right_shift_assign",
            # xxx
            "<-": "left_arrow",
            "->": "right_arrow",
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

    def find_parameters(self, xml):
        result = []
        # 找到所有参数
        elems = xml.xpath("./parameter_declaration")
        for elem in elems:
            text = self._text(elem)
            result.append(text)
        return result

    def find_function(self, xml):
        fun_dict = {}
        # 函数名
        elem = xml.xpath("./function_declarator/identifier")[0]
        text = self._text(elem)
        fun_dict['name'] = text
        # 返回类型
        elem = xml.xpath("./primitive_type")[0]
        text = self._text(elem)
        fun_dict['return_type'] = text
        # 存储类说明符
        elem = xml.xpath("./storage_class_specifier")
        if elem:
            text = self._text(elem[0])
            fun_dict['storage_class_specifier'] = text
        # 参数列表
        elem = xml.xpath("./function_declarator/parameter_list")
        params = []
        if elem:
            params = self.find_parameters(elem[0])
        fun_dict['parameter_list'] = params
        # 函数体
        elems = xml.xpath("./compound_statement/*")
        for elem in elems:
            if elem.tag in ["lbrace", "rbrace"]:
                continue
            # 变量声明
            if elem.tag == "declaration":
                text = self._text(elem)
                print(f"变量声明: {text}")
            elif elem.tag == "expression_statement":
                text = self._text(elem)
                print(f"表达式语句: {text}")
            elif elem.tag == "if_statement":
                text = self._text(elem)
                print(f"条件语句: {text}")

        return fun_dict

    def generate_uml(self):
        xml_root = self.generate_xml()
        # 获取所有函数定义
        elems = xml_root.xpath("//function_definition")
        for elem in elems:
            fun_dict = self.find_function(elem)
            # print(fun_dict)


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

    # 遍历并解析 AST
    parser_instance.walk(parser_instance.root_node)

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
