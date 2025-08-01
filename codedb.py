import sqlite3
from find import FileFinder
import argparse
from lxml import etree
import sys
import traceback


class CodeDB:
    """代码分析数据库管理类"""

    def __init__(self, source, dbname="db/codedb.sqlite"):
        """初始化数据库连接"""
        self.source = source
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
            "type_definition": self.type_definition,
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
            "enum_specifier": self.enum_specifier,
            "union_specifier": self.union_specifier,
            "call_expression": self.call_expression,
            "assignment_expression": self.assignment_expression,
            "gnu_asm_expression": self.default,
            "blank_type": self.default,
        }

    def _create_tables(self):
        """创建数据库表结构"""
        cursor = self.conn.cursor()
        cursor.executescript(
            """
            CREATE TABLE IF NOT EXISTS object_table (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                type TEXT NOT NULL,
                scope TEXT NOT NULL,
                location TEXT NOT NULL,
                refer_to TEXT,
                refered_by TEXT,
                in_preproc TEXT NOT NULL,
                remark TEXT
            );
            CREATE TABLE IF NOT EXISTS referto_table (
                id INTEGER PRIMARY KEY,
                object_id INTEGER,
                object_name TEXT NOT NULL,
                referto_id INTEGER,
                referto_name TEXT NOT NULL,
                type TEXT NOT NULL,
                scope TEXT NOT NULL,
                location TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS referedby_table (
                id INTEGER PRIMARY KEY,
                object_id INTEGER,
                referedby_id INTEGER,
                referedby_name TEXT NOT NULL,
                type TEXT NOT NULL,
                scope TEXT NOT NULL,
                location TEXT NOT NULL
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

    def _exception_dump(self, tree):
        traceback.print_exc()
        print(etree.tostring(tree, pretty_print=True).decode("utf-8"))
        sys.exit(1)

    def query_data(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM object_table")
        # 获取列名
        columns = [description[0] for description in cursor.description]
        # 打印列名
        print(columns)
        rows = cursor.fetchall()
        for row in rows:
            print(row)
        cursor.close()

    def build_object_table(self, tree, rel_path):
        result = []
        for child in list(tree):
            res = self._handle_node(child, rel_path)
            if isinstance(res, list):
                result.extend(res)
            elif isinstance(res, tuple):
                result.append(res)
            else:
                self._exception_dump(child)
        cursor = self.conn.cursor()
        cursor.executemany(
            "INSERT INTO object_table (name, type, scope, location, refer_to, refered_by, in_preproc, remark) "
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
                print(res)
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
            remark,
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

    def type_definition(self, tree, rel_path, in_preproc=False):
        if _node := tree.xpath("./type_identifier"):
            name = _node[0].text.strip()
        elif _node := tree.xpath("./declarator/type_identifier"):
            name = _node[0].text.strip()
        elif _node := tree.xpath("./function_declarator/parenthesized_declarator/type_identifier"):
            name = _node[0].text.strip()
        elif _node := tree.xpath("./function_declarator/parenthesized_declarator/declarator/type_identifier"):
            name = _node[0].text.strip()
        elif _node := tree.xpath("./declarator/function_declarator/parenthesized_declarator/declarator/type_identifier"):
            name = _node[0].text.strip()
        else:
            raise ValueError
        return self._sql_data(
            tree,
            name,
            rel_path,
            scope="global",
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
        try:
            handler = self.handlers.get(tree.tag)
            return handler(tree, rel_path, in_preproc=in_preproc)
        except Exception as e:
            self._exception_dump(tree)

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
            if child.tag in ["comment", "type_qualifier"]:
                continue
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
                result.append(
                    self._sql_data(
                        child,
                        res,
                        rel_path,
                        scope=scope,
                        in_preproc=in_preproc,
                    )
                )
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

    def enum_specifier(self, tree, rel_path, in_preproc=False):
        # take care of anonymous enum
        result = []
        if name := tree.xpath("./type_identifier"):
            result = self._sql_data(
                tree,
                name[0].text.strip(),
                rel_path,
                scope="local",
                in_preproc=in_preproc,
            )
        else:
            _nodes = tree.xpath("./enumerator")
            for _node in _nodes:
                result += self._sql_data(
                    tree,
                    _node.text.strip(),
                    rel_path,
                    scope="local",
                    in_preproc=in_preproc,
                )
        return result

    def union_specifier(self, tree, rel_path, in_preproc=False):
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

    def assignment_expression(self, tree, rel_path, in_preproc=False, scope="local"):
        _node = tree.xpath("./left_operand/*")[0]
        return self._handle_node(_node, rel_path)

    def query_object_id(self, obj_name):
        cursor = self.conn.cursor()
        result = cursor.execute(
            "SELECT id FROM object_table WHERE name=?", (obj_name,)
        ).fetchall()
        cursor.close()
        return result

    def insert_referto_table(self, data):
        cursor = self.conn.cursor()
        cursor.executemany(
            "INSERT INTO referto_table (object_id, object_name, referto_id, referto_name, type, scope, location) "
            "VALUES (?,?,?,?,?,?,?)",
            data,
        )
        self.conn.commit()
        cursor.close()

    def is_external_var(self, tree, name):
        if tree.xpath(f".//declaration//identifier[text()='{name}']"):
            return False
        return True

    def _get_name(self, node):
        name = None
        if node.tag == "identifier":
            name =  node.text.strip()
        else:
            raise ValueError(f"Unhandled node: {node.tag}")
        return name

    def _gen_sql_data(self, name, object_id, object_name, type, scope, fpath, xpath):
        result = []
        if res := self.query_object_id(name):
            for _res in res:
                result.append(
                    (
                        object_id,
                        object_name,
                        _res[0],
                        name,
                        type,
                        scope,
                        f"{fpath}:{xpath}",
                    )
                )
        else:
            result.append(
                (
                    object_id,
                    object_name,
                    -1,
                    name,
                    type,
                    scope,
                    f"{fpath}:{xpath}",
                )
            )
        return result

    def record_from_argument_list(self, tree, object_id, object_name, fpath):
        result = []
        _nodes = tree.xpath(".//argument_list")
        for _node in _nodes:
            var = None
            for child in list(_node):
                if child.tag in ["blank_type", "comment", "string_literal", "number_literal", "null"]:
                    continue
                if child.tag == "identifier":
                    var = child.text.strip()
                elif child.tag == "pointer_expression":
                    _node = child.xpath("./operand/identifier")[0]
                    var = _node.text.strip()
                elif child.tag == "binary_expression":
                    pass
                elif child.tag == "unary_expression":
                    pass
                elif child.tag == "call_expression":
                    pass
                elif child.tag == "cast_expression":
                    pass
                else:
                    raise ValueError(f"Unhandled node: {child.tag}")
                if var and self.is_external_var(tree, var):
                    result += self._gen_sql_data(
                        var,
                        object_id,
                        object_name,
                        "argument_list",
                        "local",
                        fpath,
                        self._get_path(_node),
                    )
        return result

    def record_from_assignment_expression(self, tree, object_id, object_name, fpath):
        _nodes = tree.xpath(".//assignment_expression")
        result = []
        for _node in _nodes:
            if res := self._get_name(_node.xpath("./left_operand/*")[0]):
                if self.is_external_var(tree, res):
                    result += self._gen_sql_data(
                        res,
                        object_id,
                        object_name,
                        "assignment_expression",
                        "local",
                        fpath,
                        self._get_path(_node),
                    )
        return result

    def record_from_condition(self, tree, object_id, object_name, fpath):
        _nodes = tree.xpath(".//if_statement/condition/identifier")
        result = []
        for _node in _nodes:
            name = _node.text.strip()
            if self.is_external_var(tree, name):
                result += self._gen_sql_data(
                    name,
                    object_id,
                    object_name,
                    "condition",
                    "local",
                    fpath,
                    self._get_path(_node),
                )
        return result

    def record_external_vars(self, tree, object_id, object_name, fpath):
        result = []
        result += self.record_from_argument_list(tree, object_id, object_name, fpath)
        result += self.record_from_assignment_expression(tree, object_id, object_name, fpath)
        result += self.record_from_condition(tree, object_id, object_name, fpath)
        return result

    def record_external_calls(self, tree, object_id, object_name, fpath):
        _nodes = tree.xpath(".//call_expression")
        result = []
        for _node in _nodes:
            name = _node.xpath("./identifier")[0].text.strip()
            _xpath = self._get_path(_node)
            result += self._gen_sql_data(
                name,
                object_id,
                object_name,
                "call_expression",
                "local",
                fpath,
                _xpath,
            )
        return result

    def build_referto_table(self, obj_name):
        cursor = self.conn.cursor()
        cursor.execute("SELECT id, location FROM object_table WHERE name=?", (obj_name,))
        result = cursor.fetchall()
        cursor.close()
        data = []
        for res in result:
            fpath, xpath = res[1].split(":")
            xml_file = f"{self.source}/{fpath}"
            _tree = etree.parse(xml_file)
            _node = _tree.xpath(xpath)[0]
            data += self.record_external_calls(_node, res[0], obj_name, fpath)
            data += self.record_external_vars(_node, res[0], obj_name, fpath)
        if data:
            self.insert_referto_table(data)

    def build_referedby_table(self, obj_name):
        pass


def main():
    parser = argparse.ArgumentParser(
        description="Search for files in a project root directory and parse them."
    )
    parser.add_argument("source", help="Source root directory to search in.")
    parser.add_argument("--no-object", action="store_true",
                       help="跳过构建object_table")
    parser.add_argument("--no-referto", action="store_true",
                       help="跳过构建referto_table")
    parser.add_argument("--no-referedby", action="store_true",
                       help="跳过构建referedby_table")
    parser.add_argument("--target", type=str, default="start_kernel",
                       help="指定分析的目标对象名称")
    args = parser.parse_args()

    finder = FileFinder(root_dir=args.source)
    files = finder.find_files()
    db = CodeDB(args.source)

    # step 1: build object_table
    if not args.no_object:
        for file in files:
            rel_path = file.relative_to(FileFinder(root_dir=args.source).root_dir)
            print(rel_path)
            tree = etree.parse(file).getroot()
            db.build_object_table(tree, rel_path)

    # step 2: build referto_table
    if not args.no_referto:
        db.build_referto_table(args.target)

    # step 3: build referedby_table
    if not args.no_referedby:
        db.build_referedby_table(args.target)


if __name__ == "__main__":
    main()
