import sqlite3
from find import FileFinder
import argparse
from lxml import etree
import sys
import traceback


class CodeDB:
    """代码分析数据库管理类"""

    def __init__(self, dbname="db/codedb.sqlite"):
        """初始化数据库连接"""
        self.conn = sqlite3.connect(dbname)
        self._create_tables()
        self.handlers = {
            "preproc_if": self.preproc_condition,
            "preproc_ifdef": self.preproc_condition,
            "preproc_elif": self.preproc_condition,
            "preproc_else": self.preproc_condition,
            "preproc_include": self.default,
            "preproc_def": self.default,
            "preproc_function_def": self.default,
            "preproc_call": self.default,
            "function_definition": self.function_definition,
            "declaration": self.declaration,
            "declarator": self.default,
            "init_declarator": self.init_declarator,
            "pointer_declarator": self.pointer_declarator,
            "array_declarator": self.array_declarator,
            "function_declarator": self.function_declarator,
            "parenthesized_declarator": self.parenthesized_declarator,
            "identifier": self.identifier,
            "comment": self.default,
            "expression_statement": self.expression_statement,
            "struct_specifier": self.struct_specifier,
            "call_expression": self.call_expression,
        }

    def _create_tables(self):
        """创建数据库表结构"""
        cursor = self.conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS codedb (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                type TEXT NOT NULL,
                scope TEXT NOT NULL,
                location TEXT NOT NULL,
                refer_to TEXT,
                refered_by TEXT,
                in_preproc TEXT NOT NULL,
                remark TEXT
            )
            """
        )
        self.conn.commit()

    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
            self.conn = None

    def __enter__(self):
        """支持上下文管理器"""
        return self

    def __exit__(self):
        """退出上下文时自动关闭连接"""
        self.conn.close()

    def query_data(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM codedb")
        # 获取列名
        columns = [description[0] for description in cursor.description]
        # 打印列名
        print(columns)
        rows = cursor.fetchall()
        for row in rows:
            print(row)
        cursor.close()

    def insert_data(self, tree, rel_path):
        result = []
        for child in list(tree):
            res = self._handle_node(child, rel_path)
            if isinstance(res, list):
                result.extend(res)
            elif isinstance(res, tuple):
                result.append(res)
            else:
                raise ValueError(f"Unhandled node: {child.tag}")
        cursor = self.conn.cursor()
        cursor.executemany(
            "INSERT INTO codedb (name, type, scope, location, refer_to, refered_by, in_preproc, remark) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            result,
        )
        self.conn.commit()
        cursor.close()

    def default(self, tree, rel_path, in_preproc=False):
        return []

    def preproc_condition(self, tree, rel_path, in_preproc=True):
        result = []
        _node = tree.xpath("./statement")[0]
        for child in list(_node):
            res = self._handle_node(child, rel_path, in_preproc=True)
            if isinstance(res, list):
                result.extend(res)
            elif isinstance(res, tuple):
                result.append(res)
            else:
                raise ValueError(f"Unhandled node: {child.tag}")
        return result

    def _get_scope(self, tree):
        for child in list(tree):
            if child.tag == "storage_class_specifier":
                if child.text.strip() == "static":
                    return "local"
        return "global"

    def _get_path(self, tree):
        root = tree.getroottree()
        return root.getpath(tree)

    def _sql_data(
        self,
        tree,
        name,
        rel_path,
        type=None,
        scope="global",
        refer_to=None,
        refered_by=None,
        in_preproc=False,
        remark=None,
    ):
        return (
            name,
            type if type else tree.tag,
            scope,
            f"{rel_path}:{self._get_path(tree)}",
            refer_to,
            refered_by,
            str(in_preproc).lower(),
            remark
        )

    def function_definition(self, tree, rel_path, in_preproc=False):
        name = tree.xpath("./function_head/function_name")[0].text.strip()
        _node = tree.xpath("./function_head/return_type")[0]
        scope = self._get_scope(_node)
        return self._sql_data(
            tree,
            name,
            rel_path,
            scope=scope,
            in_preproc=in_preproc,
        )

    def function_declarator(self, tree, rel_path, in_preproc=False):
        return self._handle_node(list(tree)[0], rel_path, in_preproc)

    def parenthesized_declarator(self, tree, rel_path, in_preproc=False):
        _node = tree.xpath("./declarator/*")
        # skip comment
        for child in list(_node):
            if child.tag != "comment":
                return self._handle_node(child, rel_path, in_preproc)
        raise ValueError

    def identifier(self, tree, rel_path, in_preproc=False):
        return tree.text.strip()

    def _handle_node(self, tree, rel_path, in_preproc=False, scope="local"):
        if handler := self.handlers.get(tree.tag, None):
            try:
                return handler(tree, rel_path, in_preproc=in_preproc)
            except Exception as e:
                traceback.print_exc()
                print(etree.tostring(tree, pretty_print=True).decode('utf-8'))
                sys.exit(1)
        else:
            raise ValueError(f"Unknown node: {tree.tag}")

    def init_declarator(self, tree, rel_path, in_preproc=False):
        if _node := tree.xpath("./left_operand/identifier"):
            return self._handle_node(_node[0], rel_path, in_preproc)
        elif _node := tree.xpath("./left_operand/declarator"):
            return self._handle_node(_node[0], rel_path, in_preproc)
        elif _node := tree.xpath("./left_operand/array_declarator"):
            return self._handle_node(_node[0], rel_path, in_preproc)
        elif _node := tree.xpath("./left_operand/function_declarator"):
            return self._handle_node(_node[0], rel_path, in_preproc)
        else:
            raise ValueError

    def pointer_declarator(self, tree, rel_path, in_preproc=False):
        _node = tree.xpath("./declarator")[0]
        # skip comment
        for child in list(_node):
            if child.tag!= "comment":
                return self._handle_node(child, rel_path, in_preproc)
        raise ValueError

    def array_declarator(self, tree, rel_path, in_preproc=False):
        _node = tree.xpath("./array_name/identifier")[0]
        return _node.text.strip()

    def declaration(self, tree, rel_path, in_preproc=False):
        result = []
        # find scope
        _node = tree.xpath("./declarator_type_list")[0]
        scope = self._get_scope(_node)
        _node = tree.xpath("./declarator_list")[0]
        for child in list(_node):
            res = self._handle_node(child, rel_path)
            if isinstance(res, list):
                result.extend(res)
            else:
                result.append(self._sql_data(
                    child,
                    res,
                    rel_path,
                    scope=scope,
                    in_preproc=in_preproc,
                ))
        return result

    def struct_specifier(self, tree, rel_path, in_preproc=False):
        # name
        name = tree.xpath("./type_identifier")[0].text.strip()
        return self._sql_data(
            tree,
            name,
            rel_path,
            scope="local",
            in_preproc=in_preproc,
        )

    def expression_statement(self, tree, rel_path, in_preproc=False):
        # let's check some attributes of commented
        prev = tree.getprevious()
        if prev is None or prev.tag != "comment":
            return self._handle_node(list(tree)[0], rel_path, in_preproc)
        scope = "global"
        while True:
            text = prev.text.strip()
            if text == "/*static*/":
                scope = "local"
                break
            prev = prev.getprevious()
            if prev is None or prev.tag != "comment":
                break
        return self._handle_node(list(tree)[0], rel_path, in_preproc, scope)

    def handle_linux_macro(self, tree, text):
        result = {}
        if text.startswith("EXPORT_SYMBOL"):
            result["name"] = tree.xpath("./argument_list/identifier")[0].text.strip()
            result["type"] = text.lower()
            result["scope"] = "global"
        elif text.startswith("DECLARE_COMPLETION"):
            result["name"] = tree.xpath("./argument_list/identifier")[0].text.strip()
            result["type"] = text.lower()
        elif text.startswith("DEFINE_PER_CPU"):
            result["name"] = tree.xpath("./argument_list/identifier")[0].text.strip()
            result["type"] = text.lower()
            result["scope"] = "global"
        elif text.startswith("LIST_HEAD"):
            result["name"] = tree.xpath("./argument_list/identifier")[0].text.strip()
            result["type"] = text.lower()
        else:
            # raise ValueError(f"Unhandled linux macro: {text}")
            print(f"Unhandled linux macro: {text}")
        return result

    def call_expression(self, tree, rel_path, in_preproc=False, scope="local"):
        # when call_expression happend outside of function, it should be a preproc call
        result = []
        # name
        name = tree.xpath("./identifier")[0].text.strip()
        res = self.handle_linux_macro(tree, name)
        if res:
            return self._sql_data(
                tree,
                res["name"],
                rel_path,
                type=res["type"],
                scope=res.get("scope", scope),
                in_preproc=in_preproc,
            )
        return result


def main():
    parser = argparse.ArgumentParser(
        description="Search for files in a project root directory and parse them."
    )
    parser.add_argument("source", help="Source root directory to search in.")
    args = parser.parse_args()
    finder = FileFinder(root_dir=args.source)
    files = finder.find_files()
    db = CodeDB()
    for file in files:
        rel_path = file.relative_to(FileFinder(root_dir=args.source).root_dir)
        print(rel_path)
        tree = etree.parse(file).getroot()
        db.insert_data(tree, rel_path)
    # show the db
    db.query_data()


if __name__ == "__main__":
    main()
