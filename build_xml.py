import json
import sys
from lxml import etree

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

def json_to_xml(data, root_name='root'):
    """将 JSON 数据转换为 XML 根元素"""
    root = etree.Element(root_name)
    _build_xml_element(root, data)
    return root

def main():
    """主函数，处理命令行参数并执行转换"""
    if len(sys.argv) != 3:
        print("Usage: python json_to_xml.py <input.json> <output.xml>")
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2]

    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except (json.JSONDecodeError, FileNotFoundError) as e:
        print(f"Error reading JSON file: {e}")
        sys.exit(1)

    root = json_to_xml(data)
    tree = etree.ElementTree(root)
    tree.write(
        output_file,
        pretty_print=True,
        encoding='utf-8',
        xml_declaration=True
    )
    print(f"Successfully converted to XML: {output_file}")

if __name__ == '__main__':
    main()