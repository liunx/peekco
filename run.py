# Programming Languages Parser
from pl_parser.cparser import CParser
from pl_parser.pyparser import PyParser
from pl_parser.flowchart import xml2_flowchart, show_flowchart
import argparse
from lxml import etree
import json


def _build_xml_element(parent, data):
    """递归构建 XML 元素"""
    if isinstance(data, dict):
        for key, value in data.items():
            child = etree.SubElement(parent, key)
            _build_xml_element(child, value)
    elif isinstance(data, list):
        for item in data:
            _build_xml_element(parent, item)
    else:
        parent.text = str(data)


def build_xml(data, root_name="root"):
    """将 JSON 数据转换为 XML 根元素"""
    root = etree.Element(root_name)
    _build_xml_element(root, data)
    return root


def main():
    parser = argparse.ArgumentParser(
        description="Parse source code and extract AST or structured data. Supports C and Python languages."
    )
    parser.add_argument(
        "-s", "--source", type=str, help="Path to source code file.", required=True
    )
    parser.add_argument(
        "-a",
        "--ast",
        action="store_true",
        help="Print the AST tree structure for debugging",
    )
    parser.add_argument(
        "-p",
        "--parse",
        action="store_true",
        help="Print the Parsed tree structure",
    )
    parser.add_argument(
        "-x", "--xml", action="store_true", help="Output AST as XML format"
    )
    parser.add_argument(
        "-j", "--json", action="store_true", help="Output AST as JSON format"
    )
    parser.add_argument(
        "-f", "--flowchart", action="store_true", help="Output text based flowchart"
    )
    parser.add_argument("-o", "--output", type=str, help="Output file.", required=False)
    parser.add_argument(
        "-l",
        "--lang",
        choices=["c", "py", "xml"],
        default="c",
        help="Choose language parser: 'c' for C language, 'py' for Python, 'xml' for XML.",
    )
    args = parser.parse_args()

    # 读取源代码
    if args.source:
        with open(args.source, "r", encoding="utf-8") as f:
            source_code = f.read()

    # 创建解析器实例并设置源代码
    if args.lang == "py":
        parser_instance = PyParser()
        parser_instance.set_source_code(source_code)
    elif args.lang == "c":
        parser_instance = CParser()
        parser_instance.set_source_code(source_code)
    elif args.lang == "xml":
        parser_instance = etree.parse(args.source)

    # 可选：打印 AST 结构
    if args.ast:
        if args.xml:
            xml_root = parser_instance.generate_xml()
            tree = etree.ElementTree(xml_root)
            tree.write(
                args.output, pretty_print=True, encoding="utf-8", xml_declaration=True
            )
        elif args.json:
            with open(args.output, "w", encoding="utf-8") as f:
                data = parser_instance.generate_ast()
                json.dump(data, f, indent=2, ensure_ascii=False)
        else:
            parser_instance.show_syntax_tree(detailed=True)
        return
    # 可选：打印解析后的结构
    if args.parse:
        data = parser_instance.parse()
        if args.xml:
            xml_root = build_xml(data)
            tree = etree.ElementTree(xml_root)
            tree.write(
                args.output, pretty_print=True, encoding="utf-8", xml_declaration=True
            )
        elif args.json:
            with open(args.output, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        return
    # 可选：生成文本流程图
    if args.flowchart:
        if args.lang != "xml":
            _nodes = parser_instance.parse()
            for _node in _nodes:
                xml_root = build_xml(_node)
                tree = etree.ElementTree(xml_root)
                flowchart = xml2_flowchart(tree.getroot(), is_root=True)
                show_flowchart(flowchart)
        else:
            tree = parser_instance.getroot()
            for child in tree.getchildren():
                flowchart = xml2_flowchart(child, is_root=True)
                show_flowchart(flowchart)


if __name__ == "__main__":
    main()
