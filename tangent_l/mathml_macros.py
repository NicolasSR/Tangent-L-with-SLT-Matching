import xml.etree.ElementTree as ET

from tangent_l.mathsymbol import MathSymbol, short_pos_dict

    
def clean_empty_sub_sup(root):
    # Given a mathml ET tree, check cases where a sub / sup / subsup element is empty (or with empty row elements)

    def _remove_empty_element(elem):
        elem_id = elem.attrib['id']
        parent = root.find(f".//*[@id='{elem_id}']/..")
        if parent is not None:
            parent.remove(elem)

    def _turn_elem_into_macro(elem, macro_text):
        namespace_end = elem.tag.rfind('}')
        elem.tag = elem.tag[:namespace_end+1]+'mi' if namespace_end!=-1 else 'mi'
        tail = elem.tail
        mathml_id = elem.attrib['id']
        elem.clear()
        elem.set('id', mathml_id)
        elem.text = macro_text
        elem.tail = tail

    namespace_end = root.tag.rfind('}')
    namespace = root.tag[:namespace_end+1] if namespace_end!=-1 else ''

    for tag in ['msub', 'msup', 'msubsup']:
        candidate_elements = root.findall(f'.//{namespace+tag}')
        for elem in candidate_elements:
            if len(elem) == 0:
                _remove_empty_element(elem)

            # TODO Deal with possible nested row elements
            possible_macro_text = elem[0].text
            empty_first_row = False
            if elem[0].tag.endswith('row'):
                if len(elem[0]) == 0:
                    empty_first_row = True
                elif len(elem[0]) == 1:
                    possible_macro_text = elem[0][0].text

            no_sub_sup = True
            for sub_elem in elem[1:]:
                if not sub_elem.tag.endswith('row'):
                    no_sub_sup = False
                    break
                if sub_elem.tag.endswith('row') and len(sub_elem) > 0:
                    no_sub_sup = False
                    break

            if empty_first_row and no_sub_sup:
                _remove_empty_element(elem)
            elif "::Macro:" in possible_macro_text and no_sub_sup:
                _turn_elem_into_macro(elem, possible_macro_text)
    
    return root

def apply_single_macro_in_mathml(macro_id, doc_slt: MathSymbol, doc_mathml_str):
    parser = ET.XMLParser(encoding="utf-8")
    root = ET.fromstring(doc_mathml_str, parser=parser)

    def recursion_over_doc_tree(sub_doc_slt, macro_root_elem = None):
        for sub_query_id in sub_doc_slt.equivalence_ids_list:
            if sub_query_id.startswith(macro_id):
                if len(sub_doc_slt.mathml)!=1:
                    print(f"MathSymbol sub_doc_slt has no or multiple elements in its .mathml list. SLT: {doc_slt.tostring()}")
                    return None
                mathml_id = sub_doc_slt.mathml[0].attrib.get('id', None)
                if mathml_id is None:
                    print(f"No ID for first mathml element in: {ET.fromstring(sub_doc_slt.mathml[0])}")
                    return None
                level_in_query_slt = sub_query_id.split('.')[2]
                if level_in_query_slt=='0':
                    target_element = root.find(f".//*[@id='{mathml_id}']")
                    namespace_end = target_element.tag.rfind('}')
                    target_element.tag = target_element.tag[:namespace_end+1]+'mi' if namespace_end!=-1 else 'mi'
                    tail = target_element.tail
                    target_element.clear()
                    target_element.set('id', mathml_id)
                    target_element.text = f"::Macro:{macro_id}::"
                    target_element.tail = tail
                    macro_root_elem = target_element
                else:
                    target_parent_element = root.find(f".//*[@id='{mathml_id}']/..")
                    if target_parent_element is not None:
                        target_element = target_parent_element.find(f".//*[@id='{mathml_id}']")
                        target_parent_element.remove(target_element)
                        orig_id = macro_root_elem.attrib['id']
                        macro_root_elem.set('id', orig_id+'-'+mathml_id)

        for pos in short_pos_dict.values():
            doc_child = getattr(sub_doc_slt, pos)
            if isinstance(doc_child, MathSymbol):
                recursion_over_doc_tree(doc_child, macro_root_elem)

    recursion_over_doc_tree(doc_slt)
    root = clean_empty_sub_sup(root)

    return ET.tostring(root, encoding='unicode')


def apply_all_macros_in_mathml(doc_slt: MathSymbol, doc_mathml_str, macros_to_ignore=None):
    parser = ET.XMLParser(encoding="utf-8")
    root = ET.fromstring(doc_mathml_str, parser=parser)
    conflicted_macro_ids = set()
    macro_roots_dict = dict()
    def recursion_over_doc_tree(sub_doc_slt):
        for sub_query_id in sub_doc_slt.equivalence_ids_list:
            macro_id = '.'.join(sub_query_id.split('.')[:2])
            if macros_to_ignore is None or not macro_id in macros_to_ignore:
                if len(sub_doc_slt.mathml)!=1:
                    print(f"MathSymbol sub_doc_slt has no or multiple elements in its .mathml list. SLT: {doc_slt.tostring()}")
                    return None
                mathml_id = sub_doc_slt.mathml[0].attrib.get('id', None)
                if mathml_id is None:
                    print(f"No ID for first mathml element in: {ET.fromstring(sub_doc_slt.mathml[0])}")
                    return None
                level_in_query_slt = sub_query_id.split('.')[2]
                if level_in_query_slt=='0':
                    target_element = root.find(f".//*[@id='{mathml_id}']")
                    if target_element is None:
                        conflicted_macro_ids.add(macro_id)
                        print(f"Macro ID {macro_id} ignored as there was no mathml ID {mathml_id} in the mathml document.")
                        continue
                    namespace_end = target_element.tag.rfind('}')
                    target_element.tag = target_element.tag[:namespace_end+1]+'mi' if namespace_end!=-1 else 'mi'
                    tail = target_element.tail
                    target_element.clear()
                    target_element.set('id', mathml_id)
                    target_element.text = f"::Macro:{macro_id}::"
                    target_element.tail = tail
                    macro_roots_dict[macro_id] = target_element
                else:
                    target_parent_element = root.find(f".//*[@id='{mathml_id}']/..")
                    if target_parent_element is not None:
                        target_element = target_parent_element.find(f".//*[@id='{mathml_id}']")
                        target_parent_element.remove(target_element)
                        orig_id = macro_roots_dict[macro_id].attrib['id']
                        macro_roots_dict[macro_id].set('id', orig_id+'-'+mathml_id)

        for pos in short_pos_dict.values():
            doc_child = getattr(sub_doc_slt, pos)
            if isinstance(doc_child, MathSymbol):
                recursion_over_doc_tree(doc_child)

    recursion_over_doc_tree(doc_slt)
    root = clean_empty_sub_sup(root)

    return ET.tostring(root, encoding='unicode'), conflicted_macro_ids