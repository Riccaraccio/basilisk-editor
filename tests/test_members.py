#!/usr/bin/env python3
"""Unit tests (no qcc needed): struct members in the scanner, and member
completion, hover and go to definition (`opt.`, `p->`, `T.x.`, and the
attributes of scalars, `f.inverse`)."""
import json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "server"))
import basilisk_lsp as b  # noqa: E402

# A stand-in for Basilisk's common.h, so results don't depend on whether
# Basilisk is installed.
COMMON = '''typedef struct { int i; } scalar;
typedef struct {
  scalar x;
#if dimension > 1
  scalar y;
#endif
} vector;
typedef struct { vector x, y; } tensor;
typedef struct {
  char * name;
  vector v;
} _Attributes;
'''

# Not included by MAIN: its attribute must not be offered.
OTHER = '''attribute {
  double sigma;
}
'''

LIB = '''/** Solver options. */
typedef struct {
  int nsteps;      // number of steps
  double tol, * w;
  void (* hook) (int);
} opts;

struct inner { double a; };
typedef struct outer { struct inner in; opts o[2]; } outer;
typedef struct outer outer_t;

opts default_options (void);
opts gopt;

attribute {
  bool inverse;    // the phase is 1 - f
}
'''

MAIN = '''#include "lib.h"

vector u[];
scalar f[];

void f (outer_t * po, int n1)
{
  opts opt = default_options();
  outer w, * pw = &w;
  tensor T;
  opt.
  gopt.
  po->
  po->in.
  w.o[0].
  pw->o[1].
  u.
  T.x.
  f.
  u.x.
  f.v.
  y = f.inverse;
  n1.
  unknown.
  y = n1 >
  x = opt.nsteps + po->in.a;
}

void g (void)
{
  opt.
}
'''


class Scanner(unittest.TestCase):
    def test_members(self):
        fi = b.scan(LIB, "/x/lib.h")
        m = {s.name: s for s in fi.structs["opts"]}
        self.assertEqual(list(m), ["nsteps", "tol", "w", "hook"])
        self.assertEqual(m["nsteps"].sig, "int nsteps")
        self.assertEqual(m["nsteps"].doc, "number of steps")
        self.assertEqual(m["w"].ftype, "double *")
        lines = LIB.split("\n")
        for s in m.values():
            self.assertEqual(lines[s.line][s.col:s.col + len(s.name)], s.name)
        self.assertEqual([s.name for s in fi.structs["outer"]], ["in", "o"])
        self.assertEqual(fi.structs["inner"][0].name, "a")
        self.assertEqual(fi.aliases["outer_t"], "outer")
        self.assertNotIn("nsteps", {s.name for s in fi.symbols})   # not globals

    def test_attribute_block(self):
        fi = b.scan(LIB, "/x/lib.h")
        self.assertEqual([s.name for s in fi.structs[b.ATTRIBUTES]], ["inverse"])
        self.assertNotIn("inverse", {s.name for s in fi.symbols})

    def test_preprocessor_lines_in_body(self):
        fi = b.scan(COMMON, "/x/common.h")
        self.assertEqual([s.name for s in fi.structs["vector"]], ["x", "y"])
        self.assertEqual(fi.structs["tensor"][1].ftype, "vector")


class Completion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.mkdtemp()
        root = os.path.join(tmp, "basilisk", "src")
        case = os.path.join(tmp, "case")
        os.makedirs(root)
        os.makedirs(case)
        for d, name, text in ((root, "common.h", COMMON), (case, "lib.h", LIB),
                              (case, "other.h", OTHER)):
            with open(os.path.join(d, name), "w") as f:
                f.write(text)
        with open(os.path.join(case, b.PROJECT_FILE), "w") as f:
            json.dump({"basiliskPath": root, "useMakefile": False}, f)
        cls.uri = b.path_to_uri(os.path.join(case, "main.c"))
        cls.server = b.Server()
        cls.server.docs[cls.uri] = {"text": MAIN, "version": 1}
        cls.lines = MAIN.split("\n")

    def at(self, text, nth=0, end=True):
        found = [i for i, l in enumerate(self.lines) if l.strip() == text or
                 (not end and text in l)]
        ln = found[nth]
        line = self.lines[ln]
        col = len(line.rstrip()) if end else line.index(text) + len(text) - 1
        return {"textDocument": {"uri": self.uri}, "position": {"line": ln, "character": col}}

    def labels(self, text, nth=0, trigger=None):
        p = self.at(text, nth)
        if trigger:
            p["context"] = {"triggerKind": 2, "triggerCharacter": trigger}
        r = self.server.on_textDocument_completion(p)
        return [i["label"] for i in r["items"]]

    def test_local_and_global(self):
        self.assertEqual(self.labels("opt."), ["nsteps", "tol", "w", "hook"])
        self.assertEqual(self.labels("gopt."), ["nsteps", "tol", "w", "hook"])

    def test_pointers_typedefs_and_chains(self):
        self.assertEqual(self.labels("po->", trigger=">"), ["in", "o"])
        self.assertEqual(self.labels("po->in."), ["a"])
        self.assertEqual(self.labels("w.o[0]."), ["nsteps", "tol", "w", "hook"])
        self.assertEqual(self.labels("pw->o[1]."), ["nsteps", "tol", "w", "hook"])

    def test_basilisk_types(self):
        self.assertEqual(self.labels("u."), ["x", "y"])
        self.assertEqual(self.labels("T.x."), ["x", "y"])

    def test_greater_than_is_not_an_arrow(self):
        self.assertEqual(self.labels("y = n1 >", trigger=">"), [])

    def test_scalar_attributes(self):
        # `i`, then _Attributes, then the included `attribute` blocks.
        # MAIN's function is also called f: `void f (...)` declares no variable.
        attrs = ["i", "name", "v", "inverse"]
        self.assertEqual(self.labels("f."), attrs)
        self.assertEqual(self.labels("u.x."), attrs)    # a vector's component
        self.assertEqual(self.labels("f.v."), ["x", "y"])

    def test_attribute_hover_and_definition(self):
        p = self.at("f.inverse", end=False)
        h = self.server.on_textDocument_hover(p)["contents"]["value"]
        self.assertIn("bool inverse", h)
        self.assertIn("the phase is 1 - f", h)
        d = self.server.on_textDocument_definition(p)
        self.assertTrue(d[0]["uri"].endswith("/lib.h"))
        self.assertEqual(LIB.split("\n")[d[0]["range"]["start"]["line"]].strip(),
                         "bool inverse;    // the phase is 1 - f")

    def test_no_members(self):
        self.assertEqual(self.labels("n1."), [])

    def test_unknown_name_offers_components(self):
        self.assertEqual(self.labels("unknown."), ["x", "y", "z"])

    def test_local_of_another_function_is_not_used(self):
        # `opt` in g() is undeclared there: components, not opts' members
        self.assertEqual(self.labels("opt.", nth=1), ["x", "y", "z"])

    def test_documentation(self):
        r = self.server.on_textDocument_completion(self.at("opt."))
        it = self.server.on_completionItem_resolve(r["items"][0])
        self.assertEqual(it["detail"], "int nsteps")
        self.assertEqual(it["documentation"]["value"], "number of steps")

    def test_hover_and_definition(self):
        p = self.at("opt.nsteps", end=False)
        h = self.server.on_textDocument_hover(p)["contents"]["value"]
        self.assertIn("int nsteps", h)
        self.assertIn("number of steps", h)
        d = self.server.on_textDocument_definition(p)
        self.assertEqual(len(d), 1)
        self.assertTrue(d[0]["uri"].endswith("/lib.h"))
        self.assertEqual(d[0]["range"]["start"]["line"], 2)
        # `in` is also a Basilisk keyword: the member's docs win
        h = self.server.on_textDocument_hover(self.at("po->in", end=False))["contents"]["value"]
        self.assertIn("struct inner in", h)
        self.assertNotIn("Iterates", h)


if __name__ == "__main__":
    unittest.main(verbosity=2)
