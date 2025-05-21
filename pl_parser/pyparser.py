from tree_sitter import Language
from lxml import etree as ET
import json
from .base import BaseParser


class PyParser(BaseParser):
    def __init__(self):
        import tree_sitter_python

        lang = Language(tree_sitter_python.language())
        super().__init__(lang)
