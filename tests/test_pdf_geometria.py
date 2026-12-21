import unittest

from src.translation_project.pdf import geometry


class GeometriaPDF(unittest.TestCase):
    def test_creditos_invertidos_e_rodape(self):
        rows = [
            (1, (20, 10, 180, 25), (1, 0), "Title"),
            (2, (10, 40, 70, 50), (1, 0), "A"),
            (3, (120, 40, 180, 50), (1, 0), "B"),
            (4, (120, 52, 180, 62), (1, 0), "B1"),
            (5, (10, 52, 70, 62), (1, 0), "A1"),
            (6, (90, 185, 98, 195), (1, 0), "1"),
        ]
        result = geometry(200, 200, rows)
        self.assertEqual(result["crossing"], [1])
        self.assertEqual(result["order_checks"], [[5, 4]])
        self.assertEqual(result["columns"], [[2, 5], [3, 4]])
        self.assertEqual(result["column_pairs"], [[[2, 5], [3, 4]]])
        self.assertEqual(result["footer"], [6])
        self.assertEqual([r[0] for r in rows], list(range(1, 7)))

    def test_direcao_sem_colunas(self):
        rows = [(12, (10, 15, 50, 23), (1, 0), "قمر 72"),
                (13, (20, 20, 32, 60), (0, 1), "X"),
                (14, (10, 30, 50, 40), (1, 0), "A\u2067B")]
        self.assertEqual(geometry(100, 100, rows), {"bidi": [12, 14], "rotated": [13]})

    def test_colunas_desalinhadas(self):
        rows = [(i, (x, y, x + 25, y + 10), (1, 0), "X")
                for i, x, y in [(1, 10, 20), (2, 60, 27), (3, 10, 40), (4, 60, 47)]]
        self.assertEqual(geometry(100, 100, rows), {"columns": [[1, 3], [2, 4]]})
