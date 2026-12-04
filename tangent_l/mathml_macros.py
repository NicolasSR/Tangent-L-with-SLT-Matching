import xml.etree.ElementTree as ET

from tangent_l.mathsymbol import MathSymbol, short_pos_dict


def apply_single_macro_in_mathml(macro_id, doc_slt: MathSymbol, doc_mathml_str):
    parser = ET.XMLParser(encoding="utf-8")
    root = ET.fromstring(doc_mathml_str, parser=parser)
    def recursion_over_doc_tree(sub_doc_slt):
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
                else:
                    target_parent_element = root.find(f".//*[@id='{mathml_id}']/..")
                    if target_parent_element is not None:
                        target_element = target_parent_element.find(f".//*[@id='{mathml_id}']")
                        target_parent_element.remove(target_element)

        for pos in short_pos_dict.values():
            doc_child = getattr(sub_doc_slt, pos)
            if isinstance(doc_child, MathSymbol):
                recursion_over_doc_tree(doc_child)

    recursion_over_doc_tree(doc_slt)

    return ET.tostring(root, encoding='unicode')
