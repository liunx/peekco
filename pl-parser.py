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
            ",": "comma",
            ";": "semicolon",
            "(": "lparen",
            ")": "rparen",
            "{": "lbrace",
            "}": "rbrace",
            "*": "star",
            "->": "arrow",
            ":": "colon",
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


class PyParser(BaseParser):
    def __init__(self):
        import tree_sitter_python

        lang = Language(tree_sitter_python.language())
        super().__init__(lang)


c_code = """
int sock_create(int family, int type, int protocol, struct socket **res)
{
	return __sock_create(current->nsproxy->net_ns, family, type, protocol, res, 0);
}
"""

py_code = """
def hello():
    print("Hello, World!")

"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Parse source code and extract AST or structured data. Supports C and Python languages."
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
        "-l",
        "--lang",
        choices=["c", "py"],
        default="c",
        help="Choose language parser: 'c' for C language, 'py' for Python",
    )
    args = parser.parse_args()

    # 根据选择的语言创建对应的解析器实例
    if args.lang == "py":
        parser_instance = PyParser()
        parser_instance.set_source_code(py_code)
    else:
        parser_instance = CParser()
        parser_instance.set_source_code(c_code)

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

    # 新增: 输出XML
    if args.xml:
        xml_root = parser_instance.generate_xml()
        tree = ET.ElementTree(xml_root)
        tree.write(
            "ast.xml", encoding="utf-8", xml_declaration=True, pretty_print=True
        )
        print("AST XML written to ast.xml")
