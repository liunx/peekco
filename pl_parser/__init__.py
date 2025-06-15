from lxml import etree


def _build_xml_element(parent, data):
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
    root = etree.Element(root_name)
    _build_xml_element(root, data)
    return root
