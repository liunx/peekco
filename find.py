import os
import argparse
from lxml import etree
from pathlib import Path
from pl_parser import build_xml
from pl_parser.cparser import CParser
from pl_parser.flowchart import xml2_flowchart


class FileFinder:
    def __init__(self, root_dir, extensions=None, excludes=None):
        """
        初始化文件查找器

        :param root_dir: 项目根目录（绝对路径）
        :param extensions: 要搜索的文件扩展名列表（如 ['.py', '.txt']）
        :param excludes: 要排除的相对路径列表（如 ['logs', 'temp']）
        """
        self.root_dir = Path(root_dir).resolve()
        self.extensions = extensions or []
        self.excludes = excludes or []

        # 验证根目录是否存在
        if not self.root_dir.exists():
            raise FileNotFoundError(f"Root directory '{root_dir}' does not exist.")
        if not self.root_dir.is_dir():
            raise NotADirectoryError(f"'{root_dir}' is not a directory.")

        # 转换排除路径为绝对路径
        self._exclude_paths = self._resolve_exclude_paths()

    def _resolve_exclude_paths(self):
        """将相对路径转换为绝对路径，并验证是否在根目录下"""
        exclude_paths = []
        exclude_files = []

        for p in self.excludes:
            try:
                exclude_abs = (self.root_dir / p).resolve()
                if not exclude_abs.is_relative_to(self.root_dir):
                    print(f"[WARNING] Exclusion path '{p}' is outside the root directory. Skipping.")
                    continue

                if exclude_abs.is_file():
                    exclude_files.append(exclude_abs.as_posix())
                else:
                    exclude_paths.append(exclude_abs.as_posix())

            except Exception as e:
                print(f"[WARNING] Invalid exclusion path '{p}'. Skipping: {e}")

        return exclude_paths, exclude_files

    def find_files(self, output_all=True):
        """
        执行文件查找

        :param output_all: 是否输出所有文件（忽略扩展名过滤）
        :return: 符合条件的文件路径列表
        """
        matched_files = []
        exclude_paths, exclude_files = self._resolve_exclude_paths()

        for dirpath, dirnames, filenames in os.walk(self.root_dir.as_posix()):
            dirpath_obj = Path(dirpath)
            dirpath_abs = dirpath_obj.as_posix()

            # 如果当前目录在排除路径中，跳过该目录及其子目录
            if dirpath_abs in exclude_paths:
                dirnames[:] = []  # 清空待遍历的子目录列表
                continue

            # 检查当前目录是否在排除路径的父目录下
            for exclude in exclude_paths:
                if dirpath_abs.startswith(exclude):
                    dirnames[:] = []  # 跳过该目录及其子目录
                    break
            else:
                # 遍历文件
                for filename in filenames:
                    file_path = Path(dirpath) / filename
                    if file_path.as_posix() in exclude_files:
                        continue

                    if output_all:
                        matched_files.append(file_path)
                    else:
                        if file_path.suffix.lower() in [ext.lower() for ext in self.extensions]:
                            matched_files.append(file_path)
        return matched_files


def main():
    parser = argparse.ArgumentParser(
        description="Search for files in a project root directory and parse them."
    )
    parser.add_argument("source", help="Source root directory to search in.")
    parser.add_argument("target", help="Target root directory to save parsed files.")
    parser.add_argument(
        "--ext",
        action="append",
        default=[],
        help="File extension to filter (e.g., .py, .txt). Use this option multiple times for multiple extensions.",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="Directory to exclude from search (relative to the source directory).",
    )
    group.add_argument(
        "--include",
        action="append",
        default=[],
        help="Directory to include in search (relative to the source directory). Only these directories will be searched.",
    )
    # 添加覆盖选项
    parser.add_argument(
        "--no-overwrite",
        action="store_false",
        dest="overwrite",
        default=True,
        help="Do not overwrite existing output files.",
    )
    args = parser.parse_args()

    # 验证不能同时使用include和exclude
    if args.include and args.exclude:
        parser.error("--include and --exclude cannot be used together")

    # 创建目标目录
    target_root = Path(args.target).resolve()
    target_root.mkdir(parents=True, exist_ok=True)

    finder = FileFinder(
        root_dir=args.source,
        extensions=args.ext,
        excludes=args.exclude if not args.include else []
    )
    files = finder.find_files(output_all=not args.ext)

    # 如果有include参数，过滤文件列表
    if args.include:
        include_paths = []
        include_files = []
        for p in args.include:
            include_abs = Path(finder.root_dir / p).resolve()
            if include_abs.is_file():
                include_files.append(include_abs.as_posix())
            else:
                include_paths.append(include_abs.as_posix())

        files = [f for f in files if any(str(f).startswith(p) for p in include_paths) or f.as_posix() in include_files]

    for file in files:
        rel_path = file.relative_to(finder.root_dir)
        print(rel_path)

        # 创建目标文件路径
        target_file = target_root / rel_path
        target_file.parent.mkdir(parents=True, exist_ok=True)

        # 检查文件是否已存在且不覆盖
        xml_file = Path(f"{target_file}.xml")
        if not args.overwrite and xml_file.exists():
            continue

        with open(file, "r", encoding="utf-8") as f:
            source_code = f.read()
            parser_instance = CParser()
            parser_instance.set_source_code(source_code)

            # 保存解析结果到目标文件
            try:
                data = parser_instance.parse()
            except Exception as e:
                import traceback
                print(f"[ERROR] Parsing failed for file: {file}")
                print("[ERROR] Stack trace:")
                traceback.print_exc()  # 打印完整的调用堆栈
                parser_instance.show_syntax_tree(detailed=True, error_only=True)
                break
            xml_root = build_xml(data)
            tree = etree.ElementTree(xml_root)
            flowchart = xml2_flowchart(tree.getroot(), is_root=True)
            tree.write(
                f"{xml_file}",
                pretty_print=True, 
                encoding="utf-8", 
                xml_declaration=True
            )


if __name__ == "__main__":
    main()
