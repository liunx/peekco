from find import FileFinder
import argparse
from lxml import etree
from copy import deepcopy
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
import threading


def find_matching_files(source, ext=None, exclude=None):
    """查找符合条件的文件"""
    if ext is None:
        ext = []
    if exclude is None:
        exclude = []
    finder = FileFinder(root_dir=source, extensions=ext, excludes=exclude)
    return finder.find_files(output_all=not ext)


def parse_files_to_xml_map(files, source):
    """解析文件并构建 XML 映射"""
    xml_map = {}
    for file in files:
        rel_path = file.relative_to(FileFinder(root_dir=source).root_dir)
        tree = etree.parse(file).getroot()
        xml_map[rel_path] = tree
    return xml_map


class CodeParser:
    def __init__(self, xml_map):
        self.xml_map = xml_map
        self.tree_root = etree.Element("root")
        self.handlers = {
            "declaration": self.default,
            "init_declarator": self.default,
            "assignment_expression": self.default,
            "cast_expression": self.default,
            "for_statement": self.default,
        }
        self.lock = threading.Lock()  # 添加线程锁

    def find_function(self, name):
        """查找指定名称的函数"""
        result = {}
        for k, v in self.xml_map.items():
            _path = k.with_suffix("").as_posix()
            for child in v.iter("function_definition"):
                if child.xpath(f".//function_name[text()='{name}']"):
                    if _path not in result:
                        result[_path] = []
                    result[_path].append(child)
        return result

    def get_path(self, name):
        for k, v in self.xml_map.items():
            for child in v.iter("function_definition"):
                if child.xpath(f".//function_name[text()='{name}']"):
                    return k.with_suffix("").as_posix()
        return None

    def default(self, node):
        """默认处理"""
        node.set("mark", "true")

    def mark_call(self, node):
        """标记函数调用"""
        node.set("mark", "true")
        for _node in node.iterancestors():
            if handler := self.handlers.get(_node.tag):
                handler(_node)

    def find_callees(self, node, level):
        """查找函数调用的被调用者"""
        result = []
        # call_expressions
        for child in node.iter("call_expression"):
            if res := child.xpath("./identifier"):
                _name = res[0].text.strip()
                self.mark_call(child)
                self.build_callgraph(child, _name, level-1)
        return result

    def build_callgraph(self, parent, name, level=0, max_threads=None):
        """优化后的多线程递归调用图构建"""
        if level < 0:
            return
        # 使用单个线程池执行所有任务
        with ThreadPoolExecutor(max_workers=max_threads) as executor:
            # 使用队列管理待处理任务
            task_queue = [(parent, name, level)]
            futures = []
            while task_queue or futures:
                # 提交新任务
                while task_queue:
                    current_parent, current_name, current_level = task_queue.pop()
                    res = self.find_function(current_name)
                    for k, v in res.items():
                        for node in v:
                            futures.append(
                                executor.submit(
                                    self._process_node_recursive,
                                    current_parent,
                                    node,
                                    k,
                                    current_level,
                                    task_queue,
                                )
                            )
                # 处理已完成的任务
                if futures:
                    done, pending = wait(futures, return_when=FIRST_COMPLETED)
                    # 将pending转换回列表
                    futures = list(pending)
                    # 检查是否有异常
                    for future in done:
                        future.result()

    def _process_node_recursive(self, parent, node, path, level, task_queue):
        """处理节点并添加后续任务到队列"""
        _node = deepcopy(node)
        _node.set("path", path)

        with self.lock:
            parent.append(_node)

        # 收集下一级任务
        for child in _node.iter("call_expression"):
            if res := child.xpath("./identifier"):
                _name = res[0].text.strip()
                self.mark_call(child)
                if level > 1:  # 还有递归深度
                    task_queue.append((child, _name, level-1))

    def save_result(self, filename="tree_root.xml"):
        """保存结果树到文件"""
        tree = etree.ElementTree(self.tree_root)
        tree.write(filename, pretty_print=False)


def main():
    parser = argparse.ArgumentParser(
        description="Search for files in a project root directory and parse them."
    )
    parser.add_argument("source", help="Source root directory to search in.")
    parser.add_argument(
        "--ext",
        action="append",
        default=[],
        help="File extension to filter (e.g., .py, .txt). Use this option multiple times for multiple extensions.",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="Directory to exclude from search (relative to the source directory).",
    )
    parser.add_argument(
        "--level",
        type=int,
        default=3,
        help="Define the nested depth for call graph generation. Default is 3.",
    )
    parser.add_argument(
        "--func",
        type=str,
        default="main",
        help="Function name for build callgraph.",
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=None,
        help="Maximum number of threads to use. Default is None (use system default).",
    )
    args = parser.parse_args()

    # 文件相关处理
    files = find_matching_files(args.source, args.ext, args.exclude)
    xml_map = parse_files_to_xml_map(files, args.source)

    code_parser = CodeParser(xml_map)
    tree_root = code_parser.tree_root
    code_parser.build_callgraph(tree_root, args.func, args.level, args.threads)
    code_parser.save_result()


if __name__ == "__main__":
    main()
