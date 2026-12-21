import unittest

from src.translation_project.integridade_md import comparar


class Markdown(unittest.TestCase):
    def test_rotulos(self):
        a = '[![Moon](img/mo(on).png "Light")](../a.md) [Moon][m]\n[m]: path'
        b = '[![Lua](img/mo(on).png "Luz")](../a.md) [Lua][m]\n[m]: path'
        self.assertEqual(comparar(a, b), [])
        for token in ("!", "mo(on)", "../a.md", "[m]: path", "[Lua][m]"):
            self.assertTrue(comparar(a, b.replace(token, "")), token)

    def test_html(self):
        a = '<a href="x"><img alt="Moon" src="moon.png"></a>'
        b = a.replace("Moon", "Lua")
        self.assertEqual(comparar(a, b), [])
        for token in ('src="moon.png"', 'href="x"', '</a>', b):
            self.assertTrue(comparar(a, b.replace(token, "")))
        self.assertTrue(comparar("<https://example.org>", "URL"))

    def test_codigo(self):
        for a in ("`print(1)`", "~~~py\nprint(1)\n~~~", "    print(1)", "<code>print(1)</code>"):
            self.assertTrue(comparar(a, a.replace("1", "2")))
        self.assertFalse(comparar("`[^1]`", "`[^1]`"))

    def test_notas(self):
        a = 'Moon[^1]\n\n[^1]: Light'
        b = 'Lua[^1]\n\n[^1]: Luz'
        self.assertFalse(comparar(a, b))
        self.assertTrue(comparar(a, "Lua"))
        self.assertTrue(comparar(a, b.replace("Luz", "")))
        for quebrado in ("[^1]", "[Moon][m]", "[Moon](#missing)"):
            self.assertTrue(comparar(quebrado, quebrado))

    def test_ancora(self):
        a = "# Tide\n[Moon](#tide)"
        self.assertTrue(comparar(a, a.replace("Tide", "Maré")))
        self.assertFalse(comparar(a, a.replace("Moon", "Lua")))
