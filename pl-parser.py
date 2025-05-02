# pl-parser.py
# Programming Languages Parser
from tree_sitter import Parser, Language
import argparse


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
            "text": self.source_bytes[node.start_byte:node.end_byte].decode("utf-8", errors="replace"),
            "children": [self.build_ast_dict(child) for child in node.children],
        }

    def _walk(self, node, depth=0, detailed=False):
        indent = "  " * depth
        if detailed:
            text = self.source_bytes[node.start_byte:node.end_byte].decode("utf-8", errors="replace").strip()[:40]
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


class CParser(BaseParser):
    def __init__(self):
        import tree_sitter_c

        lang = Language(tree_sitter_c.language())
        super().__init__(lang)
        self.result = {
            "macros": [],
            "globals": [],
            "functions": [],
            "structs": [],
            "unions": [],
            "enums": [],
            "typedefs": [],
        }

    def parse_declaration(self, node):
        var_type = ""
        var_name = ""
        for child in node.children:
            if child.type in ("primitive_type", "type_identifier"):
                var_type = child.text.decode()
            elif child.type == "identifier":
                var_name = child.text.decode()
            elif child.type == "struct_specifier":
                var_type = self.handle_struct_specifier(child)
            elif child.type == "union_specifier":
                var_type = self.handle_union_specifier(child)
            elif child.type == "enum_specifier":
                var_type = self.handle_enum_specifier(child)
        if var_type and var_name:
            return {"name": var_name, "type": var_type}
        return None

    def parse_type_node(self, node):
        if node.type == "struct_specifier":
            return self.handle_struct_specifier(node)
        elif node.type == "union_specifier":
            return self.handle_union_specifier(node)
        elif node.type == "enum_specifier":
            return self.handle_enum_specifier(node)
        elif node.type in ("primitive_type", "type_identifier"):
            return {"kind": "primitive", "name": node.text.decode()}
        elif node.type == "pointer_declarator":
            base = self.parse_type_node(node.children[0])
            return {"kind": "pointer", "base": base}
        elif node.type == "array_declarator":
            base = self.parse_type_node(node.children[0])
            size = ""
            for c in node.children:
                if c.type == "number_literal":
                    size = c.text.decode()
            return {"kind": "array", "base": base, "size": size}
        return {"kind": "unknown", "text": node.text.decode()}

    def handle_field_declaration(self, node):
        field_info = {
            "name": "",
            "type": None
        }
        for child in node.children:
            if child.type in ("primitive_type", "type_identifier", "struct_specifier", "union_specifier", "enum_specifier"):
                field_info["type"] = self.parse_type_node(child)
            elif child.type == "identifier":
                field_info["name"] = child.text.decode()
        if field_info["name"] and field_info["type"]:
            return field_info
        return None

    def handle_struct_specifier(self, node):
        struct_info = {
            "kind": "struct",
            "name": "",
            "fields": []
        }
        for child in node.children:
            if child.type == "type_identifier":
                struct_info["name"] = child.text.decode()
            elif child.type == "field_declaration_list":
                for field in child.children:
                    if field.type == "field_declaration":
                        field_info = self.handle_field_declaration(field)
                        if field_info:
                            struct_info["fields"].append(field_info)
        self.result["structs"].append(struct_info)
        return struct_info

    def handle_union_specifier(self, node):
        union_info = {
            "kind": "union",
            "name": "",
            "fields": []
        }
        for child in node.children:
            if child.type == "type_identifier":
                union_info["name"] = child.text.decode()
            elif child.type == "field_declaration_list":
                for field in child.children:
                    if field.type == "field_declaration":
                        field_info = self.handle_field_declaration(field)
                        if field_info:
                            union_info["fields"].append(field_info)
        self.result["unions"].append(union_info)
        return union_info

    def handle_enum_specifier(self, node):
        enum_info = {
            "kind": "enum",
            "name": "",
            "values": []
        }
        for child in node.children:
            if child.type == "type_identifier":
                enum_info["name"] = child.text.decode()
            elif child.type == "enumerator_list":
                for item in child.children:
                    if item.type == "enumerator":
                        name = ""
                        value = ""
                        for c in item.children:
                            if c.type == "identifier":
                                name = c.text.decode()
                            elif c.type == "=":
                                if c.next_named_sibling:
                                    value = c.next_named_sibling.text.decode()
                        enum_info["values"].append({"name": name, "value": value})
        self.result["enums"].append(enum_info)
        return enum_info

    def handle_typedef(self, node):
        alias = {
            "original": "",
            "new": ""
        }
        for child in node.children:
            if child.type in ("primitive_type", "type_identifier", "struct_specifier", "union_specifier", "enum_specifier"):
                alias["original"] = self.parse_type_node(child)
            elif child.type == "identifier":
                alias["new"] = child.text.decode()
        if alias["original"] and alias["new"]:
            self.result["typedefs"].append(alias)
        return alias

    def handle_preproc_define(self, node):
        macro = {
            "name": "",
            "value": "",
            "is_function_like": False
        }
        for child in node.children:
            if child.type == "preproc_arg":
                macro["name"] = child.text.decode()
            elif child.type == "preproc_def":
                macro["value"] = child.text.decode()
            elif child.type == "preproc_params":
                macro["is_function_like"] = True
        self.result["macros"].append(macro)
        return macro

    def handle_declaration(self, node):
        var_info = self.parse_declaration(node)
        if var_info:
            self.result["globals"].append(var_info)
        return var_info

    def handle_function_definition(self, node):
        func_info = {
            "name": "",
            "return_type": "",
            "parameters": [],
            "body": []
        }

        for child in node.children:
            if child.type == "function_declarator":
                for c in child.children:
                    if c.type == "identifier":
                        func_info["name"] = c.text.decode()

            elif child.type in ("primitive_type", "type_identifier", "struct_specifier"):
                func_info["return_type"] = self.parse_type_node(child)

            elif child.type == "parameter_list":
                for param in child.children:
                    if param.type == "parameter_declaration":
                        param_info = {"name": "", "type": None}
                        for c in param.children:
                            if c.type in ("primitive_type", "type_identifier", "struct_specifier", "union_specifier", "enum_specifier"):
                                param_info["type"] = self.parse_type_node(c)
                            elif c.type == "identifier":
                                param_info["name"] = c.text.decode()
                        if param_info["name"] and param_info["type"]:
                            func_info["parameters"].append(param_info)

            elif child.type == "compound_statement":
                for stmt in child.children:
                    if stmt.type not in ("{", "}", ""):
                        func_info["body"].append(self.build_ast_dict(stmt))

        self.result["functions"].append(func_info)
        return func_info


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Parse C source code and extract AST or structured data.")
    parser.add_argument("-a", "--ast", action="store_true", help="Print the AST tree structure for debugging")
    parser.add_argument("-j", "--json", action="store_true", help="Output parsed structured result in JSON format")
    args = parser.parse_args()

    code = '''
int sock_create(int family, int type, int protocol, struct socket **res)
{
	return __sock_create(current->nsproxy->net_ns, family, type, protocol, res, 0);
}
    '''

    c_parser = CParser()
    c_parser.set_source_code(code)

    # 可选：打印 AST 结构
    if args.ast:
        c_parser.show_syntax_tree(detailed=True)

    # 遍历并解析 AST
    c_parser.walk(c_parser.root_node)

    # 可选：输出结构化结果
    if args.json:
        import json
        print("\n\nStructured JSON Output:")
        print(json.dumps(c_parser.get_parsed_result(), indent=2, ensure_ascii=False))