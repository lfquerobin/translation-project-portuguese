"""A revisão adicional exige evidências próprias, inclusive quando o texto fica igual."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.translation_project.arquivos import hashes_arquivo, json_texto
from src.translation_project.registro import calcular_status
from src.translation_project.validacao import validar_entrega
from test_registro import projeto_revisado


class RevisaoFinal(unittest.TestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.raiz = Path(pasta.name)
        self.dados, self.texto, self.fonte = projeto_revisado(self.raiz)
        self.u = self.dados["unidades"][0]
        self.final = self.u["revisao_final"]
        self.anterior = self.raiz / self.final["arquivo_anterior"]
        self.u["volume"] = "V"
        self.dados["volumes"] = [{"id": "V"}]

    def conferir(self, esperado):
        inicial = deepcopy(self.dados)
        estado = calcular_status(self.dados, self.raiz)
        linha, = estado["unidades"]
        self.assertEqual(linha["revisao_final"], esperado)
        self.assertEqual(linha["estado"] == "revisada_edicao_trabalho", esperado == "concluida")
        self.assertEqual(estado["volumes"][0]["revisadas"], int(esperado == "concluida"))
        self.assertEqual(self.dados, inicial)

    def test_ausente_e_legado(self):
        self.u.pop("revisao_final")
        self.conferir("pendente")
        self.dados["schema_local"] = 1
        (self.raiz / "projeto.json").write_text(json_texto(self.dados), encoding="utf8")
        self.conferir("pendente")
        _, achados = validar_entrega(self.dados, self.raiz, "V")
        self.assertIn("VOLUME_PENDENTE", {a.codigo for a in achados})

    def test_cadastro_nativo_nao_herda_dispensa_do_adaptador(self):
        self.u.pop("revisao_final")
        self.u.pop("volume")
        self.dados.pop("volumes")
        self.dados["schema_local"] = 1
        self.u.update(revisoes={}, fontes_locais={})
        arquivo = self.raiz / "projeto.json"
        arquivo.write_text(json_texto(self.dados), encoding="utf8")
        linha, = calcular_status(self.dados, self.raiz)["unidades"]
        self.assertEqual(linha["revisao_final"], "pendente")
        self.assertEqual(linha["estado"], "em_trabalho")

    def test_interrompida_ou_parcial(self):
        for estado in ("pendente", "parcial", "interrompida"):
            self.final.update(estado=estado, motivo="Falta a segunda metade do diálogo.")
            self.conferir(estado)
            if estado != "pendente":
                self.final.pop("motivo")
                with self.assertRaises(ValueError):
                    calcular_status(self.dados, self.raiz)

    def test_rejeita_atalhos(self):
        correta = deepcopy(self.final)
        etapas = correta["etapas"]
        for dados in (dict(etapas=etapas[1:]), dict(etapas=etapas[::-1]), dict(etapas=etapas[:-1]),
                      dict(estado="inaplicavel"), dict(alteracoes=False), dict(alteracoes=1),
                      dict(alteracoes=-1), dict(modalidade="automatica"), dict(evidencias=[]),
                      dict(evidencias=["ok"]), dict(evidencias=["Sem alterações."]),
                      dict(arquivo_anterior=self.texto.name), dict(arquivo_anterior="../fora.md"),
                      dict(obrigatoria=False), dict(eventos={"extra": "teste"})):
            with self.subTest(dados=dados), self.assertRaises(ValueError):
                self.u["revisao_final"] = dict(correta, **dados)
                calcular_status(self.dados, self.raiz)
        for chave in correta:
            with self.subTest(chave=chave), self.assertRaises(ValueError):
                self.u["revisao_final"] = {k: v for k, v in correta.items() if k != chave}
                calcular_status(self.dados, self.raiz)

    def test_sem_emendas_e_com_emendas(self):
        self.conferir("concluida")
        self.anterior.write_bytes(b"Texto anterior.")
        self.conferir("desatualizada")
        self.final.update(modalidade="independente", hash_anterior=hashes_arquivo(self.anterior)[0],
                          alteracoes=1, evidencias=["Preservada a pergunta do segundo parágrafo."])
        self.conferir("concluida")
        self.anterior.unlink()
        self.conferir("desatualizada")

    def test_texto_e_fontes(self):
        for arquivo in (self.texto, self.fonte):
            antes = arquivo.read_bytes()
            arquivo.write_bytes(antes + b".")
            self.conferir("desatualizada")
            arquivo.write_bytes(antes)
        self.u["fontes"]["original"] = {"referencia": "Edição recuperada"}
        self.conferir("desatualizada")

    def test_vinculos(self):
        self.final["data"] = "2026-11-23"
        self.conferir("desatualizada")
        self.final["data"] = "2026-11-25"
        self.conferir("concluida")
        evento = self.u["historico"][-1]
        self.u["historico"].append(dict(evento, id="outro"))
        self.conferir("desatualizada")
        self.final["eventos"]["falantes"] = "outro"
        self.conferir("concluida")
        self.final["eventos"].pop("falantes")
        self.conferir("desatualizada")
