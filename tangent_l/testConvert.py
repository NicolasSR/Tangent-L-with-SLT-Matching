'''
Name: Dallas Fraser
Email: d6fraser@uwaterloo.ca
Date: 2017-08-25
Project: Tangent
Purpose: To test the convert of mathml to Tangent Tuples
'''
import unittest
import os
import xml.etree.ElementTree as ET

WINDOWS = "nt"
TESTFILES_DIR = "tangent_l/testFiles"

from tangent_l.convert import (
    convert_math_expression,
    get_slt_from_mathml,
    check_node,
    check_wildcard,
    determine_node,
    expand_nodes_with_location,
    expand_node_with_wildcards,
    EDGE_PAIR_NODE, COMPOUND_NODE, 
    EOL_NODE, TERMINAL_NODE, SYMBOL_PAIR_NODE,
    WILDCARD_MOCK, START_TAG, END_TAG,
    PAYLOAD_DELIMITER as P_D
    )
from tangent_l.mathsymbol import MathSymbol
from tangent_l.matching import (
    match_pattern_in_slt,
    get_path_to_match,
    get_submathsymbol_by_path,
    segment_doc_slt_with_query_slts_list
    )
from tangent_l.math_extractor import MathExtractor
from tangent_l.mathml_macros import apply_single_macro_in_mathml, apply_all_macros_in_mathml, clean_empty_sub_sup

class TestBase(unittest.TestCase):
    def loadFile(self, math_file):
        if os.name == WINDOWS:
            with open(math_file, encoding="utf8") as f:
                lines = []
                for line in f:
                    lines.append(line)
        else:
            with open(math_file) as f:
                lines = []
                for line in f:
                    lines.append(line)
        return " ".join(lines)

    def log(self, out):
        if self.debug:
            print(out)


class TestSpecial(TestBase):
    def setUp(self):
        self.debug = True
        self.mathml = """
<m:math>
  <m:semantics xml:id="m1.1a">
    <m:apply xml:id="m1.1.4" xref="m1.1.4.pmml">
      <m:plus xml:id="m1.1.2" xref="m1.1.2.pmml"/>
      <m:ci xml:id="m1.1.1" xref="m1.1.1.pmml">x</m:ci>
      <mws:qvar xmlns:mws="http://search.mathweb.org/ns" name="y"/>
    </m:apply>
    <m:annotation-xml encoding="MathML-Presentation" xml:id="m1.1b">
      <m:mrow xml:id="m1.1.4.pmml" xref="m1.1.4">
        <m:mi xml:id="m1.1.1.pmml" xref="m1.1.1">x</m:mi>
        <m:mo xml:id="m1.1.2.pmml" xref="m1.1.2">+</m:mo>
        <mws:qvar xmlns:mws="http://search.mathweb.org/ns" name="y"/>
      </m:mrow>
    </m:annotation-xml>
    <m:annotation encoding="application/x-tex" xml:id="m1.1c">
        x+\qvar@construct{y}
    </m:annotation>
  </m:semantics>
</m:math>
                      """

    def testConvert(self):
        results = convert_math_expression(self.mathml,
                                          terminal_symbols=True,
                                          compound_symbols=True,
                                          expand_location=True,
                                          unbounded=True,
                                          synonyms=True)
        expect = [START_TAG,
                  """#('v!x','+','n','-')""" + P_D + """-:4#""",
                  """#('v!x','+','n')""" + P_D + """-:4#""",
                  """#('*','+','n','-')""" + P_D + """-:4#""",
                  """#('*','+','n')""" + P_D + """-:4#""",
                  """#('v!x','*','n','-')""" + P_D + """-:4#""",
                  """#('v!x','*','n')""" + P_D + """-:4#""",
                  """#('+','*','n','n')""" + P_D + """n:4#""",
                  """#('+','*','n')""" + P_D + """n:4#""",
                  END_TAG]
        self.assertEqual(" ".join(expect), results)


class TestSymbolPairs(TestBase):
    def setUp(self):
        self.debug = True
        self.file = os.path.join(os.getcwd(), TESTFILES_DIR, "test_wildcard.xml")
        self.mathml = self.loadFile(self.file)

    def tearDown(self):
        pass

    def testConvert(self):
        results = convert_math_expression(self.mathml, symbol_pairs=False)
        expect = [START_TAG,
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)

    def testConvertNotFalse(self):
        results = convert_math_expression(self.mathml,
                                          symbol_pairs=False,
                                          eol=True)
        expect = [START_TAG,
                  """#('*','!0','n')""" + P_D + """b:1#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)

    def testConvertEdgePairs(self):
        file = os.path.join(os.getcwd(),TESTFILES_DIR, "test_edge_pair.xml")
        mathml = self.loadFile(file)
        results = convert_math_expression(mathml,
                                          symbol_pairs=False,
                                          edge_pairs=True)
        expect = [START_TAG,
                  """#('n','a','v!k')""" + P_D + """nnnnn:8#""",
                  """#('n','n','/')""" + P_D + """nnnn:8#""",
                  """#('n','n','n!2')""" + P_D + """nnn:8#""",
                  """#('n','a','n!2')""" + P_D + """nnn:8#""",
                  """#('n','n','gt')""" + P_D + """nn:8#""",
                  """#('w','n','n!2')""" + P_D + """nw:8#""",
                  """#('w','e','n!2')""" + P_D + """nw:8#""",
                  """#('n','n','m!()1x2')""" + P_D + """n:8#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)


class TestExpandLocation(TestBase):
    def setUp(self):
        self.debug = True
        self.file = os.path.join(os.getcwd(),TESTFILES_DIR, "test_wildcard.xml")
        self.mathml = self.loadFile(self.file)

    def tearDown(self):
        pass

    def testExpandLocation(self):
        file = os.path.join(os.getcwd(),TESTFILES_DIR, "test_edge_pair.xml")
        mathml = self.loadFile(file)
        results = convert_math_expression(mathml,
                                          expand_location=True)
        expect = [START_TAG,
                  """#('v!w','m!()1x2','n','-')""" + P_D + """-:10#""",
                  """#('v!w','m!()1x2','n')""" + P_D + """-:10#""",
                  """#('m!()1x2','gt','n','n')""" + P_D + """n:10#""",
                  """#('m!()1x2','gt','n')""" + P_D + """n:10#""",
                  """#('gt','n!2','n','nn')""" + P_D + """nn:10#""",
                  """#('gt','n!2','n')""" + P_D + """nn:10#""",
                  """#('n!2','/','n','nnn')""" + P_D + """nnn:10#""",
                  """#('n!2','/','n')""" + P_D + """nnn:10#""",
                  """#('/','v!k','n','nnnn')""" + P_D + """nnnn:10#""",
                  """#('/','v!k','n')""" + P_D + """nnnn:10#""",
                  """#('v!k','v!ε','a','nnnnn')""" + P_D + """nnnnn:10#""",
                  """#('v!k','v!ε','a')""" + P_D + """nnnnn:10#""",
                  """#('n!2','v!k','a','nnn')""" + P_D + """nnn:10#""",
                  """#('n!2','v!k','a')""" + P_D + """nnn:10#""",
                  """#('m!()1x2','n!2','w','n')""" + P_D + """n:10#""",
                  """#('m!()1x2','n!2','w')""" + P_D + """n:10#""",
                  """#('n!2','comma','n','nw')""" + P_D + """nw:10#""",
                  """#('n!2','comma','n')""" + P_D + """nw:10#""",
                  """#('n!2','v!k','e','nw')""" + P_D + """nw:10#""",
                  """#('n!2','v!k','e')""" + P_D + """nw:10#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)

    def testExpandLocation2(self):
        nodes_list = [('m!()1x1', '?w', 'n', "-")]
        result = expand_nodes_with_location(nodes_list, 6)
        self.assertEqual(len(result), 2)
        expect = [(('m!()1x1', '?w', 'n', '-'), '-:6'),
                  (('m!()1x1', '?w', 'n'), '-:6')]
        self.assertEqual(result, expect)


class TestDifferentWildcardReplacements(TestBase):
    def setUp(self):
        self.debug = True
        self.file = os.path.join(os.getcwd(),TESTFILES_DIR, "test_wildcard.xml")
        self.mathml = self.loadFile(self.file)

    def tearDown(self):
        pass

    def testConvertEOL(self):
        results = convert_math_expression(self.mathml, eol=True)
        expect = [START_TAG,
                  """#('v!t','*','b')""" + P_D + """-:2#""",
                  """#('*','!0','n')""" + P_D + """b:2#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)

    def testConvertAll(self):
        results = convert_math_expression(self.mathml,
                                          terminal_symbols=True,
                                          compound_symbols=True,
                                          edge_pairs=True)
        expect = [START_TAG,
                  """#('v!t','*','b')""" + P_D + """-:2#""",
                  """#('*','!0')""" + P_D + """b:2#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)


class TestDetermineNode(TestBase):
    def setUp(self):
        self.debug = True

    def tearDown(self):
        pass

    def testDetermineNode(self):
        self.assertEqual(determine_node(('m!()1x1', '?w', 'n', "-")),
                         SYMBOL_PAIR_NODE)
        self.assertEqual(determine_node(('m!()1x1', '?w', "-")),
                         SYMBOL_PAIR_NODE)
        self.assertEqual(determine_node(('n!0', '!0', "-")),
                         TERMINAL_NODE)
        self.assertEqual(determine_node(('n!0', '!0', "n", "-")),
                         EOL_NODE)
        self.assertEqual(determine_node(('v!α', "['n', 'b']", "-")),
                         COMPOUND_NODE)
        self.assertEqual(determine_node(('n', 'b', 'v!y', "-")),
                         EDGE_PAIR_NODE)
        self.assertEqual(determine_node(('n', 'n', 'v!y', "-")),
                         EDGE_PAIR_NODE)


class TestSynonym(TestBase):
    def setUp(self):
        self.debug = True
        self.file = os.path.join(os.getcwd(),TESTFILES_DIR, "test_1.xml")
        self.mathml = self.loadFile(self.file)
        self.file2 = os.path.join(os.getcwd(),TESTFILES_DIR, "test_2.xml")
        self.mathml2 = self.loadFile(self.file2)

    def tearDown(self):
        pass

    def testExpandNodeWithWildcards(self):
        # symbol pair with wildcard
        expect = [('m!()1x1', '?w', 'n')]
        result = expand_node_with_wildcards(('m!()1x1', '?w', 'n'))
        self.log(result)
        self.assertEqual(result, expect)
        # normal symbol pair
        expect = [('m!()1x1', 'n!1', 'n', "-"),
                  (WILDCARD_MOCK, 'n!1', 'n', "-"),
                  ('m!()1x1', WILDCARD_MOCK, 'n', "-"),
                  ]
        result = expand_node_with_wildcards(('m!()1x1', 'n!1', 'n', "-"))
        self.log(result)
        self.assertEqual(result, expect)
        # terminal symbol
        result = expand_node_with_wildcards(('n!0', '!0', "-"))
        self.log(result)
        expect = [('n!0', '!0', "-")]
        self.assertEqual(result, expect)
        # eol symbol
        result = expand_node_with_wildcards(('n!0', '!0', "n", "-"))
        expect = [('n!0', '!0', "n", "-")]
        self.log(result)
        self.assertEqual(result, expect)
        # compound symbol
        expect = [('v!α', "['n', 'b']", "-"),
                  (WILDCARD_MOCK, "['n', 'b']", "-")]
        result = expand_node_with_wildcards(('v!α', "['n', 'b']", "-"))
        self.log(result)
        self.assertEqual(result, expect)

    def testConvertWithSynonyms(self):
        results = convert_math_expression(self.mathml,
                                          compound_symbols=True,
                                          edge_pairs=True,
                                          terminal_symbols=True,
                                          eol=True,
                                          synonyms=True)
        expect = [START_TAG,
                  """#('*',"['n','b']")""" + P_D + """-:9#""",
                  """#('*','=','n')""" + P_D + """-:9#""",
                  """#('=','n!1','n')""" + P_D + """n:9#""",
                  """#('*','n!1','n')""" + P_D + """n:9#""",
                  """#('=','*','n')""" + P_D + """n:9#""",
                  """#('n!1','!0')""" + P_D + """nn:9#""",
                  """#('n','n','=')""" + P_D + """n:9#""",
                  """#('n','n','*')""" + P_D + """n:9#""",
                  """#('b','n','*')""" + P_D + """b:9#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)
        # test the other file
        results = convert_math_expression(self.mathml2,
                                          compound_symbols=True,
                                          edge_pairs=True,
                                          terminal_symbols=True,
                                          eol=True,
                                          synonyms=True)
        expect = [START_TAG,
                  """#('v!α',"['n','b']")""" + P_D + """-:36#""",
                  """#('*',"['n','b']")""" + P_D + """-:36#""",
                  """#('v!α','m!()1x1','n')""" + P_D + """-:36#""",
                  """#('*','m!()1x1','n')""" + P_D + """-:36#""",
                  """#('v!α','*','n')""" + P_D + """-:36#""",
                  """#('m!()1x1',"['n','w']")""" + P_D + """n:36#""",
                  """#('*',"['n','w']")""" + P_D + """n:36#""",
                  """#('m!()1x1','=','n')""" + P_D + """n:36#""",
                  """#('*','=','n')""" + P_D + """n:36#""",
                  """#('m!()1x1','*','n')""" + P_D + """n:36#""",
                  """#('=','v!y','n')""" + P_D + """nn:36#""",
                  """#('*','v!y','n')""" + P_D + """nn:36#""",
                  """#('=','*','n')""" + P_D + """nn:36#""",
                  """#('v!y','n!0','b')""" + P_D + """nnn:36#""",
                  """#('*','n!0','b')""" + P_D + """nnn:36#""",
                  """#('v!y','*','b')""" + P_D + """nnn:36#""",
                  """#('n!0','!0')""" + P_D + """nnnb:36#""",
                  """#('n','b','v!y')""" + P_D + """nnn:36#""",
                  """#('n','b','*')""" + P_D + """nnn:36#""",
                  """#('n','n','=')""" + P_D + """nn:36#""",
                  """#('n','n','*')""" + P_D + """nn:36#""",
                  """#('m!()1x1','v!x','w')""" + P_D + """n:36#""",
                  """#('*','v!x','w')""" + P_D + """n:36#""",
                  """#('m!()1x1','*','w')""" + P_D + """n:36#""",
                  """#('v!x','n!0','b')""" + P_D + """nw:36#""",
                  """#('*','n!0','b')""" + P_D + """nw:36#""",
                  """#('v!x','*','b')""" + P_D + """nw:36#""",
                  """#('n!0','!0')""" + P_D + """nwb:36#""",
                  """#('w','b','v!x')""" + P_D + """nw:36#""",
                  """#('w','b','*')""" + P_D + """nw:36#""",
                  """#('n','n','m!()1x1')""" + P_D + """n:36#""",
                  """#('n','n','*')""" + P_D + """n:36#""",
                  """#('v!α','n!0','b')""" + P_D + """-:36#""",
                  """#('*','n!0','b')""" + P_D + """-:36#""",
                  """#('v!α','*','b')""" + P_D + """-:36#""",
                  """#('n!0','!0')""" + P_D + """b:36#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)


class TestWildcardReductionAndCheck(TestBase):
    def setUp(self):
        self.debug = True

    def tearDown(self):
        pass

    def testCheckNode(self):
        valid_nodes = [('?w', 'm!()1x1', 'n', '-'),
                       ('m!()1x1', '?w', 'n', '-'),
                       ('=', 'v!y', 'n', '-'),
                       ('v!y', 'n!0', 'b', '-'),
                       ('m!()1x1', 'v!x', 'w', '-'),
                       ('v!x', 'n!0', 'b', '-'),
                       ('v!Î±', 'n!0', 'b', '-'),
                       ('v!Î±', "['n','b']", '-'),
                       ('m!()1x1', "['n','w']", '-'),
                       ('n!0', '!0', '-'),
                       ('n', 'b', '?w', '-'),
                       ('n', 'n', '=', '-'),
                       ('w', 'b', 'v!x', '-'),
                       ('n', 'n', 'm!()1x1', '-'),
                       ('n', 'w', 'm!()1x1', '-')]
        invalid_nodes = [('?v', '!0', '-'),
                         ('?w', '?w', 'b', '-'),
                         ("?w", "?w", "b", "nn", '-'),
                         ("?w", "!0", "n", '-')]
        for node in valid_nodes:
            self.assertEqual(check_node(node), True)
        for node in invalid_nodes:
            self.assertEqual(check_node(node), False)

    def testCheckWildcard(self):
        self.assertEqual(check_wildcard("?v"), True)
        self.assertEqual(check_wildcard("n!6"), False)
        self.assertEqual(check_wildcard("v!x"), False)


class TestTerminalQuery(TestBase):
    def setUp(self):
        self.debug = True
        self.f1 = os.path.join(os.getcwd(),
                              TESTFILES_DIR,
                               "test_terminal_small_1.xml")
        self.f2 = os.path.join(os.getcwd(),
                              TESTFILES_DIR,
                               "test_terminal_small_2.xml")

    def testF1(self):
        self.mathml = self.loadFile(self.f1)
        results = convert_math_expression(self.mathml, terminal_symbols=True)
        self.log(results)
        expect = [START_TAG,
                  """#('v!𝖿𝗏','!0')""" + P_D + """-:1#""",
                  END_TAG]
        self.assertEqual(results, " ".join(expect))

    def testF2(self):
        self.mathml = self.loadFile(self.f2)
        results = convert_math_expression(self.mathml, terminal_symbols=True)
        self.log(results)
        expect = [START_TAG,
                  """#('v!𝒔','!0')""" + P_D + """-:1#""",
                  END_TAG]
        self.assertEqual(results, " ".join(expect))


class TestArxivQuery(TestBase):
    def setUp(self):
        self.debug = True
        self.file = os.path.join(os.getcwd(),TESTFILES_DIR, "test_1.xml")
        self.mathml = self.loadFile(self.file)

    def tearDown(self):
        pass

    def testBase(self):
        results = convert_math_expression(self.mathml)
        expect = [START_TAG,
                  """#('*','=','n')""" + P_D + """-:2#""",
                  """#('=','n!1','n')""" + P_D + """n:2#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)

    def testWindowSize(self):
        results = convert_math_expression(self.mathml, window_size=2)
        expect = [START_TAG,
                  """#('*','=','n')""" + P_D + """-:3#""",
                  """#('*','n!1','nn')""" + P_D + """-:3#""",
                  """#('=','n!1','n')""" + P_D + """n:3#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)

    def testEOL(self):
        # height too big
        results = convert_math_expression(self.mathml, eol=True)
        expect = [START_TAG,
                  """#('*','=','n')""" + P_D + """-:2#""",
                  """#('=','n!1','n')""" + P_D + """n:2#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)

    def testCompoundSymbols(self):
        results = convert_math_expression(self.mathml, compound_symbols=True)
        expect = [START_TAG,
                  """#('*',"['n','b']")""" + P_D + """-:3#""",
                  """#('*','=','n')""" + P_D + """-:3#""",
                  """#('=','n!1','n')""" + P_D + """n:3#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)

    def testTerminalSymbols(self):
        results = convert_math_expression(self.mathml, terminal_symbols=True)
        expect = [START_TAG,
                  """#('*','=','n')""" + P_D + """-:3#""",
                  """#('=','n!1','n')""" + P_D + """n:3#""",
                  """#('n!1','!0')""" + P_D + """nn:3#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)

    def testEdgePairs(self):
        results = convert_math_expression(self.mathml, edge_pairs=True)
        expect = [START_TAG,
                  """#('*','=','n')""" + P_D + """-:4#""",
                  """#('=','n!1','n')""" + P_D + """n:4#""",
                  """#('n','n','=')""" + P_D + """n:4#""",
                  """#('b','n','*')""" + P_D + """b:4#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)

    def testUnbounded(self):
        results = convert_math_expression(self.mathml, unbounded=True)
        expect = [START_TAG,
                  """#('*','=','n')""" + P_D + """-:2#""",
                  """#('=','n!1','n')""" + P_D + """n:2#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)

    def testLocation(self):
        results = convert_math_expression(self.mathml, location=True)
        expect = [START_TAG,
                  """#('*','=','n','-')""" + P_D + """-:2#""",
                  """#('=','n!1','n','n')""" + P_D + """n:2#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)


class TestRandomEquation(TestBase):
    def setUp(self):
        self.debug = True
        self.file = os.path.join(os.getcwd(),TESTFILES_DIR, "test_2.xml")
        self.mathml = self.loadFile(self.file)

    def tearDown(self):
        pass

    def testBase(self):
        results = convert_math_expression(self.mathml)
        expect = [START_TAG,
                  """#('v!α','m!()1x1','n')""" + P_D + """-:7#""",
                  """#('m!()1x1','=','n')""" + P_D + """n:7#""",
                  """#('=','v!y','n')""" + P_D + """nn:7#""",
                  """#('v!y','n!0','b')""" + P_D + """nnn:7#""",
                  """#('m!()1x1','v!x','w')""" + P_D + """n:7#""",
                  """#('v!x','n!0','b')""" + P_D + """nw:7#""",
                  """#('v!α','n!0','b')""" + P_D + """-:7#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)

    def testWindowSize(self):
        results = convert_math_expression(self.mathml, window_size=2)
        expect = [START_TAG,
                  """#('v!α','m!()1x1','n')""" + P_D + """-:12#""",
                  """#('v!α','v!x','nw')""" + P_D + """-:12#""",
                  """#('v!α','=','nn')""" + P_D + """-:12#""",
                  """#('m!()1x1','=','n')""" + P_D + """n:12#""",
                  """#('m!()1x1','v!y','nn')""" + P_D + """n:12#""",
                  """#('=','v!y','n')""" + P_D + """nn:12#""",
                  """#('=','n!0','nb')""" + P_D + """nn:12#""",
                  """#('v!y','n!0','b')""" + P_D + """nnn:12#""",
                  """#('m!()1x1','v!x','w')""" + P_D + """n:12#""",
                  """#('m!()1x1','n!0','wb')""" + P_D + """n:12#""",
                  """#('v!x','n!0','b')""" + P_D + """nw:12#""",
                  """#('v!α','n!0','b')""" + P_D + """-:12#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)

    def testEOL(self):
        # height too big
        results = convert_math_expression(self.mathml, eol=True)
        expect = [START_TAG,
                  """#('v!α','m!()1x1','n')""" + P_D + """-:7#""",
                  """#('m!()1x1','=','n')""" + P_D + """n:7#""",
                  """#('=','v!y','n')""" + P_D + """nn:7#""",
                  """#('v!y','n!0','b')""" + P_D + """nnn:7#""",
                  """#('m!()1x1','v!x','w')""" + P_D + """n:7#""",
                  """#('v!x','n!0','b')""" + P_D + """nw:7#""",
                  """#('v!α','n!0','b')""" + P_D + """-:7#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)

    def testCompoundSymbols(self):
        results = convert_math_expression(self.mathml, compound_symbols=True)
        expect = [START_TAG,
                  """#('v!α',"['n','b']")""" + P_D + """-:9#""",
                  """#('v!α','m!()1x1','n')""" + P_D + """-:9#""",
                  """#('m!()1x1',"['n','w']")""" + P_D + """n:9#""",
                  """#('m!()1x1','=','n')""" + P_D + """n:9#""",
                  """#('=','v!y','n')""" + P_D + """nn:9#""",
                  """#('v!y','n!0','b')""" + P_D + """nnn:9#""",
                  """#('m!()1x1','v!x','w')""" + P_D + """n:9#""",
                  """#('v!x','n!0','b')""" + P_D + """nw:9#""",
                  """#('v!α','n!0','b')""" + P_D + """-:9#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)

    def testTerminalSymbols(self):
        results = convert_math_expression(self.mathml, terminal_symbols=True)
        expect = [START_TAG,
                  """#('v!α','m!()1x1','n')""" + P_D + """-:10#""",
                  """#('m!()1x1','=','n')""" + P_D + """n:10#""",
                  """#('=','v!y','n')""" + P_D + """nn:10#""",
                  """#('v!y','n!0','b')""" + P_D + """nnn:10#""",
                  """#('n!0','!0')""" + P_D + """nnnb:10#""",
                  """#('m!()1x1','v!x','w')""" + P_D + """n:10#""",
                  """#('v!x','n!0','b')""" + P_D + """nw:10#""",
                  """#('n!0','!0')""" + P_D + """nwb:10#""",
                  """#('v!α','n!0','b')""" + P_D + """-:10#""",
                  """#('n!0','!0')""" + P_D + """b:10#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)

    def testEdgePairs(self):
        results = convert_math_expression(self.mathml, edge_pairs=True)
        expect = [START_TAG,
                  """#('v!α','m!()1x1','n')""" + P_D + """-:11#""",
                  """#('m!()1x1','=','n')""" + P_D + """n:11#""",
                  """#('=','v!y','n')""" + P_D + """nn:11#""",
                  """#('v!y','n!0','b')""" + P_D + """nnn:11#""",
                  """#('n','b','v!y')""" + P_D + """nnn:11#""",
                  """#('n','n','=')""" + P_D + """nn:11#""",
                  """#('m!()1x1','v!x','w')""" + P_D + """n:11#""",
                  """#('v!x','n!0','b')""" + P_D + """nw:11#""",
                  """#('w','b','v!x')""" + P_D + """nw:11#""",
                  """#('n','n','m!()1x1')""" + P_D + """n:11#""",
                  """#('v!α','n!0','b')""" + P_D + """-:11#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)

    def testUnbounded(self):
        results = convert_math_expression(self.mathml, unbounded=True)
        expect = [START_TAG,
                  """#('v!α','m!()1x1','n')""" + P_D + """-:16#""",
                  """#('v!α','v!x')""" + P_D + """-:16#""",
                  """#('v!α','n!0')""" + P_D + """-:16#""",
                  """#('v!α','=')""" + P_D + """-:16#""",
                  """#('v!α','v!y')""" + P_D + """-:16#""",
                  """#('v!α','n!0')""" + P_D + """-:16#""",
                  """#('m!()1x1','=','n')""" + P_D + """n:16#""",
                  """#('m!()1x1','v!y')""" + P_D + """n:16#""",
                  """#('m!()1x1','n!0')""" + P_D + """n:16#""",
                  """#('=','v!y','n')""" + P_D + """nn:16#""",
                  """#('=','n!0')""" + P_D + """nn:16#""",
                  """#('v!y','n!0','b')""" + P_D + """nnn:16#""",
                  """#('m!()1x1','v!x','w')""" + P_D + """n:16#""",
                  """#('m!()1x1','n!0')""" + P_D + """n:16#""",
                  """#('v!x','n!0','b')""" + P_D + """nw:16#""",
                  """#('v!α','n!0','b')""" + P_D + """-:16#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)

    def testLocation(self):
        results = convert_math_expression(self.mathml, location=True)
        expect = [START_TAG,
                  """#('v!α','m!()1x1','n','-')""" + P_D + """-:7#""",
                  """#('m!()1x1','=','n','n')""" + P_D + """n:7#""",
                  """#('=','v!y','n','nn')""" + P_D + """nn:7#""",
                  """#('v!y','n!0','b','nnn')""" + P_D + """nnn:7#""",
                  """#('m!()1x1','v!x','w','n')""" + P_D + """n:7#""",
                  """#('v!x','n!0','b','nw')""" + P_D + """nw:7#""",
                  """#('v!α','n!0','b','-')""" + P_D + """-:7#""",
                  END_TAG]
        self.log(results)
        self.assertEqual(" ".join(expect), results)


class TestMatrix(TestBase):
    def setUp(self):
        self.debug = True
        self.file = os.path.join(os.getcwd(), TESTFILES_DIR, "Arith_cases.xml")
        self.mathml = self.loadFile(self.file)

    def tearDown(self):
        pass

    def testBase(self):
        results = convert_math_expression(self.mathml,
                                          terminal_symbols=True,
                                          compound_symbols=True,
                                          expand_location=False,
                                          unbounded=False,
                                          synonyms=False)
        expect = [START_TAG,
                  """#('v!χ','m!()1x1','n')""" + P_D + """-:46#""",
                  """#(\'m!()1x1\',"[\'n\',\'w\']")""" + P_D + """n:46#""",
                  """#('m!()1x1','v!n','w')""" + P_D + """n:46#""",
                  """#('v!n','!0')""" + P_D + """nw:46#""",
                  """#('m!()1x1','=','n')""" + P_D + """n:46#""",
                  """#('=','m!()1x1','n')""" + P_D + """nn:46#""",
                  """#(\'m!()1x1\',"[\'n\',\'w\']")""" + P_D + """nnn:46#""",
                  """#('m!()1x1','f!','w')""" + P_D + """nnn:46#""",
                  """#('f!','-','o')""" + P_D + """nnnw:46#""",
                  """#('-','n!4','n')""" + P_D + """nnnwo:46#""",
                  """#('n!4','!0')""" + P_D + """3n1w1o1n:46#""",
                  """#('f!','v!n','u')""" + P_D + """nnnw:46#""",
                  """#('v!n','!0')""" + P_D + """nnnwu:46#""",
                  """#(\'f!\',"[\'o\',\'u\']")""" + P_D + """nnnw:46#""",
                  """#('m!()1x1','=','n')""" + P_D + """nnn:46#""",
                  """#('=','{','n')""" + P_D + """nnnn:46#""",
                  """#('{','m!3x2','n')""" + P_D + """nnnnn:46#""",
                  """#('m!3x2','n!0','w')""" + P_D + """6n:46#""",
                  """#('n!0','t!if','e')""" + P_D + """6n1w:46#""",
                  """#(\'t!if\',"[\'n\',\'e\']")""" + P_D + """6n1w1e:46#""",
                  """#('t!if','v!n','n')""" + P_D + """6n1w1e:46#""",
                  """#('v!n','t!iseven','n')""" + P_D + """6n1w1e1n:46#""",
                  """#('t!iseven','comma','n')""" + P_D + """6n1w1e2n:46#""",
                  """#('comma','!0')""" + P_D + """6n1w1e3n:46#""",
                  """#('t!if','n!1','e')""" + P_D + """6n1w1e:46#""",
                  """#('n!1','t!if','e')""" + P_D + """6n1w2e:46#""",
                  """#('t!if','v!n','n')""" + P_D + """6n1w3e:46#""",
                  """#('v!n','≡','n')""" + P_D + """6n1w3e1n:46#""",
                  """#('≡','n!1','n')""" + P_D + """6n1w3e2n:46#""",
                  """#('n!1','mod','n')""" + P_D + """6n1w3e3n:46#""",
                  """#('mod','n!4','n')""" + P_D + """6n1w3e4n:46#""",
                  """#('n!4','comma','n')""" + P_D + """6n1w3e5n:46#""",
                  """#('comma','!0')""" + P_D + """6n1w3e6n:46#""",
                  """#('t!if','-','e')""" + P_D + """6n1w3e:46#""",
                  """#(\'t!if\',"[\'n\',\'e\']")""" + P_D + """6n1w3e:46#""",
                  """#('-','n!1','n')""" + P_D + """6n1w4e:46#""",
                  """#('n!1','!0')""" + P_D + """6n1w4e1n:46#""",
                  """#('-','t!if','e')""" + P_D + """6n1w4e:46#""",
                  """#(\'-\',"[\'n\',\'e\']")""" + P_D + """6n1w4e:46#""",
                  """#('t!if','v!n','n')""" + P_D + """6n1w5e:46#""",
                  """#('v!n','≡','n')""" + P_D + """6n1w5e1n:46#""",
                  """#('≡','n!3','n')""" + P_D + """6n1w5e2n:46#""",
                  """#('n!3','mod','n')""" + P_D + """6n1w5e3n:46#""",
                  """#('mod','n!4','n')""" + P_D + """6n1w5e4n:46#""",
                  """#('n!4','comma','n')""" + P_D + """6n1w5e5n:46#""",
                  """#('comma','!0')""" + P_D + """6n1w5e6n:46#""",
                  END_TAG]
        self.log(results)
        results_list = results.split(" ")
        self.assertEqual(set(expect),set(results_list))
        self.assertEqual(len(expect),len(results_list))


class TestSLT(TestBase):
    def setUp(self):
        self.debug = True
        self.file_doc = os.path.join(os.getcwd(), TESTFILES_DIR, "test_slt_doc.xml")
        self.file_doc_long = os.path.join(os.getcwd(), TESTFILES_DIR, "test_slt_doc_long.xml")
        self.file_query = os.path.join(os.getcwd(), TESTFILES_DIR, "test_slt_query.xml")
        self.mathml_doc = self.loadFile(self.file_doc)
        self.mathml_doc_long = self.loadFile(self.file_doc_long)
        self.mathml_query = self.loadFile(self.file_query)

    def tearDown(self):
        pass

    def testDoc(self):
        results = get_slt_from_mathml(self.mathml_doc, as_string=True)
        expect = "[V!δ[≤[F![&comma;],o[V!ν[V!h[/[N!12]],a[N!2]],b[V!min]],u[V!h[M!1x1[+[V!C[V!ν,a[N!2],b[V!max]]]],o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]],a[N!2]]]]]"
        self.log(results)
        self.assertEqual(expect,results)

    def testDocFormatted(self):
        results = get_slt_from_mathml(self.mathml_doc, as_string=True, ignore_formatting=False)
        expect = "[V!δ¡[≤¡[F![&comma;¡],o[V!ν¡[V!h¡[/¡[N!12¡]],a[N!2¡]],b[V!min¡]],u[V!h¡[M!1x1[+¡[V!C¡[V!ν¡,a[N!2¡],b[V!max¡]]]],o[N!2¡],u[∞¡],w[‖¡[V!∇¡[V!ν¡b[‖¡]]]]],a[N!2¡]]]]]"
        self.log(results)
        self.assertEqual(expect,results)
    
    def testDocLong(self):
        results = get_slt_from_mathml(self.mathml_doc_long, as_string=True)
        expect = "[V!δ[≤[F![&comma;[V!C[V!ν[M!1x1[+[V!h,a[N!2]]],o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]],a[N!2],b[V!max]]]],o[V!ν[V!h[/[N!12]],a[N!2]],b[V!min]],u[V!h[M!1x1[+[V!C[V!ν,a[N!2],b[V!max]]]],o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]],a[N!2]]]]]"
        self.log(results)
        self.assertEqual(expect,results)

    def testQuery(self):
        results = get_slt_from_mathml(self.mathml_query, as_string=True)
        expect = "[M!1x1,o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]]"
        self.log(results)
        self.assertEqual(expect,results)

    def testQueryFormatted(self):
        results = get_slt_from_mathml(self.mathml_query, as_string=True, ignore_formatting=False)
        expect = "[M!1x1,o[N!2¡],u[∞¡],w[‖¡[V!∇¡[V!ν¡[‖¡]]]]]"
        self.log(results)
        self.assertEqual(expect,results)

    def testUnifiedSymbolsTag(self):
        results = get_slt_from_mathml(self.mathml_doc, as_string=True, unify_symbol_tags=True)
        expect = "[S!δ[S!≤[F![S!&comma;],o[S!ν[S!h[S!/[S!12]],a[S!2]],b[S!min]],u[S!h[M!1x1[S!+[S!C[S!ν,a[S!2],b[S!max]]]],a[S!2],b[S!∞],w[S!‖[S!∇[S!ν[S!‖]]]]],a[S!2]]]]]"
        self.log(results)
        self.assertEqual(expect,results)

    def testDocFormattedUnifiedSymbolTag(self):
        results = get_slt_from_mathml(self.mathml_doc, as_string=True, ignore_formatting=False, unify_symbol_tags=True)
        expect = "[S!δ¡[S!≤¡[F![S!&comma;¡],o[S!ν¡[S!h¡[S!/¡[S!12¡]],a[S!2¡]],b[S!min¡]],u[S!h¡[M!1x1[S!+¡[S!C¡[S!ν¡,a[S!2¡],b[S!max¡]]]],a[S!2¡],b[S!∞¡],w[S!‖¡[S!∇¡[S!ν¡b[S!‖¡]]]]],a[S!2¡]]]]]"
        self.log(results)
        self.assertEqual(expect,results)

    def testQueryUnifiedSymbolsTag(self):
        results = get_slt_from_mathml(self.mathml_query, as_string=True, unify_symbol_tags=True)
        expect = "[M!1x1,a[S!2],b[S!∞],w[S!‖[S!∇[S!ν[S!‖]]]]]"
        self.log(results)
        self.assertEqual(expect,results)
    
    def testQueryFormattedUnifiedSymbolsTag(self):
        results = get_slt_from_mathml(self.mathml_query, as_string=True, ignore_formatting=False, unify_symbol_tags=True)
        expect = "[M!1x1,a[S!2¡],b[S!∞¡],w[S!‖¡[S!∇¡[S!ν¡[S!‖¡]]]]]"
        self.log(results)
        self.assertEqual(expect,results)


class TestSLTFromString(TestBase):
    def setUp(self):
        self.debug = True

    def tearDown(self):
        pass

    def testDoc(self):
        doc_slt_str = "[V!δ[≤[F![&comma;],o[V!ν[V!h[/[N!12]],a[N!2]],b[V!min]],u[V!h[M!1x1[+[V!C[V!ν,a[N!2],b[V!max]]]],o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]],a[N!2]]]]]"
        doc_slt_recons = MathSymbol.fromstring(doc_slt_str)
        results = doc_slt_recons.tostring()
        self.log(results)
        self.assertEqual(doc_slt_str,results)

    def testDocFormatted(self):
        doc_slt_str = "[V!δ¡[≤¡[F![&comma;¡],o[V!ν¡[V!h¡[/¡[N!12¡]],a[N!2¡]],b[V!min¡]],u[V!h¡[M!1x1[+¡[V!C¡[V!ν¡,a[N!2¡],b[V!max¡]]]],o[N!2¡],u[∞¡],w[‖¡[V!∇¡[V!ν¡b[‖¡]]]]],a[N!2¡]]]]]"
        doc_slt_recons = MathSymbol.fromstring(doc_slt_str)
        results = doc_slt_recons.tostring()
        self.log(results)
        self.assertEqual(doc_slt_str,results)

    def testQuery(self):
        query_slt_str = "[M!1x1,o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]]"
        query_slt_recons = MathSymbol.fromstring(query_slt_str)
        results = query_slt_recons.tostring()
        self.log(results)
        self.assertEqual(query_slt_str,results)

    def testQueryFormatted(self):
        query_slt_str = "[M!1x1,o[N!2¡],u[∞¡],w[‖¡[V!∇¡[V!ν¡[‖¡]]]]]"
        query_slt_recons = MathSymbol.fromstring(query_slt_str)
        results = query_slt_recons.tostring()
        self.log(results)
        self.assertEqual(query_slt_str,results)

    def testUnifiedSymbolsTag(self):
        doc_slt_str = "[S!δ[S!≤[F![S!&comma;],o[S!ν[S!h[S!/[S!12]],a[S!2]],b[S!min]],u[S!h[M!1x1[S!+[S!C[S!ν,a[S!2],b[S!max]]]],a[S!2],b[S!∞],w[S!‖[S!∇[S!ν[S!‖]]]]],a[S!2]]]]]"
        doc_slt_recons = MathSymbol.fromstring(doc_slt_str)
        results = doc_slt_recons.tostring()
        self.log(results)
        self.assertEqual(doc_slt_str,results)

    def testDocFormattedUnifiedSymbolTag(self):
        doc_slt_str = "[S!δ¡[S!≤¡[F![S!&comma;¡],o[S!ν¡[S!h¡[S!/¡[S!12¡]],a[S!2¡]],b[S!min¡]],u[S!h¡[M!1x1[S!+¡[S!C¡[S!ν¡,a[S!2¡],b[S!max¡]]]],a[S!2¡],b[S!∞¡],w[S!‖¡[S!∇¡[S!ν¡b[S!‖¡]]]]],a[S!2¡]]]]]"
        doc_slt_recons = MathSymbol.fromstring(doc_slt_str)
        results = doc_slt_recons.tostring()
        self.log(results)
        self.assertEqual(doc_slt_str,results)

    def testQueryUnifiedSymbolsTag(self):
        query_slt_str = "[M!1x1,a[S!2],b[S!∞],w[S!‖[S!∇[S!ν[S!‖]]]]]"
        query_slt_recons = MathSymbol.fromstring(query_slt_str)
        results = query_slt_recons.tostring()
        self.log(results)
        self.assertEqual(query_slt_str,results)
        
    def testQueryFormattedUnifiedSymbolsTag(self):
        query_slt_str = "[M!1x1,a[S!2¡],b[S!∞¡],w[S!‖¡[S!∇¡[S!ν¡[S!‖¡]]]]]"
        query_slt_recons = MathSymbol.fromstring(query_slt_str)
        results = query_slt_recons.tostring()
        self.log(results)
        self.assertEqual(query_slt_str,results)

class TestSLTExactSearchPattern(TestBase):
    def setUp(self):
        self.debug = True

    def tearDown(self):
        pass

    def testQuery(self):
        query_slt_str = "[M!1x1,o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]]"
        query_slt_recons = MathSymbol.fromstring(query_slt_str)
        results = query_slt_recons.get_exact_search_pattern()
        expected = "[M!1x1,?,o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]]"
        self.log(results)
        self.assertEqual(expected,results)

    def testQueryFormatted(self):
        query_slt_str = "[M!1x1,o[N!2¡],u[∞¡],w[‖¡[V!∇¡[V!ν¡[‖¡]]]]]"
        query_slt_recons = MathSymbol.fromstring(query_slt_str)
        results = query_slt_recons.get_exact_search_pattern()
        expected = "[M!1x1,?,o[N!2¡],u[∞¡],w[‖¡[V!∇¡[V!ν¡[‖¡]]]]]"
        self.log(results)
        self.assertEqual(expected,results)

    def testQueryUnifiedSymbolsTag(self):
        query_slt_str = "[M!1x1,a[S!2],b[S!∞],w[S!‖[S!∇[S!ν[S!‖]]]]]"
        query_slt_recons = MathSymbol.fromstring(query_slt_str)
        results = query_slt_recons.get_exact_search_pattern()
        expected = "[M!1x1,?,a[S!2],b[S!∞],w[S!‖[S!∇[S!ν[S!‖]]]]]"
        self.log(results)
        self.assertEqual(expected,results)
        
    def testQueryFormattedUnifiedSymbolsTag(self):
        query_slt_str = "[M!1x1,a[S!2¡],b[S!∞¡],w[S!‖¡[S!∇¡[S!ν¡[S!‖¡]]]]]"
        query_slt_recons = MathSymbol.fromstring(query_slt_str)
        results = query_slt_recons.get_exact_search_pattern()
        expected = "[M!1x1,?,a[S!2¡],b[S!∞¡],w[S!‖¡[S!∇¡[S!ν¡[S!‖¡]]]]]"
        self.log(results)
        self.assertEqual(expected,results)

class TestSLTMatching(TestBase):
    def setUp(self):
        self.debug = True

    def tearDown(self):
        pass

    def testNotFormatted(self):
        doc_slt_str = "[V!δ[≤[F![&comma;[V!C[V!ν[M!1x1[+[V!h,a[N!2]]],o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]],a[N!2],b[V!max]]]],o[V!ν[V!h[/[N!12]],a[N!2]],b[V!min]],u[V!h[M!1x1[+[V!C[V!ν,a[N!2],b[V!max]]]],o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]],a[N!2]]]]]"
        query_pattern = "[M!1x1,?,o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]]"
        matches_indices_list, matches_contents_list, style_differences_list = match_pattern_in_slt(query_pattern, doc_slt_str)
        expected_indices_list = [[(25,31),(46,77)],[(139,145),(174,205)]]
        expected_contents_list = [['[+[V!h,a[N!2]]]'],['[+[V!C[V!ν,a[N!2],b[V!max]]]]']]
        expected_style_differences_list = [[],[]]
        self.log(matches_indices_list)
        self.log(matches_contents_list)
        self.log(style_differences_list)
        self.assertEqual(expected_indices_list,matches_indices_list)
        self.assertEqual(expected_contents_list,matches_contents_list)
        self.assertEqual(expected_style_differences_list,style_differences_list)

    def testNotFormattedFlexibleFormat(self):
        doc_slt_str = "[V!δ[≤[F![&comma;[V!C[V!ν[M!1x1[+[V!h,a[N!2]]],o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]],a[N!2],b[V!max]]]],o[V!ν[V!h[/[N!12]],a[N!2]],b[V!min]],u[V!h[M!1x1[+[V!C[V!ν,a[N!2],b[V!max]]]],o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]],a[N!2]]]]]"
        query_pattern = "[M!1x1,?,o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]]"
        matches_indices_list, matches_contents_list, style_differences_list = match_pattern_in_slt(query_pattern, doc_slt_str, flexible_format=True)
        expected_indices_list = [[(25,31),(46,77)],[(139,145),(174,205)]]
        expected_contents_list = [['[+[V!h,a[N!2]]]'],['[+[V!C[V!ν,a[N!2],b[V!max]]]]']]
        expected_style_differences_list = [[],[]]
        self.log(matches_indices_list)
        self.log(matches_contents_list)
        self.log(style_differences_list)
        self.assertEqual(expected_indices_list,matches_indices_list)
        self.assertEqual(expected_contents_list,matches_contents_list)
        self.assertEqual(expected_style_differences_list,style_differences_list)

    def testNotFormattedFlexibleFormatWithExclamation(self):
        doc_slt_str = "[V!δ[M!1x1[+[V!h,a[N!2]]],o[¡],u[∞],w[‖[V!¡[V!ν[¡]]]]],a[N!2],b[V!max]]"
        query_pattern = "[M!1x1,?,o[¡],u[∞],w[‖[V!¡[V!ν[¡]]]]]"
        matches_indices_list, matches_contents_list, style_differences_list = match_pattern_in_slt(query_pattern, doc_slt_str, flexible_format=True)
        expected_indices_list = [[(4, 10),(25, 54)]]
        expected_contents_list = [['[+[V!h,a[N!2]]]']]
        expected_style_differences_list = [[('', '', ''), ('V!', '', ''), ('', '', '')]] # TODO Probably should decect cases in which ¡ is part of the tag and discard their style difference tuples (if no actual style info is included)
        self.log(matches_contents_list)
        self.log(style_differences_list)
        self.assertEqual(expected_indices_list,matches_indices_list)
        self.assertEqual(expected_contents_list,matches_contents_list)
        self.assertEqual(expected_style_differences_list,style_differences_list)

    def testFormatted(self):
        doc_slt_str = "[V!δ¡[≤¡[F![&comma;¡[V!C¡[V!ν¡[M!1x1[+¡[V!h¡,a[N!2¡]]],o[N!2¡],u[∞¡b],w[‖¡[V!∇¡[V!ν¡b[‖¡]]]]],a[N!2¡],b[V!max¡]]]],o[V!ν¡[V!h¡[/¡[N!12¡]],a[N!2¡]],b[V!min¡]],u[V!h¡[M!1x1[+¡[V!C¡[V!ν¡,a[N!2¡],b[V!max¡]]]],o[N!2¡],u[∞¡b],w[‖¡[V!∇¡[V!ν¡f[‖¡]]]]],a[N!2¡]]]]]"
        query_pattern = "[M!1x1,?,o[N!2¡],u[∞¡b],w[‖¡[V!∇¡[V!ν¡f[‖¡]]]]]"
        matches_indices_list, matches_contents_list, style_differences_list = match_pattern_in_slt(query_pattern, doc_slt_str)
        expected_indices_list = [[(164, 170),(204, 243)]]
        expected_contents_list = [['[+¡[V!C¡[V!ν¡,a[N!2¡],b[V!max¡]]]]']]
        expected_style_differences_list = [[]]
        self.log(matches_indices_list)
        self.log(matches_contents_list)
        self.log(style_differences_list)
        self.assertEqual(expected_indices_list,matches_indices_list)
        self.assertEqual(expected_contents_list,matches_contents_list)
        self.assertEqual(expected_style_differences_list,style_differences_list)

    def testFormattedFlexibleFormat(self):
        doc_slt_str = "[V!δ¡[≤¡[F![&comma;¡[V!C¡[V!ν¡[M!1x1[+¡[V!h¡,a[N!2¡]]],o[N!2¡],u[∞¡bf],w[‖¡[V!∇¡[V!ν¡b[‖¡]]]]],a[N!2¡],b[V!max¡]]]],o[V!ν¡[V!h¡[/¡[N!12¡]],a[N!2¡]],b[V!min¡]],u[V!h¡[M!1x1[+¡[V!C¡[V!ν¡,a[N!2¡],b[V!max¡]]]],o[N!2¡],u[∞¡bf],w[‖¡[V!∇¡[V!ν¡f[‖¡]]]]],a[N!2¡]]]]]"
        query_pattern = "[M!1x1,?,o[N!2¡],u[∞¡bf],w[‖¡[V!∇¡[V!ν¡f[‖¡]]]]]"
        matches_indices_list, matches_contents_list, style_differences_list = match_pattern_in_slt(query_pattern, doc_slt_str, flexible_format=True)
        expected_indices_list = [[(30, 36),(54, 94)],[(165, 171),(205, 245)]]
        expected_contents_list = [['[+¡[V!h¡,a[N!2¡]]]'],['[+¡[V!C¡[V!ν¡,a[N!2¡],b[V!max¡]]]]']]
        expected_style_differences_list = [[('N!2','', ''), ('∞','bf', 'bf'), ('‖','',''), ('V!∇','', ''), ('V!ν','f', 'b'), ('‖','', '')],
                                           [('N!2','', ''), ('∞','bf', 'bf'), ('‖','',''), ('V!∇','', ''), ('V!ν','f', 'f'), ('‖','', '')]]
        self.log(matches_indices_list)
        self.log(matches_contents_list)
        self.log(style_differences_list)
        self.assertEqual(expected_indices_list,matches_indices_list)
        self.assertEqual(expected_contents_list,matches_contents_list)
        self.assertEqual(expected_style_differences_list,style_differences_list)

    def testFormattedFlexibleFormatWithExclamation(self):
        doc_slt_str = "[V!δ¡[M!1x1[+¡[V!h¡,a[N!2¡]]],o[¡¡f],u[∞¡fd],w[‖¡[V!¡¡[V!ν¡f[¡¡b]]]]],a[N!2¡],b[V!max¡]]"
        query_pattern = "[M!1x1,?,o[¡¡b],u[∞¡bf],w[‖¡[V!¡¡f[V!ν¡f[¡¡]]]]]"
        matches_indices_list, matches_contents_list, style_differences_list = match_pattern_in_slt(query_pattern, doc_slt_str, flexible_format=True)
        expected_indices_list = [[(5, 11),(29, 69)]]
        expected_contents_list = [['[+¡[V!h¡,a[N!2¡]]]']]
        expected_style_differences_list = [[('¡','b','f'), ('∞','bf','fd'), ('‖','',''), ('V!¡','f',''),('V!ν','f','f'), ('¡','','b')]]
        self.log(matches_indices_list)
        self.log(matches_contents_list)
        self.log(style_differences_list)
        self.assertEqual(expected_indices_list,matches_indices_list)
        self.assertEqual(expected_contents_list,matches_contents_list)
        self.assertEqual(expected_style_differences_list,style_differences_list)

    def testShortFormattedNested(self):
        doc_slt_str = "[(¡[V!σ¡[V!u¡b[&comma;¡[V!v¡b[)¡[+¡[(¡[V!ν¡b[V!∇¡[V!u¡b[&comma;¡[V!∇¡[V!v¡b[)¡[−¡[(¡[V!∇¡[V!u¡b[V!∇¡[V!ν¡[&comma;¡[V!v¡b[)¡[−¡[(¡[V!p¡[&comma;¡[V!∇¡[⋅¡[V!v¡b[)¡[=¡[(¡[V!f¡b[&comma;¡[V!v¡b[)¡[&comma;¡[(¡[V!q¡[&comma;¡[V!∇¡[⋅¡[V!u¡b[)¡[+¡[V!δ¡[&lsqb;¡[(¡[V!∇¡[V!q¡[&comma;¡[V!∇¡[V!p¡[+¡[V!σ¡[V!u¡b[−¡[N!2¡[V!∇¡[V!u¡b[V!∇¡[V!ν¡[)¡[+¡[M!1x1[&rsqb;¡[=¡[V!δ¡[(¡[V!f¡b[&comma;¡[V!∇¡[V!q¡[)¡],b[V!h¡]]]]]]]]],u[V!Γ¡],w[(¡[V!∇¡[V!q¡[×¡[V!n¡b[&comma;¡[V!ν¡[V!∇¡[×¡[V!u¡b[)¡],b[V!h¡]]]]]]]],b[V!h¡]]]]]]]]],b[V!h¡]],a[⊤¡]]]],b[V!h¡]]]],b[V!h¡]]]],b[V!h¡]]]]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]]]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]],a[⊤¡]]]]],b[V!h¡]]]],b[V!h¡]]]]]]],b[V!h¡]]],b[V!h¡]]]]"
        query_pattern = "[V!ν¡,?]"
        matches_indices_list, matches_contents_list, style_differences_list = match_pattern_in_slt(query_pattern, doc_slt_str, flexible_format=False)
        expected_indices_list = [[(100, 105), (622, 623)],[(319, 324), (493, 494)],[(441, 446), (475, 476)]]
        expected_contents_list = [['[&comma;¡[V!v¡b[)¡[−¡[(¡[V!p¡[&comma;¡[V!∇¡[⋅¡[V!v¡b[)¡[=¡[(¡[V!f¡b[&comma;¡[V!v¡b[)¡[&comma;¡[(¡[V!q¡[&comma;¡[V!∇¡[⋅¡[V!u¡b[)¡[+¡[V!δ¡[&lsqb;¡[(¡[V!∇¡[V!q¡[&comma;¡[V!∇¡[V!p¡[+¡[V!σ¡[V!u¡b[−¡[N!2¡[V!∇¡[V!u¡b[V!∇¡[V!ν¡[)¡[+¡[M!1x1[&rsqb;¡[=¡[V!δ¡[(¡[V!f¡b[&comma;¡[V!∇¡[V!q¡[)¡],b[V!h¡]]]]]]]]],u[V!Γ¡],w[(¡[V!∇¡[V!q¡[×¡[V!n¡b[&comma;¡[V!ν¡[V!∇¡[×¡[V!u¡b[)¡],b[V!h¡]]]]]]]],b[V!h¡]]]]]]]]],b[V!h¡]],a[⊤¡]]]],b[V!h¡]]]],b[V!h¡]]]],b[V!h¡]]]]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]]]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]]]'], ['[)¡[+¡[M!1x1[&rsqb;¡[=¡[V!δ¡[(¡[V!f¡b[&comma;¡[V!∇¡[V!q¡[)¡],b[V!h¡]]]]]]]]],u[V!Γ¡],w[(¡[V!∇¡[V!q¡[×¡[V!n¡b[&comma;¡[V!ν¡[V!∇¡[×¡[V!u¡b[)¡],b[V!h¡]]]]]]]],b[V!h¡]]]]]]]'], ['[V!∇¡[×¡[V!u¡b[)¡],b[V!h¡]]]]']]
        expected_style_differences_list = [[],[],[]]
        self.log(matches_indices_list)
        self.log(matches_contents_list)
        self.log(style_differences_list)
        self.assertEqual(expected_indices_list,matches_indices_list)
        self.assertEqual(expected_contents_list,matches_contents_list)
        self.assertEqual(expected_style_differences_list,style_differences_list)
        query_pattern_bf = "[V!ν¡b,?]"
        matches_indices_list, matches_contents_list, style_differences_list = match_pattern_in_slt(query_pattern_bf, doc_slt_str, flexible_format=False)
        expected_indices_list = [[(38, 44), (664, 665)]]
        expected_contents_list = [['[V!∇¡[V!u¡b[&comma;¡[V!∇¡[V!v¡b[)¡[−¡[(¡[V!∇¡[V!u¡b[V!∇¡[V!ν¡[&comma;¡[V!v¡b[)¡[−¡[(¡[V!p¡[&comma;¡[V!∇¡[⋅¡[V!v¡b[)¡[=¡[(¡[V!f¡b[&comma;¡[V!v¡b[)¡[&comma;¡[(¡[V!q¡[&comma;¡[V!∇¡[⋅¡[V!u¡b[)¡[+¡[V!δ¡[&lsqb;¡[(¡[V!∇¡[V!q¡[&comma;¡[V!∇¡[V!p¡[+¡[V!σ¡[V!u¡b[−¡[N!2¡[V!∇¡[V!u¡b[V!∇¡[V!ν¡[)¡[+¡[M!1x1[&rsqb;¡[=¡[V!δ¡[(¡[V!f¡b[&comma;¡[V!∇¡[V!q¡[)¡],b[V!h¡]]]]]]]]],u[V!Γ¡],w[(¡[V!∇¡[V!q¡[×¡[V!n¡b[&comma;¡[V!ν¡[V!∇¡[×¡[V!u¡b[)¡],b[V!h¡]]]]]]]],b[V!h¡]]]]]]]]],b[V!h¡]],a[⊤¡]]]],b[V!h¡]]]],b[V!h¡]]]],b[V!h¡]]]]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]]]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]],a[⊤¡]]]]],b[V!h¡]]]],b[V!h¡]]]']]
        expected_style_differences_list = [[]]
        self.log(matches_indices_list)
        self.log(matches_contents_list)
        self.log(style_differences_list)
        self.assertEqual(expected_indices_list,matches_indices_list)
        self.assertEqual(expected_contents_list,matches_contents_list)
        self.assertEqual(expected_style_differences_list,style_differences_list)

    def testShortFormattedNestedFlexibleFormat(self):
        doc_slt_str = "[(¡[V!σ¡[V!u¡b[&comma;¡[V!v¡b[)¡[+¡[(¡[V!ν¡b[V!∇¡[V!u¡b[&comma;¡[V!∇¡[V!v¡b[)¡[−¡[(¡[V!∇¡[V!u¡b[V!∇¡[V!ν¡[&comma;¡[V!v¡b[)¡[−¡[(¡[V!p¡[&comma;¡[V!∇¡[⋅¡[V!v¡b[)¡[=¡[(¡[V!f¡b[&comma;¡[V!v¡b[)¡[&comma;¡[(¡[V!q¡[&comma;¡[V!∇¡[⋅¡[V!u¡b[)¡[+¡[V!δ¡[&lsqb;¡[(¡[V!∇¡[V!q¡[&comma;¡[V!∇¡[V!p¡[+¡[V!σ¡[V!u¡b[−¡[N!2¡[V!∇¡[V!u¡b[V!∇¡[V!ν¡[)¡[+¡[M!1x1[&rsqb;¡[=¡[V!δ¡[(¡[V!f¡b[&comma;¡[V!∇¡[V!q¡[)¡],b[V!h¡]]]]]]]]],u[V!Γ¡],w[(¡[V!∇¡[V!q¡[×¡[V!n¡b[&comma;¡[V!ν¡[V!∇¡[×¡[V!u¡b[)¡],b[V!h¡]]]]]]]],b[V!h¡]]]]]]]]],b[V!h¡]],a[⊤¡]]]],b[V!h¡]]]],b[V!h¡]]]],b[V!h¡]]]]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]]]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]],a[⊤¡]]]]],b[V!h¡]]]],b[V!h¡]]]]]]],b[V!h¡]]],b[V!h¡]]]]"
        query_pattern = "[V!ν¡,?]"
        matches_indices_list, matches_contents_list, style_differences_list = match_pattern_in_slt(query_pattern, doc_slt_str, flexible_format=True)
        expected_indices_list = [[(38, 44), (664, 665)],[(100, 105), (622, 623)],[(319, 324), (493, 494)],[(441, 446), (475, 476)]]
        expected_contents_list = [['[V!∇¡[V!u¡b[&comma;¡[V!∇¡[V!v¡b[)¡[−¡[(¡[V!∇¡[V!u¡b[V!∇¡[V!ν¡[&comma;¡[V!v¡b[)¡[−¡[(¡[V!p¡[&comma;¡[V!∇¡[⋅¡[V!v¡b[)¡[=¡[(¡[V!f¡b[&comma;¡[V!v¡b[)¡[&comma;¡[(¡[V!q¡[&comma;¡[V!∇¡[⋅¡[V!u¡b[)¡[+¡[V!δ¡[&lsqb;¡[(¡[V!∇¡[V!q¡[&comma;¡[V!∇¡[V!p¡[+¡[V!σ¡[V!u¡b[−¡[N!2¡[V!∇¡[V!u¡b[V!∇¡[V!ν¡[)¡[+¡[M!1x1[&rsqb;¡[=¡[V!δ¡[(¡[V!f¡b[&comma;¡[V!∇¡[V!q¡[)¡],b[V!h¡]]]]]]]]],u[V!Γ¡],w[(¡[V!∇¡[V!q¡[×¡[V!n¡b[&comma;¡[V!ν¡[V!∇¡[×¡[V!u¡b[)¡],b[V!h¡]]]]]]]],b[V!h¡]]]]]]]]],b[V!h¡]],a[⊤¡]]]],b[V!h¡]]]],b[V!h¡]]]],b[V!h¡]]]]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]]]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]],a[⊤¡]]]]],b[V!h¡]]]],b[V!h¡]]]'], ['[&comma;¡[V!v¡b[)¡[−¡[(¡[V!p¡[&comma;¡[V!∇¡[⋅¡[V!v¡b[)¡[=¡[(¡[V!f¡b[&comma;¡[V!v¡b[)¡[&comma;¡[(¡[V!q¡[&comma;¡[V!∇¡[⋅¡[V!u¡b[)¡[+¡[V!δ¡[&lsqb;¡[(¡[V!∇¡[V!q¡[&comma;¡[V!∇¡[V!p¡[+¡[V!σ¡[V!u¡b[−¡[N!2¡[V!∇¡[V!u¡b[V!∇¡[V!ν¡[)¡[+¡[M!1x1[&rsqb;¡[=¡[V!δ¡[(¡[V!f¡b[&comma;¡[V!∇¡[V!q¡[)¡],b[V!h¡]]]]]]]]],u[V!Γ¡],w[(¡[V!∇¡[V!q¡[×¡[V!n¡b[&comma;¡[V!ν¡[V!∇¡[×¡[V!u¡b[)¡],b[V!h¡]]]]]]]],b[V!h¡]]]]]]]]],b[V!h¡]],a[⊤¡]]]],b[V!h¡]]]],b[V!h¡]]]],b[V!h¡]]]]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]]]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]]]'], ['[)¡[+¡[M!1x1[&rsqb;¡[=¡[V!δ¡[(¡[V!f¡b[&comma;¡[V!∇¡[V!q¡[)¡],b[V!h¡]]]]]]]]],u[V!Γ¡],w[(¡[V!∇¡[V!q¡[×¡[V!n¡b[&comma;¡[V!ν¡[V!∇¡[×¡[V!u¡b[)¡],b[V!h¡]]]]]]]],b[V!h¡]]]]]]]'], ['[V!∇¡[×¡[V!u¡b[)¡],b[V!h¡]]]]']]
        expected_style_differences_list = [[('V!ν', '', 'b')], [('V!ν', '', '')], [('V!ν', '', '')], [('V!ν', '', '')]]
        self.log(matches_indices_list)
        self.log(matches_contents_list)
        self.log(style_differences_list)
        self.assertEqual(expected_indices_list,matches_indices_list)
        self.assertEqual(expected_contents_list,matches_contents_list)
        self.assertEqual(expected_style_differences_list,style_differences_list)
        query_pattern_bf = "[V!ν¡bf,?]"
        matches_indices_list, matches_contents_list, style_differences_list = match_pattern_in_slt(query_pattern_bf, doc_slt_str, flexible_format=True)
        expected_style_differences_list = [[('V!ν', 'bf', 'b')], [('V!ν', 'bf', '')], [('V!ν', 'bf', '')], [('V!ν', 'bf', '')]]
        self.log(matches_indices_list)
        self.log(matches_contents_list)
        self.log(style_differences_list)
        self.assertEqual(expected_indices_list,matches_indices_list)
        self.assertEqual(expected_contents_list,matches_contents_list)
        self.assertEqual(expected_style_differences_list,style_differences_list)

    def testEoLSymbol(self):
        query_pattern = "[V!X¡,?,b[V!h¡]]"
        doc_slt_str = "[V!v¡b[∈¡[V!X¡,b[V!h¡]]],b[V!h¡]]"
        matches_indices_list, matches_contents_list, style_differences_list = match_pattern_in_slt(query_pattern, doc_slt_str, flexible_format=False)
        expected_indices_list = [[(9, 14), (14, 23)]]
        expected_contents_list = [[]]
        expected_style_differences_list = [[]]
        self.log(matches_indices_list)
        self.log(matches_contents_list)
        self.log(style_differences_list)
        self.assertEqual(expected_indices_list,matches_indices_list)
        self.assertEqual(expected_contents_list,matches_contents_list)
        self.assertEqual(expected_style_differences_list,style_differences_list)

    def testEoLSymbolFormatted(self):
        query_pattern = "[V!X¡b,?,b[V!h¡]]"
        doc_slt_str = "[V!v¡b[∈¡[V!X¡f,b[V!h¡]]],b[V!h¡]]"
        matches_indices_list, matches_contents_list, style_differences_list = match_pattern_in_slt(query_pattern, doc_slt_str, flexible_format=False)
        expected_indices_list = []
        expected_contents_list = []
        expected_style_differences_list = []
        self.log(matches_indices_list)
        self.log(matches_contents_list)
        self.log(style_differences_list)
        self.assertEqual(expected_indices_list,matches_indices_list)
        self.assertEqual(expected_contents_list,matches_contents_list)
        self.assertEqual(expected_style_differences_list,style_differences_list)

    def testEoLSymbolFlexibleFormat(self):
        query_pattern = "[V!X¡,?,b[V!h¡]]"
        doc_slt_str = "[V!v¡b[∈¡[V!X¡,b[V!h¡]]],b[V!h¡]]"
        matches_indices_list, matches_contents_list, style_differences_list = match_pattern_in_slt(query_pattern, doc_slt_str, flexible_format=True)
        expected_indices_list = [[(9, 14), (14, 23)]]
        expected_contents_list = [[]]
        expected_style_differences_list = [[('V!X', '', ''), ('V!h', '', '')]]
        self.log(matches_indices_list)
        self.log(matches_contents_list)
        self.log(style_differences_list)
        self.assertEqual(expected_indices_list,matches_indices_list)
        self.assertEqual(expected_contents_list,matches_contents_list)
        self.assertEqual(expected_style_differences_list,style_differences_list)

    def testEoLSymbolFormattedFlexibleFormat(self):
        query_pattern = "[V!X¡b,?,b[V!h¡]]"
        doc_slt_str = "[V!v¡b[∈¡[V!X¡f,b[V!h¡]]],b[V!h¡]]"
        matches_indices_list, matches_contents_list, style_differences_list = match_pattern_in_slt(query_pattern, doc_slt_str, flexible_format=True)
        expected_indices_list = [[(9, 15), (15, 24)]]
        expected_contents_list = [[]]
        expected_style_differences_list = [[('V!X', 'b', 'f'), ('V!h', '', '')]]
        self.log(matches_indices_list)
        self.log(matches_contents_list)
        self.log(style_differences_list)
        self.assertEqual(expected_indices_list,matches_indices_list)
        self.assertEqual(expected_contents_list,matches_contents_list)
        self.assertEqual(expected_style_differences_list,style_differences_list)

    def testQueryUnifiedSymbolsTag(self):
        query_pattern = "[M!1x1,?,a[S!2],b[S!∞],w[S!‖[S!∇[S!ν[S!‖]]]]]"
        doc_slt_str = "[S!δ[S!≤[F![S!&comma;],o[S!ν[S!h[S!/[S!12]],a[S!2]],b[S!min]],u[S!h[M!1x1[S!+[S!C[S!ν,a[S!2],b[S!max]]]],a[S!2],b[S!∞],w[S!‖[S!∇[S!ν[S!‖]]]]],a[S!2]]]]]"
        matches_indices_list, matches_contents_list, style_differences_list = match_pattern_in_slt(query_pattern, doc_slt_str, flexible_format=False)
        expected_indices_list = [[(67, 73), (104, 141)]]
        expected_contents_list = [['[S!+[S!C[S!ν,a[S!2],b[S!max]]]]']]
        expected_style_differences_list = [[]]
        self.log(matches_indices_list)
        self.log(matches_contents_list)
        self.log(style_differences_list)
        self.assertEqual(expected_indices_list,matches_indices_list)
        self.assertEqual(expected_contents_list,matches_contents_list)
        self.assertEqual(expected_style_differences_list,style_differences_list)

    def testQueryUnifiedSymbolsTagFlexibleFormat(self):
        query_pattern = "[M!1x1,?,a[S!2¡d],b[S!∞¡],w[S!‖¡[S!∇¡[S!ν¡[S!‖¡bf]]]]]"
        doc_slt_str = "[S!δ¡[S!≤¡[F![S!&comma;¡],o[S!ν¡[S!h¡[S!/¡[S!12¡]],a[S!2¡]],b[S!min¡]],u[S!h¡[M!1x1[S!+¡[S!C¡[S!ν¡,a[S!2¡],b[S!max¡]]]],a[S!2¡],b[S!∞¡b],w[S!‖¡[S!∇¡[S!ν¡[S!‖¡f]]]]],a[S!2]]]]]"
        matches_indices_list, matches_contents_list, style_differences_list = match_pattern_in_slt(query_pattern, doc_slt_str, flexible_format=True)
        for indices, contents, styles in zip(matches_indices_list, matches_contents_list, style_differences_list):
            print("Matched segments:")
            for (i_ini, i_end) in indices:
                print(doc_slt_str[i_ini:i_end])
                print((i_ini, i_end))
            print('Contents:', contents)
            print('Styles:', styles)
            print()
        expected_indices_list = [[(77, 83), (119, 164)]]
        expected_contents_list = [['[S!+¡[S!C¡[S!ν¡,a[S!2¡],b[S!max¡]]]]']]
        expected_style_differences_list = [[('S!2', 'd', ''), ('S!∞', '', 'b'), ('S!‖', '', ''), ('S!∇', '', ''), ('S!ν', '', ''), ('S!‖', 'bf', 'f')]]
        self.log(matches_indices_list)
        self.log(matches_contents_list)
        self.log(style_differences_list)
        self.assertEqual(expected_indices_list,matches_indices_list)
        self.assertEqual(expected_contents_list,matches_contents_list)
        self.assertEqual(expected_style_differences_list,style_differences_list)

class TestMatchPathFinding(TestBase):
    def setUp(self):
        self.debug = True

    def tearDown(self):
        pass

    def testUnifiedSymbolsTag(self):
        doc_slt_str = "[S!δ[S!≤[F![S!&comma;],o[S!ν[S!h[S!/[S!12]],a[S!2]],b[S!min]],u[S!h[M!1x1[S!+[S!C[S!ν,a[S!2],b[S!max]]]],a[S!2],b[S!∞],w[S!‖[S!∇[S!ν[S!‖]]]]],a[S!2]]]]]"
        match_indices = [(67, 73), (104, 141)]
        result_path, result_num_siblings = get_path_to_match(match_indices, doc_slt_str)
        self.assertEqual(result_path,'nnun')
        self.assertEqual(result_num_siblings,0)

    def testEoLSymbolFormatted(self):
        doc_slt_str = "[V!v¡b[∈¡[V!X¡f,b[V!h¡]]],b[V!h¡]]"
        match_indices = [(9, 14), (14, 23)]
        result_path, result_num_siblings = get_path_to_match(match_indices, doc_slt_str)
        self.assertEqual(result_path,'nn')
        self.assertEqual(result_num_siblings,0)

    def testShortFormattedNested(self):
        doc_slt_str = "[(¡[V!σ¡[V!u¡b[&comma;¡[V!v¡b[)¡[+¡[(¡[V!ν¡b[V!∇¡[V!u¡b[&comma;¡[V!∇¡[V!v¡b[)¡[−¡[(¡[V!∇¡[V!u¡b[V!∇¡[V!ν¡[&comma;¡[V!v¡b[)¡[−¡[(¡[V!p¡[&comma;¡[V!∇¡[⋅¡[V!v¡b[)¡[=¡[(¡[V!f¡b[&comma;¡[V!v¡b[)¡[&comma;¡[(¡[V!q¡[&comma;¡[V!∇¡[⋅¡[V!u¡b[)¡[+¡[V!δ¡[&lsqb;¡[(¡[V!∇¡[V!q¡[&comma;¡[V!∇¡[V!p¡[+¡[V!σ¡[V!u¡b[−¡[N!2¡[V!∇¡[V!u¡b[V!∇¡[V!ν¡[)¡[+¡[M!1x1[&rsqb;¡[=¡[V!δ¡[(¡[V!f¡b[&comma;¡[V!∇¡[V!q¡[)¡],b[V!h¡]]]]]]]]],u[V!Γ¡],w[(¡[V!∇¡[V!q¡[×¡[V!n¡b[&comma;¡[V!ν¡[V!∇¡[×¡[V!u¡b[)¡],b[V!h¡]]]]]]]],b[V!h¡]]]]]]]]],b[V!h¡]],a[⊤¡]]]],b[V!h¡]]]],b[V!h¡]]]],b[V!h¡]]]]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]]]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]],a[⊤¡]]]]],b[V!h¡]]]],b[V!h¡]]]]]]],b[V!h¡]]],b[V!h¡]]]]"
        match_indices = [(100, 105), (622, 623)]
        result_path, result_num_siblings = get_path_to_match(match_indices, doc_slt_str)
        self.assertEqual(result_path,'nnnnnnnnnnnnnnnnnnnn')
        self.assertEqual(result_num_siblings,0)
        match_indices = [(319, 324), (493, 494)]
        result_path, result_num_siblings = get_path_to_match(match_indices, doc_slt_str)
        self.assertEqual(result_path,'nnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnn')
        self.assertEqual(result_num_siblings,0)
        match_indices = [(441, 446), (475, 476)]
        result_path, result_num_siblings = get_path_to_match(match_indices, doc_slt_str)
        self.assertEqual(result_path,'nnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnwnnnnnn')
        self.assertEqual(result_num_siblings,0)

    def testMultipleSiblings(self):
        doc_slt_str = "[(¡[V!σ¡[V!u¡b[&comma;¡[V!v¡b[)¡[+¡[(¡[V!ν¡b[V!∇¡[V!u¡b[&comma;¡[V!∇¡[V!v¡b[)¡[−¡[(¡[V!∇¡[V!u¡b[V!∇¡[V!ν¡[&comma;¡[V!v¡b[)¡[−¡[(¡[V!p¡[&comma;¡[V!∇¡[⋅¡[V!v¡b[)¡[=¡[(¡[V!f¡b[&comma;¡[V!v¡b[)¡[&comma;¡[(¡[V!q¡[&comma;¡[V!∇¡[⋅¡[V!u¡b[)¡[+¡[V!δ¡[&lsqb;¡[(¡[V!∇¡[V!q¡[&comma;¡[V!∇¡[V!p¡[+¡[V!σ¡[V!u¡b[−¡[N!2¡[V!∇¡[V!u¡b[V!∇¡[V!ν¡[)¡[+¡[M!1x1[&rsqb;¡[=¡[V!δ¡[(¡[V!f¡b[&comma;¡[V!∇¡[V!q¡[)¡],b[V!h¡]]]]]]]]],u[V!Γ¡],w[(¡[V!∇¡[V!q¡[×¡[V!n¡b[&comma;¡[V!ν¡[V!∇¡[×¡[V!u¡b[)¡],b[V!h¡]]]]]]]],b[V!h¡]]]]]]]]],b[V!h¡]],a[⊤¡]]]],b[V!h¡]]]],b[V!h¡]]]],b[V!h¡]]]]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]]]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]]]]],b[V!h¡]],a[⊤¡]]]]],b[V!h¡]]]],b[V!h¡]]]]]]],b[V!h¡]]],b[V!h¡]]]]"
        # query_pattern = "[V!∇¡[V!v¡b[)¡[−¡,?]],b[V!h¡]]]"
        match_indices = [(64, 81), (641, 653)]
        result_path, result_num_siblings = get_path_to_match(match_indices, doc_slt_str)
        self.assertEqual(result_path,'nnnnnnnnnnnn')
        self.assertEqual(result_num_siblings,3)

class TestSubMathSymbolByPath(TestBase):
    def setUp(self):
        self.debug = True

    def tearDown(self):
        pass

    def testSingleSymbol(self):
        file_doc = os.path.join(os.getcwd(), TESTFILES_DIR, "test_slt_doc.xml")
        mathml_doc = self.loadFile(file_doc)
        doc_slt = get_slt_from_mathml(mathml_doc, as_string=False)
        path = 'nnun'
        sub_mathsymbol = get_submathsymbol_by_path(path, doc_slt)
        self.assertEqual(sub_mathsymbol, doc_slt.next.next.under.next)
        match_mathml = sub_mathsymbol.mathml
        self.assertEqual(len(match_mathml), 1)
        expected_id = "msubsup_15"
        self.assertEqual(match_mathml[0].attrib['id'],expected_id)

    def testSiblingSymbols(self):
        file_doc = os.path.join(os.getcwd(), TESTFILES_DIR, "test_slt_doc.xml")
        mathml_doc = self.loadFile(file_doc)
        doc_slt = get_slt_from_mathml(mathml_doc, as_string=False)
        path = 'nnunnn'
        sub_mathsymbol = get_submathsymbol_by_path(path, doc_slt)
        self.assertEqual(sub_mathsymbol,doc_slt.next.next.under.next.next.next)
        match_mathml = sub_mathsymbol.mathml
        self.assertEqual(len(match_mathml), 1)
        expected_id = "mi_991"
        self.assertEqual(match_mathml[0].attrib['id'], expected_id)


class TestStructreAndTagsFomString(TestBase):
    def setUp(self):
        self.debug = True

    def tearDown(self):
        pass

    def testDoc(self):
        doc_slt_str = "[V!δ[≤[F![&comma;],o[V!ν[V!h[/[N!12]],a[N!2]],b[V!min]],u[V!h[M!1x1[+[V!C[V!ν,a[N!2],b[V!max]]]],o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]],a[N!2]]]]]"
        results = MathSymbol.get_structure_and_tags_from_string(doc_slt_str)
        expected_results = {
            'tag': 'V!δ',
            'next': {
                'tag': '≤',
                'next': {
                    'tag': 'F!',
                    'next': { 'tag': '&comma;' },
                    'over': {
                        'tag': 'V!ν',
                        'next': {
                            'tag': 'V!h',
                            'next': {
                                'tag': '/',
                                'next': {
                                    'tag': 'N!12'
                                }
                            },
                            'above': { 'tag': 'N!2' }
                        },
                        'below': { 'tag': 'V!min' }
                    },
                    'under': {
                        'tag': 'V!h',
                        'next': {
                            'tag': 'M!1x1',
                            'next': {
                                'tag': '+',
                                'next': {
                                    'tag': 'V!C',
                                    'next': {
                                        'tag': 'V!ν',
                                        'above': { 'tag': 'N!2' },
                                        'below': { 'tag': 'V!max' }
                                    }
                                }
                            },
                            'over': {'tag': 'N!2'},
                            'under': {'tag': '∞'},
                            'within': {
                                'tag': '‖',
                                'next': {
                                    'tag': 'V!∇',
                                    'next': {
                                        'tag': 'V!ν',
                                        'next': {'tag': '‖'}
                                    }
                                }
                            }
                        },
                        'above': {'tag': 'N!2'}
                    }
                }
            }
        }
        self.log(results)
        self.assertEqual(results,expected_results)

    def testPattern(self):
        pattern_str = "[M!1x1,?,o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]]"
        results = MathSymbol.get_structure_and_tags_from_string(pattern_str)
        expected_results = {
            'tag': 'M!1x1',
            'next': None,
            'over': {'tag': 'N!2'},
            'under': {'tag': '∞'},
            'within': {
                'tag': '‖',
                'next': {
                    'tag': 'V!∇',
                    'next': {
                        'tag': 'V!ν',
                        'next': {
                            'tag': '‖'
                        }
                    }
                }
            }
        }
        self.log(results)
        self.assertEqual(results,expected_results)

    def testPattern2(self):
        pattern_str = "[M!1x1[V!h],o[N!2],u[∞],w[‖[V!∇[V!ν,?]]]]"
        results = MathSymbol.get_structure_and_tags_from_string(pattern_str)
        expected_results = {
            'tag': 'M!1x1',
            'next': {'tag': 'V!h'},
            'over': {'tag': 'N!2'},
            'under': {'tag': '∞'},
            'within': {
                'tag': '‖',
                'next': {
                    'tag': 'V!∇',
                    'next': {
                        'tag': 'V!ν',
                        'next': None
                    }
                }
            }
        }
        self.log(results)
        self.assertEqual(results,expected_results)

    def testPattern3(self):
        pattern_str = "[M!1x1[V!h],o[N!2],u[∞],w[‖[V!∇,?,b[V!ν[‖]]]]]"
        results = MathSymbol.get_structure_and_tags_from_string(pattern_str)
        expected_results = {
            'tag': 'M!1x1',
            'next': {'tag': 'V!h'},
            'over': {'tag': 'N!2'},
            'under': {'tag': '∞'},
            'within': {
                'tag': '‖',
                'next': {
                    'tag': 'V!∇',
                    'next': None,
                    'below': {
                        'tag': 'V!ν',
                        'next': {'tag': '‖'}
                    }
                }
            }
        }
        self.log(results)
        self.assertEqual(results,expected_results)

class TestSegmentDocSLTWithQuerySLTs(TestBase):
    def setUp(self):
        self.debug = True

    def tearDown(self):
        pass

    def test1(self):
        doc_slt_str = "[V!δ[≤[F![&comma;],o[V!ν[V!h[/[N!12]],a[N!2]],b[V!min]],u[V!h[M!1x1[+[V!C[V!ν,a[N!2],b[V!max]]]],o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]],a[N!2]]]]]"
        query_slts_list = [
            "[M!1x1,o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]]",
            "[/[N!12]]",
            "[‖[V!∇[V!ν[‖]]]]",
            "[V!δ]"
        ]
        doc_slt = MathSymbol.fromstring(doc_slt_str)
        segment_doc_slt_with_query_slts_list(query_slts_list, doc_slt)
        results = doc_slt.tostring(include_equivalence_ids_list = True)
        expected_results = "[V!δ::3.0.0::[≤::::[F!::::[&comma;::::],o[V!ν::::[V!h::::[/::1.0.0::[N!12::1.0.1::]],a[N!2::::]],b[V!min::::]],u[V!h::::[M!1x1::0.0.0::[+::::[V!C::::[V!ν::::,a[N!2::::],b[V!max::::]]]],o[N!2::0.0.1::],u[∞::0.0.2::],w[‖::0.0.3:2.0.0::[V!∇::0.0.4:2.0.1::[V!ν::0.0.5:2.0.2::[‖::0.0.6:2.0.3::]]]]],a[N!2::::]]]]]"
        self.log(results)
        self.assertEqual(results,expected_results)

    def test2(self):
        doc_slt_str = "[V!δ[≤[F![&comma;],o[V!ν[V!h[/[N!12]],a[N!2]]],u[V!h[M!1x1[+[V!C[V!ν]]],o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]],a[N!2]]]]]"
        query_slts_list = [
            "[M!1x1,o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]]",
            "[/[N!12]]",
            "[‖[V!∇[V!ν[‖]]]]",
            "[V!δ]",
            "[V!ν]"
        ]
        doc_slt = MathSymbol.fromstring(doc_slt_str)
        segment_doc_slt_with_query_slts_list(query_slts_list, doc_slt)
        results = doc_slt.tostring(include_equivalence_ids_list = True)
        expected_results = "[V!δ::3.0.0::[≤::::[F!::::[&comma;::::],o[V!ν::4.0.0::[V!h::::[/::1.0.0::[N!12::1.0.1::]],a[N!2::::]]],u[V!h::::[M!1x1::0.0.0::[+::::[V!C::::[V!ν::4.1.0::]]],o[N!2::0.0.1::],u[∞::0.0.2::],w[‖::0.0.3:2.0.0::[V!∇::0.0.4:2.0.1::[V!ν::0.0.5:2.0.2:4.2.0::[‖::0.0.6:2.0.3::]]]]],a[N!2::::]]]]]"
        self.log(results)
        self.assertEqual(results,expected_results)

class TestSingleMacroInMathML(TestBase):
    def setUp(self):
        self.debug = True

    def tearDown(self):
        pass

    def test1(self):
        file_doc = os.path.join(os.getcwd(), TESTFILES_DIR, "test_slt_doc.xml")
        mathml_doc = self.loadFile(file_doc)
        doc_slt, pmml = get_slt_from_mathml(mathml_doc, as_string=False, ignore_formatting=True, output_pmml=True, unify_symbol_tags=False)
        query_slts_list = [
            "[M!1x1,o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]]",
            "[/[N!12]]",
            "[‖[V!∇[V!ν[‖]]]]",
            "[V!δ]",
            "[V!ν]"
        ]
        segment_doc_slt_with_query_slts_list(query_slts_list, doc_slt)
        result = apply_single_macro_in_mathml('1.0', doc_slt, pmml)
        self.log(result)
        self.assertIn('<mi id="mo_2-mn_2">::Macro:1.0::</mi>', result)
        self.assertNotIn('<mo id="mo_2" stretchy="false">', result)
        self.assertNotIn('<mn id="mn_2">12</mn>', result)

class TestMacrosInMathML(TestBase):
    def setUp(self):
        self.debug = True

    def tearDown(self):
        pass

    def test1(self):
        file_doc = os.path.join(os.getcwd(), TESTFILES_DIR, "test_slt_doc.xml")
        mathml_doc = self.loadFile(file_doc)
        doc_slt, pmml = get_slt_from_mathml(mathml_doc, as_string=False, ignore_formatting=True, output_pmml=True, unify_symbol_tags=False)
        query_slts_list = [
            "[M!1x1,o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]]",
            "[/[N!12]]",
            "[‖[V!∇[V!ν[‖]]]]",
            "[V!δ]",
            "[V!ν]"
        ]
        segment_doc_slt_with_query_slts_list(query_slts_list, doc_slt)
        result_mathml, result_conflicted_macro_ids = apply_all_macros_in_mathml(doc_slt, pmml)
        self.log(result_mathml)
        self.log(result_conflicted_macro_ids)
        self.assertIn('<mi id="mi_984">::Macro:3.0::</mi>', result_mathml)
        self.assertIn('<mi id="mo_2-mn_2">::Macro:1.0::</mi>', result_mathml)
        self.assertIn('<mi id="msubsup_15">::Macro:0.0::</mi>', result_mathml)
        self.assertNotIn('<mi id="mi_984">δ</mi>', result_mathml)
        self.assertNotIn('<mo id="mo_2" stretchy="false">', result_mathml)
        self.assertNotIn('<mn id="mn_2">12</mn>', result_mathml)
        self.assertNotIn('<msubsup id="msubsup_15">', result_mathml)
        self.assertNotIn('<mo id="mo_3" stretchy="false">‖</mo>', result_mathml)
        self.assertNotIn('<mi mathvariant="normal" id="mi_989">∇</mi>', result_mathml)
        self.assertNotIn('<mi id="mi_990" mathvariant="bold">ν</mi>', result_mathml)
        self.assertNotIn('<mo id="mo_4" stretchy="false">‖</mo>', result_mathml)
        self.assertNotIn('<mo id="mo_5">∞</mo>', result_mathml)
        self.assertNotIn('<mn id="mn_4">2</mn>', result_mathml)
        self.assertEqual(result_conflicted_macro_ids, set(['2.0', '4.0']))

    def test2(self):
        file_doc = os.path.join(os.getcwd(), TESTFILES_DIR, "test_slt_doc.xml")
        mathml_doc = self.loadFile(file_doc)
        doc_slt, pmml = get_slt_from_mathml(mathml_doc, as_string=False, ignore_formatting=True, output_pmml=True, unify_symbol_tags=False)
        query_slts_list = [
            "[M!1x1,o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]]",
            "[/[N!12]]",
            "[‖[V!∇[V!ν[‖]]]]",
            "[V!δ]",
            "[V!ν]"
        ]
        segment_doc_slt_with_query_slts_list(query_slts_list, doc_slt)
        result_mathml, result_conflicted_macro_ids = apply_all_macros_in_mathml(doc_slt, pmml, macros_to_ignore=['2.0','4.0'])
        self.log(result_mathml)
        self.log(result_conflicted_macro_ids)
        self.assertIn('<mi id="mi_984">::Macro:3.0::</mi>', result_mathml)
        self.assertIn('<mi id="mo_2-mn_2">::Macro:1.0::</mi>', result_mathml)
        self.assertIn('<mi id="msubsup_15">::Macro:0.0::</mi>', result_mathml)
        self.assertNotIn('<mi id="mi_984">δ</mi>', result_mathml)
        self.assertNotIn('<mo id="mo_2" stretchy="false">', result_mathml)
        self.assertNotIn('<mn id="mn_2">12</mn>', result_mathml)
        self.assertNotIn('<msubsup id="msubsup_15">', result_mathml)
        self.assertNotIn('<mo id="mo_3" stretchy="false">‖</mo>', result_mathml)
        self.assertNotIn('<mi mathvariant="normal" id="mi_989">∇</mi>', result_mathml)
        self.assertNotIn('<mi id="mi_990" mathvariant="bold">ν</mi>', result_mathml)
        self.assertNotIn('<mo id="mo_4" stretchy="false">‖</mo>', result_mathml)
        self.assertNotIn('<mo id="mo_5">∞</mo>', result_mathml)
        self.assertNotIn('<mn id="mn_4">2</mn>', result_mathml)
        self.assertEqual(result_conflicted_macro_ids, set())

    def test3(self):
        file_doc = os.path.join(os.getcwd(), TESTFILES_DIR, "test_slt_doc.xml")
        mathml_doc = self.loadFile(file_doc)
        doc_slt, pmml = get_slt_from_mathml(mathml_doc, as_string=False, ignore_formatting=True, output_pmml=True, unify_symbol_tags=False)
        query_slts_list = [
            "[M!1x1,o[N!2],u[∞],w[‖[V!∇[V!ν[‖]]]]]",
            "[/[N!12]]",
            "[‖[V!∇[V!ν[‖]]]]",
            "[V!δ]",
            "[V!ν]"
        ]
        segment_doc_slt_with_query_slts_list(query_slts_list, doc_slt)
        result_mathml, result_conflicted_macro_ids = apply_all_macros_in_mathml(doc_slt, pmml, macros_to_ignore=['0.0'])
        self.log(result_mathml)
        self.log(result_conflicted_macro_ids)
        self.assertIn('<mi id="mi_984">::Macro:3.0::</mi>', result_mathml)
        self.assertIn('<mi id="mo_2-mn_2">::Macro:1.0::</mi>', result_mathml)
        self.assertIn('<mi id="mo_3-mi_989-mi_990-mo_4">::Macro:2.0::</mi>', result_mathml)
        self.assertNotIn('<mi id="mi_984">δ</mi>', result_mathml)
        self.assertNotIn('<mo id="mo_2" stretchy="false">', result_mathml)
        self.assertNotIn('<mn id="mn_2">12</mn>', result_mathml)
        self.assertNotIn('<mo id="mo_3" stretchy="false">‖</mo>', result_mathml)
        self.assertNotIn('<mi mathvariant="normal" id="mi_989">∇</mi>', result_mathml)
        self.assertNotIn('<mi id="mi_990" mathvariant="bold">ν</mi>', result_mathml)
        self.assertNotIn('<mo id="mo_4" stretchy="false">‖</mo>', result_mathml)
        self.assertEqual(result_conflicted_macro_ids, set(['4.0']))

    def testSubSup(self):
        file_doc = os.path.join(os.getcwd(), TESTFILES_DIR, "test_slt_doc.xml")
        mathml_doc = self.loadFile(file_doc)
        doc_slt, pmml = get_slt_from_mathml(mathml_doc, as_string=False, ignore_formatting=True, output_pmml=True, unify_symbol_tags=False)
        query_slts_list = [
            "[V!h,a[N!2]]"
        ]
        segment_doc_slt_with_query_slts_list(query_slts_list, doc_slt)
        result_mathml, result_conflicted_macro_ids = apply_all_macros_in_mathml(doc_slt, pmml)
        self.log(result_mathml)
        self.log(result_conflicted_macro_ids)
        self.assertIn('<mi id="msup_95">::Macro:0.0::</mi>', result_mathml)
        self.assertIn('<mi id="msup_96">::Macro:0.1::</mi>', result_mathml)
        self.assertNotIn('<msup id="msup_95">', result_mathml)
        self.assertNotIn('<mi id="mi_987">h</mi>', result_mathml)
        self.assertNotIn('<mn id="mn_1">2</mn>', result_mathml)
        self.assertNotIn('<msup id="msup_96">', result_mathml)
        self.assertNotIn('<mi id="mi_988">h</mi>', result_mathml)
        self.assertNotIn('<mn id="mn_3">2</mn>', result_mathml)
        self.assertEqual(result_conflicted_macro_ids, set())

class TestCleanEmptySubSup(TestBase):
    def setUp(self):
        self.debug = True

    def tearDown(self):
        pass

    def testEmptySub(self):
        mathml = """<math altimg="si71.svg">
                        <mrow>
                            <mi id="mi_984">δ</mi>
                            <msub id="msub_259">
                                <mrow>
                                </mrow>
                                <mrow>
                                </mrow>
                            </msub>
                        </mrow>
                    </math>"""
        parser = ET.XMLParser(encoding="utf-8")
        root = ET.fromstring(mathml, parser=parser)
        root = clean_empty_sub_sup(root)
        result = ET.tostring(root, encoding='unicode')
        self.log(result)
        self.assertIn('<mi id="mi_984">δ</mi>', result)
        self.assertNotIn('<msub id="msub_259">', result)


if __name__ == "__main__":
    # import sys;sys.argv = ['', 'Test.testName']
    unittest.main()
