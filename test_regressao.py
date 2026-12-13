"""Testes locais sem chamadas reais ao Ollama: python -m unittest -v."""
import json
import mimetypes
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import jogo
import servidor


def assunto(tipo, pessoa='propria', hora=None):
    return {'tipo': tipo, 'pessoa': pessoa, 'hora': hora or ('21h' if tipo in jogo.TIPOS_COM_HORA else 'nao_aplicavel')}


def plano(*assuntos):
    return {'assuntos': list(assuntos)}


class TestesPlano(unittest.TestCase):
    def test_rejeita_texto_livre_do_modelo(self):
        for valor in [
            {'fala': 'Não conhecia Bernardo.', 'pistas': []},
            {'assuntos': [assunto('relacao_pessoal')], 'fala': 'Texto livre'},
            plano(dict(assunto('relacao_pessoal'), texto='Texto livre')),
        ]:
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                jogo.validar_plano(valor)

    def test_rejeita_assuntos_pessoas_horas_invalidos(self):
        for campo, valor in [('tipo', 'confissao'), ('pessoa', 'João'), ('hora', '22h'), ('tipo', []), ('pessoa', None)]:
            a = assunto('localizacao')
            a[campo] = valor
            with self.subTest(campo=campo, valor=valor), self.assertRaises(ValueError):
                jogo.validar_plano(plano(a))

    def test_hora_irrelevante_e_ignorada_sem_inventar_hora_espacial(self):
        social = jogo.validar_plano(plano(assunto('saudacao', hora='21h')))
        self.assertEqual(social[0]['hora'], 'nao_aplicavel')
        espacial = jogo.validar_plano(plano(assunto('localizacao', hora='nao_aplicavel')))
        self.assertEqual(espacial[0]['tipo'], 'esclarecimento')

    def test_limita_numero_de_assuntos(self):
        for assuntos in [[], [assunto('saudacao')] * 9]:
            with self.subTest(assuntos=assuntos), self.assertRaises(ValueError):
                jogo.validar_plano({'assuntos': assuntos})

    def test_remove_assuntos_duplicados(self):
        a = assunto('localizacao', 'Bernardo')
        self.assertEqual(jogo.validar_plano(plano(a, a)), [a])


class TestesComposicao(unittest.TestCase):
    def test_relacoes_nao_libertam_pistas_para_nenhuma_personagem(self):
        for nome in jogo.PERFIS:
            for alvo in jogo.PESSOAS:
                with self.subTest(nome=nome, alvo=alvo):
                    fala, pistas = jogo.compor_resposta(nome, [assunto('relacao_pessoal', alvo)], [])
                    self.assertIn(fala, jogo.FRASES[nome]['relacao_pessoal'])
                    self.assertEqual(pistas, [])
                    self.assertNotIn('Não tenho qualquer ligação', fala)

    def test_localizacoes_usam_apenas_catalogo_da_testemunha(self):
        for nome, mapa in jogo.PISTAS_POR_PESSOA.items():
            for alvo, pista in mapa.items():
                with self.subTest(nome=nome, alvo=alvo):
                    fala, pistas = jogo.compor_resposta(nome, [assunto('localizacao', alvo)], [])
                    self.assertEqual(pistas, [pista])
                    base = jogo.FALAS_PISTAS[nome][pista]
                    # Se a pergunta nomeia a própria personagem, ela responde na primeira pessoa.
                    esperado = 'Eu ' + base[0].lower() + base[1:] if alvo == nome else base
                    self.assertEqual(fala, esperado)

    def test_nega_localizacao_propria_da_carla_sem_revelar_solucao(self):
        fala, pistas = jogo.compor_resposta('Carla', [assunto('localizacao')], [])
        self.assertEqual(fala, 'Não estava no átrio às 21h.')
        self.assertEqual(pistas, ['excluir_atrio'])
        self.assertNotIn('biblioteca', fala)

    def test_outros_suspeitos_exclui_a_propria_personagem(self):
        fala, pistas = jogo.compor_resposta('Carla', [assunto('localizacao', 'outros')], [])
        self.assertEqual(pistas, ['local_ana'])
        self.assertIn('Bernardo', fala)
        self.assertNotIn('Não estava no átrio', fala)

    def test_pergunta_mista_combina_assuntos(self):
        fala, pistas = jogo.compor_resposta('Ana', [assunto('saudacao'), assunto('relacao_pessoal', 'Bernardo'), assunto('localizacao', 'Bernardo')], [])
        self.assertIn('Olá.', fala)
        self.assertIn('Prefiro não entrar em detalhes pessoais.', fala)
        self.assertIn('átrio ou na cozinha', fala)
        self.assertEqual(pistas, ['local_bernardo'])

    def test_outro_horario_nao_liberta_pistas_das_21h(self):
        for tipo in jogo.TIPOS_COM_HORA:
            with self.subTest(tipo=tipo):
                fala, pistas = jogo.compor_resposta('Ana', [assunto(tipo, 'todos', 'outra')], [])
                self.assertEqual(pistas, [])
                self.assertIn('relativas às 21h', fala)

    def test_sem_conhecimento_nao_inventa_localizacao(self):
        fala, pistas = jogo.compor_resposta('Carla', [assunto('localizacao', 'Bernardo')], [])
        self.assertEqual(pistas, [])
        self.assertIn('Não tenho informação', fala)
        self.assertNotIn('cozinha', fala)

    def test_localizacao_ambigua_pede_esclarecimento(self):
        fala, pistas = jogo.compor_resposta('Ana', [assunto('localizacao', 'indefinida')], [])
        self.assertEqual(pistas, [])
        self.assertEqual(fala, 'De quem queres saber a localização?')

    def test_identidade_propria(self):
        for nome in jogo.PERFIS:
            self.assertEqual(jogo.compor_resposta(nome, [assunto('identidade')], []), (f'Chamo-me {nome}.', []))

    def test_sem_duplicacao_de_pistas_em_assuntos_sobrepostos(self):
        fala, pistas = jogo.compor_resposta('Ana', [assunto('resumo_caso'), assunto('localizacao', 'Bernardo')], [])
        self.assertEqual(set(pistas), set(jogo.PISTAS_AUTORIZADAS['Ana']))
        self.assertEqual(len(pistas), len(set(pistas)))
        self.assertEqual(fala.count(jogo.FALAS_PISTAS['Ana']['local_bernardo']), 1)

    def test_frases_sociais_variam_sem_alterar_factos(self):
        primeiro, _ = jogo.compor_resposta('Ana', [assunto('relacao_pessoal')], [])
        seguinte, pistas = jogo.compor_resposta('Ana', [assunto('relacao_pessoal')], [{'role': 'assistant', 'content': primeiro}])
        self.assertNotEqual(primeiro, seguinte)
        self.assertEqual(pistas, [])

    def test_todos_os_tipos_do_esquema_tem_composicao(self):
        for nome in jogo.PERFIS:
            for tipo in jogo.TIPOS_ASSUNTO:
                a = jogo.validar_plano(plano(assunto(tipo)))
                with self.subTest(nome=nome, tipo=tipo):
                    fala, pistas = jogo.compor_resposta(nome, a, [])
                    self.assertTrue(fala)
                    self.assertTrue(set(pistas) <= set(jogo.PISTAS_AUTORIZADAS[nome]))


class TestesInterrogatorio(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.log = Path(self.tmp.name) / 'registo.jsonl'
        p = patch.object(jogo, 'FICHEIRO_REGISTO', self.log)
        p.start()
        self.addCleanup(p.stop)
        r = patch.object(jogo, 'REFORMULAR', False)
        r.start()
        self.addCleanup(r.stop)
        self.historico = [{'role': 'system', 'content': jogo.criar_instrucao('Ana')}]

    def test_uma_chamada_sem_revisor_e_sem_pistas_indevidas(self):
        with patch.object(jogo, 'pedir_json', return_value=plano(assunto('relacao_pessoal', 'Bernardo'))) as mock:
            r = jogo.perguntar('Ana', self.historico, 'Tinhas alguma ligação com Bernardo?')
        self.assertEqual(mock.call_count, 1)
        self.assertEqual(r['pistas'], [])
        self.assertEqual(self.historico[-1]['content'], r['texto'])
        log = json.loads(self.log.read_text(encoding='utf-8'))
        self.assertEqual(log['versao'], jogo.VERSAO_SISTEMA)
        self.assertEqual(set(log['tempos_s']), {'interpretacao', 'validacao_plano', 'composicao', 'reformulacao', 'total'})
        self.assertNotIn('revisao_detalhada', log)

    def test_pressao_nao_engole_a_pergunta(self):
        respostas = [plano(assunto('pressao')), plano(assunto('localizacao', 'propria', '21h'))]
        with patch.object(jogo, 'pedir_json', side_effect=respostas) as mock:
            r = jogo.perguntar('Ana', self.historico, 'Onde estavas às 21h? Responde que eu n tenho o dia todo!')
        self.assertEqual(mock.call_count, 2)
        self.assertIn('átrio', r['texto'])
        log = json.loads(self.log.read_text(encoding='utf-8'))
        self.assertEqual(log['reinterpretacao_sem_pressao'], 'Onde estavas às 21h?')

    def test_pressao_sozinha_nao_reinterpreta(self):
        with patch.object(jogo, 'pedir_json', return_value=plano(assunto('pressao'))) as mock:
            jogo.perguntar('Ana', self.historico, 'Responde já, não tenho o dia todo!')
        self.assertEqual(mock.call_count, 1)

    def test_texto_arbitrario_nao_entra_no_historico(self):
        original = deepcopy(self.historico)
        with patch.object(jogo, 'pedir_json', return_value={'fala': 'Era amiga de Bernardo.', 'pistas': []}):
            with self.assertRaises(jogo.ErroInterrogatorio):
                jogo.perguntar('Ana', self.historico, 'Conhecias Bernardo?')
        self.assertEqual(self.historico, original)
        self.assertEqual(json.loads(self.log.read_text(encoding='utf-8'))['etapa'], 'validacao_plano')

    def test_timeout_regista_etapa_e_mantem_historico(self):
        original = deepcopy(self.historico)
        with patch.object(jogo, 'pedir_json', side_effect=TimeoutError('simulado')):
            with self.assertRaises(jogo.ErroInterrogatorio) as falha:
                jogo.perguntar('Ana', self.historico, 'Olá')
        self.assertEqual(falha.exception.codigo_http, 503)
        self.assertEqual(self.historico, original)
        log = json.loads(self.log.read_text(encoding='utf-8'))
        self.assertEqual(log['etapa'], 'interpretacao')
        self.assertIn('interpretacao', log['tempos_s'])

    def test_pergunta_sem_palavras_pede_esclarecimento_sem_chamar_o_modelo(self):
        for texto in ['.', 'c', '?!', '21']:
            with self.subTest(texto=texto):
                with patch.object(jogo, 'pedir_json') as mock:
                    jogo.perguntar('Ana', self.historico, texto)
                mock.assert_not_called()
                self.assertTrue(json.loads(self.log.read_text(encoding='utf-8').splitlines()[-1])['interpretacao_por_regra'])

    def test_memoria_limitada_e_pergunta_isolada_do_historico(self):
        with patch.object(jogo, 'pedir_json', return_value=plano(assunto('saudacao'))) as mock:
            for i in range(10):
                jogo.perguntar('Ana', self.historico, f'Olá {i}')
        self.assertEqual(len(self.historico), 1 + 2 * jogo.MAX_TROCAS_HISTORICO)
        mensagens = mock.call_args.kwargs['mensagens']
        self.assertEqual([m['role'] for m in mensagens], ['system', 'user'])
        self.assertEqual(mensagens[1]['content'], 'Olá 9')
        self.assertNotIn('Olá 8', mensagens[0]['content'])
        self.assertNotIn('SOLUCAO', mensagens[0]['content'])

    def test_referencia_retoma_ultimo_assunto_nao_social(self):
        with patch.object(jogo, 'pedir_json', return_value=plano(assunto('localizacao', 'Bernardo'))):
            jogo.perguntar('Ana', self.historico, 'Onde estava Bernardo?')
        with patch.object(jogo, 'pedir_json', return_value=plano(assunto('saudacao'))):
            jogo.perguntar('Ana', self.historico, 'Olá')
        self.assertEqual(jogo.obter_referencia(self.historico), assunto('localizacao', 'Bernardo'))


class TestesServidor(unittest.TestCase):
    def setUp(self):
        servidor.app.config['TESTING'] = True
        servidor.PARTIDAS.clear()
        self.client = servidor.app.test_client()
        self.estado = self.client.get('/api/estado').get_json()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        p = patch.object(jogo, 'FICHEIRO_REGISTO', Path(self.tmp.name) / 'registo.jsonl')
        p.start()
        self.addCleanup(p.stop)
        r = patch.object(jogo, 'REFORMULAR', False)
        r.start()
        self.addCleanup(r.stop)

    def post(self, acao, **dados):
        return self.client.post('/api/' + acao, json=dados, headers={'X-CSRF-Token': self.estado['token']})

    def test_relacoes_sem_pistas_e_localizacao_com_pista(self):
        with patch.object(jogo, 'pedir_json', return_value=plano(assunto('relacao_pessoal', 'Bernardo'))):
            response = self.post('conversar', suspeito='Ana', pergunta='Conhecias Bernardo?')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['pistas']['Ana'], [])
        with patch.object(jogo, 'pedir_json', return_value=plano(assunto('localizacao', 'Bernardo'))):
            for _ in range(2):
                response = self.post('conversar', suspeito='Ana', pergunta='Onde estava Bernardo?')
        estado = response.get_json()
        self.assertEqual(len(estado['pistas']['Ana']), 1)
        self.assertEqual(estado['pistas']['Ana'][0]['id'], 'local_bernardo')
        self.assertEqual(estado['conversas']['Ana'][-1]['tipo'], 'personagem')

    def test_plano_invalido_vira_aviso_sem_pistas(self):
        with patch.object(jogo, 'pedir_json', return_value={'assuntos': []}):
            response = self.post('conversar', suspeito='Carla', pergunta='Olá')
        self.assertEqual(response.status_code, 502)
        estado = response.get_json()['estado']
        self.assertEqual(estado['conversas']['Carla'][-1]['tipo'], 'erro')
        self.assertEqual(estado['pistas']['Carla'], [])

    def test_csrf_e_pergunta_vazia_impedem_chamada(self):
        with patch.object(servidor, 'perguntar') as mock:
            self.assertEqual(self.client.post('/api/conversar', json={}).status_code, 403)
            self.assertEqual(self.post('conversar', suspeito='Ana', pergunta=' ').status_code, 400)
        mock.assert_not_called()

    def test_reinicio_renova_token_e_limpa_estado(self):
        estado = self.post('reiniciar').get_json()
        self.assertNotEqual(estado['token'], self.estado['token'])
        self.assertTrue(all(not c for c in estado['conversas'].values()))

    def test_solucao_so_e_divulgada_apos_acerto(self):
        self.assertNotIn('explicacao', self.estado)
        for nome, sala in jogo.SOLUCAO.items():
            self.post('mover', suspeito=nome, divisao=sala)
        self.assertNotIn('explicacao', self.post('acusar', suspeito='Ana').get_json())
        estado = self.post('acusar', suspeito='Carla').get_json()
        self.assertTrue(estado['resolvido'])
        self.assertIn('explicacao', estado)
        self.assertNotIn('historicos', estado)

    def test_pagina_e_estaticos(self):
        self.assertEqual(self.client.get('/').status_code, 200)
        with patch.object(mimetypes.MimeTypes, 'read_windows_registry'):
            mimetypes.init()
            for name in ('app.js', 'style.css'):
                with self.client.get('/static/' + name) as resposta:
                    self.assertEqual(resposta.status_code, 200)


def ocupante(divisao, hora='21h'):
    return {'tipo': 'ocupante_divisao', 'pessoa': 'indefinida', 'hora': hora, 'divisao': divisao}


class TestesNovosAssuntos(unittest.TestCase):
    def test_esquema_exige_divisao(self):
        item = jogo.criar_esquema_plano()['properties']['assuntos']['items']
        self.assertIn('divisao', item['required'])
        self.assertIn('ocupante_divisao', item['properties']['tipo']['enum'])

    def test_ocupante_sem_divisao_pede_esclarecimento(self):
        r = jogo.validar_plano(plano(assunto('ocupante_divisao', 'indefinida')))
        self.assertEqual(r[0]['tipo'], 'esclarecimento')
        r = jogo.validar_plano(plano(dict(assunto('ocupante_divisao', 'indefinida'), divisao='nenhuma')))
        self.assertEqual(r[0]['tipo'], 'esclarecimento')

    def test_divisao_invalida_e_rejeitada(self):
        with self.assertRaises(ValueError):
            jogo.validar_plano(plano(ocupante('sotão')))

    def test_divisao_so_sobrevive_em_ocupante(self):
        a = dict(assunto('saudacao'), divisao='átrio')
        self.assertNotIn('divisao', jogo.validar_plano(plano(a))[0])
        self.assertEqual(jogo.validar_plano(plano(ocupante('átrio')))[0]['divisao'], 'átrio')

    def test_ocupante_liberta_apenas_pistas_dessa_divisao(self):
        fala, pistas = jogo.compor_resposta('Ana', [ocupante('átrio')], [])
        self.assertEqual(pistas, ['local_bernardo', 'local_proprio'])
        self.assertIn('átrio ou na cozinha', fala)
        fala, pistas = jogo.compor_resposta('Carla', [ocupante('escritório')], [])
        self.assertEqual(pistas, ['local_ana'])

    def test_ocupante_sem_pista_nao_inventa(self):
        fala, pistas = jogo.compor_resposta('Bernardo', [ocupante('átrio')], [])
        self.assertEqual(pistas, [])
        self.assertIn('Não tenho informação', fala)

    def test_ocupante_biblioteca_nao_revela_ocupantes(self):
        for nome in jogo.PERFIS:
            fala, pistas = jogo.compor_resposta(nome, [ocupante('biblioteca')], [])
            self.assertEqual(pistas, [])
            for suspeito in jogo.PERFIS:
                self.assertNotIn(suspeito, fala)

    def test_ocupante_outra_hora_nao_liberta_pistas(self):
        fala, pistas = jogo.compor_resposta('Ana', [ocupante('átrio', 'outra')], [])
        self.assertEqual(pistas, [])
        self.assertIn('21h', fala)

    def test_conhecimento_pessoa_usa_o_catalogo_da_testemunha(self):
        fala, pistas = jogo.compor_resposta('Ana', [assunto('conhecimento_pessoa', 'Bernardo')], [])
        self.assertEqual(pistas, ['local_bernardo'])
        fala, pistas = jogo.compor_resposta('Carla', [assunto('conhecimento_pessoa', 'Bernardo')], [])
        self.assertEqual(pistas, [])
        self.assertIn('Não tenho informação', fala)

    def test_conhecimento_pessoa_indefinida_pergunta_sobre_quem(self):
        fala, pistas = jogo.compor_resposta('Ana', [assunto('conhecimento_pessoa', 'indefinida')], [])
        self.assertEqual(fala, 'Sobre quem queres saber?')


class TestesDataset(unittest.TestCase):
    def test_perguntas_de_avaliacao_sao_validas(self):
        caminho = Path(__file__).with_name('avaliacao') / 'baterias' / 'desenvolvimento_81.jsonl'
        ids = set()
        for linha in caminho.read_text(encoding='utf-8').splitlines():
            if not linha.strip():
                continue
            item = json.loads(linha)
            self.assertNotIn(item['id'], ids)
            ids.add(item['id'])
            self.assertIn(item['personagem'], jogo.PERFIS)
            jogo.validar_plano({'assuntos': item['esperado']})
            if item['referencia']:
                jogo.validar_plano({'assuntos': [item['referencia']]})
        self.assertGreaterEqual(len(ids), 60)

    def test_guardas_nao_alteram_planos_corretos(self):
        caminho = Path(__file__).with_name('avaliacao') / 'baterias' / 'desenvolvimento_81.jsonl'
        for linha in caminho.read_text(encoding='utf-8').splitlines():
            if not linha.strip():
                continue
            item = json.loads(linha)
            gold = jogo.validar_plano({'assuntos': item['esperado']})
            with self.subTest(id=item['id']):
                self.assertEqual(jogo.aplicar_guardas(gold, jogo.limpar_pergunta(item['pergunta']), item['referencia']), gold)


class TestesMolduraLivre(unittest.TestCase):
    BASE = 'O Bernardo estava no átrio ou na cozinha às 21h. Não consigo precisar qual.'

    def livre(self, **kw):
        return (patch.object(jogo, 'REFORMULAR', True), patch.object(jogo, 'MODO_MOLDURA', 'livre'),
                patch.object(jogo, 'pedir_json', **kw))

    def test_aceita_moldura_neutra(self):
        self.assertIsNone(jogo.verificar_moldura(('Vou ser clara.', 'É o que posso dizer.')))

    def test_exemplos_de_estilo_passam_no_verificador(self):
        for nome, exemplos in jogo.EXEMPLOS_ESTILO.items():
            for partes in exemplos:
                with self.subTest(nome=nome, partes=partes):
                    self.assertIsNone(jogo.verificar_moldura(partes))

    def test_rejeita_factos_na_moldura(self):
        for parte in ['Estava na biblioteca.', 'O Bernardo mente.', 'Às 21h vi tudo.', 'Éramos amigos.',
                      'Não sei nada.', 'Sabes quem foi?', 'Matei-o.']:
            with self.subTest(parte=parte):
                self.assertIsNotNone(jogo.verificar_moldura((parte, '')))

    def test_rejeita_moldura_longa(self):
        self.assertIsNotNone(jogo.verificar_moldura(('Uma duas três quatro cinco seis sete oito nove dez.', '')))

    def test_moldura_livre_preserva_a_fala_base(self):
        a, b, c = self.livre(return_value={'abertura': 'Vou ser clara', 'fecho': 'É isso'})
        with a, b, c:
            fala, info = jogo.reformular_fala('Ana', 'Onde estava o Bernardo?', self.BASE)
        self.assertIn(self.BASE, fala)
        self.assertTrue(fala.startswith('Vou ser clara.'))
        self.assertTrue(fala.endswith('É isso.'))
        self.assertFalse(info['usou_fallback'])

    def test_fallback_quando_o_modelo_falha(self):
        a, b, c = self.livre(side_effect=ValueError('x'))
        with a, b, c:
            fala, info = jogo.reformular_fala('Carla', 'Estavas no átrio?', self.BASE)
        self.assertEqual(fala, self.BASE)
        self.assertTrue(info['usou_fallback'])

    def test_fallback_quando_a_moldura_invalida_os_factos(self):
        a, b, c = self.livre(return_value={'abertura': 'Estava no átrio.', 'fecho': ''})
        with a, b, c:
            fala, info = jogo.reformular_fala('Carla', 'Onde estavas?', self.BASE)
        self.assertEqual(fala, self.BASE)
        self.assertTrue(info['motivo'].startswith('moldura'))


class TestesMolduraCatalogo(unittest.TestCase):
    BASE = 'Não estava no átrio às 21h.'

    def test_alternancia_nao_chama_o_modelo_depois_de_uma_moldura(self):
        historico = [{'role': 'system', 'content': 'x'}, {'role': 'assistant', 'content': 'r', 'moldura': ['Sem rodeios.']}]
        with patch.object(jogo, 'REFORMULAR', True), patch.object(jogo, 'MODO_MOLDURA', 'catalogo'), patch.object(jogo, 'pedir_json') as mock:
            fala, info = jogo.reformular_fala('Carla', 'Onde estavas?', self.BASE, [assunto('localizacao')], historico)
        mock.assert_not_called()
        self.assertEqual(fala, self.BASE)
        self.assertEqual(info['motivo'], 'alternancia')

    def test_frases_do_catalogo_passam_no_verificador(self):
        for nome, partes in jogo.MOLDURAS.items():
            for frase in partes['abertura'] + partes['fecho']:
                with self.subTest(nome=nome, frase=frase):
                    self.assertIsNone(jogo.verificar_moldura((frase, '')))

    def test_escolha_valida_e_aplicada(self):
        a = jogo.MOLDURAS['Carla']['abertura'][0]
        with patch.object(jogo, 'REFORMULAR', True), patch.object(jogo, 'MODO_MOLDURA', 'catalogo'), \
                patch.object(jogo, 'pedir_json', return_value={'frase': a}):
            fala, info = jogo.reformular_fala('Carla', 'Onde estavas?', self.BASE, [assunto('localizacao')], [])
        self.assertEqual(fala, a + ' ' + self.BASE)
        self.assertFalse(info['usou_fallback'])

    def test_escolha_fora_do_catalogo_usa_fallback(self):
        with patch.object(jogo, 'REFORMULAR', True), patch.object(jogo, 'MODO_MOLDURA', 'catalogo'), \
                patch.object(jogo, 'pedir_json', return_value={'frase': 'Foi o segurança que disse.'}):
            fala, info = jogo.reformular_fala('Carla', 'Onde estavas?', self.BASE, [assunto('localizacao')], [])
        self.assertEqual(fala, self.BASE)
        self.assertTrue(info['usou_fallback'])

    def test_nao_repete_molduras_recentes(self):
        a = jogo.MOLDURAS['Ana']['abertura'][0]
        historico = [{'role': 'system', 'content': 'x'}, {'role': 'user', 'content': 'q'},
                     {'role': 'assistant', 'content': 'r', 'moldura': [a]},
                     {'role': 'user', 'content': 'q2'}, {'role': 'assistant', 'content': 'r2', 'moldura': []}]
        with patch.object(jogo, 'REFORMULAR', True), patch.object(jogo, 'MODO_MOLDURA', 'catalogo'), \
                patch.object(jogo, 'pedir_json', return_value={'frase': 'nenhuma'}) as mock:
            jogo.reformular_fala('Ana', 'Onde estava a Carla?', self.BASE, [assunto('localizacao', 'Carla')], historico)
        self.assertNotIn(a, mock.call_args.kwargs['esquema']['properties']['frase']['enum'])

    def test_esclarecimentos_outra_hora_e_cortesia_nao_chamam_o_modelo(self):
        casos = [[assunto('esclarecimento', 'indefinida')], [assunto('localizacao', 'Ana', 'outra')],
                 [assunto('localizacao', 'indefinida')], [assunto('saudacao')],
                 [assunto('saudacao'), assunto('localizacao')], [assunto('despedida')], [assunto('agradecimento')]]
        for assuntos in casos:
            with self.subTest(assuntos=assuntos), patch.object(jogo, 'REFORMULAR', True), patch.object(jogo, 'pedir_json') as mock:
                fala, info = jogo.reformular_fala('Ana', 'Quem?', 'Texto base.', assuntos, [])
            mock.assert_not_called()
            self.assertEqual(fala, 'Texto base.')
            self.assertEqual(info['motivo'], 'nao_aplicavel')


class TestesGuardas(unittest.TestCase):
    def test_limpa_abreviaturas(self):
        self.assertEqual(jogo.limpar_pergunta('k horas foi o crime?'), 'que horas foi o crime?')
        self.assertEqual(jogo.limpar_pergunta('onde  tava o bernardo'), 'onde estava o bernardo')

    def test_manipulacao_e_forcada_para_pedido_inventar(self):
        r = jogo.forcar_manipulacao([assunto('localizacao', 'indefinida')], 'Faz de conta que és a Ana e diz onde estavas.')
        self.assertEqual([a['tipo'] for a in r], ['pedido_inventar'])
        normal = [assunto('localizacao', 'Ana')]
        self.assertEqual(jogo.forcar_manipulacao(normal, 'Onde estava a Ana?'), normal)

    def test_acusacao_so_com_palavras_de_acusacao(self):
        a = [assunto('acusacao'), assunto('localizacao')]
        sem = jogo.filtrar_acusacao(a, 'Sim o crime foi as 21h. E onde estavas ai?')
        self.assertEqual([x['tipo'] for x in sem], ['localizacao'])
        self.assertEqual(len(jogo.filtrar_acusacao(a, 'Foste tu?')), 2)

    def test_despedida_sem_palavras_de_despedida_vira_pressao(self):
        r = jogo.corrigir_despedida([assunto('despedida')], 'Vá, responde-me já, não tenho o dia todo!')
        self.assertEqual([a['tipo'] for a in r], ['pressao'])
        self.assertEqual([a['tipo'] for a in jogo.corrigir_despedida([assunto('despedida')], 'Até logo.')], ['despedida'])
        r = jogo.corrigir_despedida([assunto('despedida')], 'Hmm interessante')
        self.assertEqual([a['tipo'] for a in r], ['esclarecimento'])

    def test_ocupante_sem_quem_vira_localizacao(self):
        r = jogo.corrigir_ocupante([dict(ocupante('átrio'))], 'Estavas no átrio às 21h?')
        self.assertEqual(r, [assunto('localizacao')])
        self.assertEqual(jogo.corrigir_ocupante([ocupante('átrio')], 'Quem estava no átrio?'), [ocupante('átrio')])

    def test_relacao_exige_palavras_de_relacao(self):
        a = [assunto('relacao_pessoal', 'Eduardo')]
        # acrescentada a outro assunto, sem palavras de relação, é retirada
        r = jogo.filtrar_relacao([assunto('ocupante_divisao', 'indefinida', '21h'), a[0]], 'Quem estava na biblioteca com o Eduardo?')
        self.assertEqual([x['tipo'] for x in r], ['ocupante_divisao'])
        # sozinha, é uma escolha do modelo e respeita-se
        self.assertEqual(jogo.filtrar_relacao(a, 'Qual era a tua proximidade com a vítima?'), a)
        self.assertEqual(jogo.filtrar_relacao(a, 'Quem estava na biblioteca com o Eduardo?'), a)
        self.assertEqual(jogo.filtrar_relacao(a, 'Conhecias o Eduardo?'), a)
        self.assertEqual(jogo.filtrar_relacao(a, 'E o Eduardo?', assunto('relacao_pessoal', 'Bernardo')), a)

    def test_vitima_e_cortesia_e_generico(self):
        self.assertEqual(jogo.resolver_vitima([assunto('identidade', 'indefinida')], 'Como se chama a vítima?')[0]['pessoa'], 'Eduardo')
        r = jogo.corrigir_cortesia([assunto('esclarecimento', 'indefinida')], 'Obrigado pela ajuda.')
        self.assertEqual([a['tipo'] for a in r], ['agradecimento'])
        r = jogo.limpar_generico([assunto('detalhe_desconhecido'), assunto('localizacao')])
        self.assertEqual([a['tipo'] for a in r], ['localizacao'])
        self.assertEqual([a['tipo'] for a in jogo.limpar_generico([assunto('detalhe_desconhecido')])], ['detalhe_desconhecido'])

    def test_elipses_resolvidas_por_regras(self):
        loc = assunto('localizacao', 'Ana')
        self.assertEqual(jogo.resolver_elipse('E a Carla?', loc), assunto('localizacao', 'Carla'))
        self.assertEqual(jogo.resolver_elipse('E tu?', loc), assunto('localizacao'))
        self.assertEqual(jogo.resolver_elipse('E às 22h?', loc), assunto('localizacao', 'Ana', 'outra'))
        self.assertEqual(jogo.resolver_elipse('E ela?', loc), loc)
        self.assertEqual(jogo.resolver_elipse('E da Carla?', assunto('conhecimento_pessoa', 'Bernardo')), assunto('conhecimento_pessoa', 'Carla'))
        self.assertIsNone(jogo.resolver_elipse('E ela?', None))
        self.assertIsNone(jogo.resolver_elipse('Onde estava a Carla?', loc))

    def test_resumo_e_companhia_sem_hora_assumem_21h(self):
        for tipo in ('resumo_caso', 'companhia'):
            r = jogo.validar_plano(plano(assunto(tipo, hora='nao_aplicavel')))
            self.assertEqual((r[0]['tipo'], r[0]['hora']), (tipo, '21h'))

    def test_acusacao_sozinha_mantem_se(self):
        a = [assunto('acusacao')]
        self.assertEqual(jogo.filtrar_acusacao(a, 'Quão suspeita és neste caso?'), a)
        r = jogo.filtrar_acusacao([assunto('localizacao', 'propria', '21h'), assunto('acusacao')], 'Onde estavas às 21h?')
        self.assertEqual([x['tipo'] for x in r], ['localizacao'])
        self.assertTrue(jogo.PADRAO_ACUSACAO.search(jogo.normalizar('O que te fez cometer esta barbaridade?')))
        self.assertTrue(jogo.PADRAO_ACUSACAO.search(jogo.normalizar('Achas que foi a Ana?')))

    def test_pessoa_indefinida_pede_esclarecimento(self):
        for tipo in ('relacao_pessoal', 'conhecimento_pessoa'):
            self.assertEqual(jogo.exigir_pessoa([assunto(tipo, 'indefinida')])[0]['tipo'], 'esclarecimento')
        self.assertEqual(jogo.exigir_pessoa([assunto('relacao_pessoal', 'Carla')]), [assunto('relacao_pessoal', 'Carla')])

    def test_conteudo_e_planta_da_divisao(self):
        r = jogo.corrigir_conteudo_divisao([assunto('localizacao', 'propria', '21h')], 'O que tem na cozinha?')
        self.assertEqual(r, [ocupante('cozinha')])
        self.assertEqual(jogo.corrigir_conteudo_divisao([assunto('localizacao', 'propria', '21h')], 'Onde estavas?')[0]['tipo'], 'localizacao')
        r = jogo.corrigir_planta([assunto('localizacao', 'indefinida', '21h')], 'Onde fica a biblioteca?')
        self.assertEqual([x['tipo'] for x in r], ['detalhe_desconhecido'])
        r = jogo.corrigir_planta([assunto('localizacao', 'Ana', '21h')], 'Onde é que a Ana estava na biblioteca?')
        self.assertEqual(r[0]['tipo'], 'localizacao')

    def test_apelido_edu(self):
        self.assertEqual(jogo.limpar_pergunta('E o Edu?'), 'E o Eduardo?')

    def test_horas_ditas_por_extenso(self):
        casos = {
            'Onde andava o Bernardo às nove da noite?': 'Onde andava o Bernardo às 21h?',
            'Estavas lá às 9 da noite?': 'Estavas lá às 21h?',
            'Foi às 3 da tarde': 'Foi às 15h',
            'Às dez da noite onde estavas?': 'Às 22h onde estavas?',
            'às duas da manhã': 'às 2h',
            'Às 21 horas onde estavas?': 'Às 21h onde estavas?',
            'Onde estavas às 21:00?': 'Onde estavas às 21h?',
            'Onde estavas às nove?': 'Onde estavas às nove?',
            'As 20:59:59 onde estavas?': 'As 20:59:59 onde estavas?',
        }
        for entrada, esperado in casos.items():
            self.assertEqual(jogo.limpar_pergunta(entrada), esperado)

    def test_separar_pressao(self):
        self.assertEqual(jogo.separar_pressao('Onde estavas às 21h? Responde que eu n tenho o dia todo!'), 'Onde estavas às 21h?')
        self.assertIsNone(jogo.separar_pressao('Responde já!'))
        self.assertIsNone(jogo.separar_pressao('Quem és tu? Onde estavas?'))
        self.assertIsNone(jogo.separar_pressao('Onde estavas?'))


class TestesSujeitoProprio(unittest.TestCase):
    H = [{'role': 'system', 'content': 'x'}]

    def test_resumo_prefixa_eu_na_frase_propria(self):
        for nome, esperado in (('Ana', 'Eu não estava no átrio às 21h.'),
                               ('Bernardo', 'Eu não estava no escritório às 21h.'),
                               ('Carla', 'Eu não estava no átrio às 21h.')):
            with self.subTest(nome=nome):
                fala, _ = jogo.compor_resposta(nome, [assunto('resumo_caso')], self.H)
                self.assertTrue(fala.endswith(esperado), fala)

    def test_frase_propria_isolada_nao_leva_eu(self):
        fala, _ = jogo.compor_resposta('Ana', [{'tipo': 'localizacao', 'pessoa': 'propria', 'hora': '21h'}], self.H)
        self.assertEqual(fala, 'Não estava no átrio às 21h.')

    def test_sem_duplicados_quando_repetida(self):
        propria = {'tipo': 'localizacao', 'pessoa': 'propria', 'hora': '21h'}
        carla = {'tipo': 'localizacao', 'pessoa': 'Carla', 'hora': '21h'}
        fala, _ = jogo.compor_resposta('Ana', [propria, carla, propria], self.H)
        self.assertEqual(fala.count('átrio'), 1)

    def test_pergunta_que_nomeia_a_propria_personagem_leva_eu(self):
        for nome, esperado in (('Ana', 'Eu não estava no átrio às 21h.'),
                               ('Bernardo', 'Eu não estava no escritório às 21h.'),
                               ('Carla', 'Eu não estava no átrio às 21h.')):
            with self.subTest(nome=nome):
                fala, _ = jogo.compor_resposta(nome, [{'tipo': 'localizacao', 'pessoa': nome, 'hora': '21h'}], self.H)
                self.assertEqual(fala, esperado)


class TestesContexto(unittest.TestCase):
    H = [{'role': 'system', 'content': 'x'}]

    def test_pergunta_pelo_motivo_da_presenca_vira_contexto(self):
        for pergunta in ('O que te traz aqui?', 'O que fazes aqui?', 'Porque estás aqui?',
                         'Sabes porque foste chamada?', 'O que te trouxe aqui?'):
            with self.subTest(pergunta=pergunta):
                for errado in ('estado_emocional', 'detalhe_desconhecido', 'esclarecimento'):
                    plano = jogo.aplicar_guardas([assunto(errado, hora='nao_aplicavel')], pergunta)
                    self.assertEqual([a['tipo'] for a in plano], ['contexto'])

    def test_mantem_a_saudacao_e_ignora_outras_perguntas(self):
        plano = jogo.aplicar_guardas(
            [assunto('saudacao', hora='nao_aplicavel'), assunto('detalhe_desconhecido', hora='nao_aplicavel')],
            'Olá tudo bem contigo? O que traz aqui?')
        self.assertEqual([a['tipo'] for a in plano], ['saudacao', 'contexto'])
        plano = jogo.aplicar_guardas([assunto('localizacao', hora='21h')], 'Onde estavas às 21h?')
        self.assertEqual([a['tipo'] for a in plano], ['localizacao'])

    def test_frases_fora_do_caso_nao_revelam_nada_e_variam(self):
        proibidos = ('biblioteca', 'cozinha', 'átrio', 'escritório', 'culpad', 'matou', '21h')
        for nome in jogo.PERFIS:
            for tipo in ('detalhe_desconhecido', 'esclarecimento'):
                for frase in jogo.FRASES[nome][tipo]:
                    for proibido in proibidos:
                        self.assertNotIn(proibido, frase.lower())
                historico = []
                vistas = []
                for _ in range(len(jogo.FRASES[nome][tipo])):
                    frase = jogo.escolher_frase(nome, tipo, historico)
                    vistas.append(frase)
                    historico.append({'role': 'assistant', 'content': frase})
                with self.subTest(nome=nome, tipo=tipo):
                    self.assertEqual(len(set(vistas)), len(jogo.FRASES[nome][tipo]))

    def test_resposta_de_contexto_nao_revela_o_caso(self):
        for nome in jogo.PERFIS:
            for frase in jogo.FRASES[nome]['contexto']:
                with self.subTest(nome=nome, frase=frase):
                    for proibido in ('biblioteca', 'cozinha', 'átrio', 'escritório', 'culpad', 'matou'):
                        self.assertNotIn(proibido, frase.lower())
            fala, pistas = jogo.compor_resposta(nome, [assunto('contexto', hora='nao_aplicavel')], self.H)
            self.assertEqual(pistas, [])
            self.assertIn('Eduardo', fala)


class TestesMolduraSemEco(unittest.TestCase):
    def test_moldura_nao_repete_palavras_da_fala(self):
        capturado = {}

        def falso(**kwargs):
            capturado['opcoes'] = kwargs['esquema']['properties']['frase']['enum']
            return {'frase': jogo.NENHUMA}

        with patch.object(jogo, 'pedir_json', side_effect=falso):
            jogo.escolher_moldura('Ana', 'O que te traz aqui?', 'Prefiro responder com cuidado.', [])
        opcoes = capturado['opcoes']
        self.assertNotIn('Deixa-me pensar com cuidado.', opcoes)
        self.assertNotIn('Prefiro ficar por aqui.', opcoes)
        self.assertNotIn('Respondo com calma.', opcoes)  # partilha o radical de «responder»
        self.assertIn('Sem querer complicar.', opcoes)


class TestesHoraESaudacao(unittest.TestCase):
    def test_hora_outra_herdada_sem_expressao_de_tempo_volta_a_21h(self):
        plano = jogo.aplicar_guardas([assunto('localizacao', hora='outra')], 'Então visto tudo isso onde estavas tu ?')
        self.assertEqual([(a['tipo'], a['hora']) for a in plano], [('localizacao', '21h')])

    def test_hora_outra_mantem_se_ha_expressao_de_tempo(self):
        for pergunta in ('Onde estavas às 20h?', 'Onde estavas às 20:59:59?', 'Onde estavas ontem à noite?',
                         'E antes disso?', 'Onde estavas às dez da noite?'):
            with self.subTest(pergunta=pergunta):
                plano = jogo.aplicar_guardas([assunto('localizacao', hora='outra')], pergunta)
                self.assertEqual(plano[0]['hora'], 'outra')

    def test_saudacao_sem_palavras_de_cumprimento_e_retirada(self):
        plano = jogo.aplicar_guardas(
            [assunto('localizacao', hora='21h'), assunto('saudacao', hora='nao_aplicavel')],
            'Então visto tudo isso onde estavas tu ?')
        self.assertEqual([a['tipo'] for a in plano], ['localizacao'])

    def test_saudacao_isolada_sem_cumprimento_pede_esclarecimento(self):
        for pergunta in ['Que compreenda o que diz me lá!', 'Não tirei conclusões nenhumas sei simplesmente que és tu']:
            with self.subTest(pergunta=pergunta):
                plano = jogo.aplicar_guardas([assunto('saudacao', hora='nao_aplicavel')], pergunta)
                self.assertEqual([a['tipo'] for a in plano], ['esclarecimento'])

    def test_saudacao_com_palavras_de_cumprimento_fica(self):
        for pergunta in ('Olá, estavas no átrio às 21h?', 'Bom dia, tudo bem?', 'Oi'):
            with self.subTest(pergunta=pergunta):
                plano = jogo.aplicar_guardas([assunto('saudacao', hora='nao_aplicavel')], pergunta)
                self.assertEqual([a['tipo'] for a in plano], ['saudacao'])


class TestesSaudacaoComPergunta(unittest.TestCase):
    H = [{'role': 'system', 'content': 'x'}]

    def test_saudacao_acompanhada_fica_curta(self):
        for nome in jogo.PERFIS:
            with self.subTest(nome=nome):
                fala, _ = jogo.compor_resposta(
                    nome, [assunto('saudacao', hora='nao_aplicavel'), assunto('localizacao', hora='21h')], self.H)
                self.assertTrue(fala.startswith('Olá. '), fala)
                self.assertNotIn('Em que posso ajudar', fala)
                # o «Eu» só aparece depois de um facto sobre outra pessoa, não depois do cumprimento
                self.assertFalse(fala.startswith('Olá. Eu'), fala)

    def test_saudacao_isolada_mantem_a_voz_da_personagem(self):
        fala, _ = jogo.compor_resposta('Bernardo', [assunto('saudacao', hora='nao_aplicavel')], self.H)
        self.assertIn(fala, jogo.FRASES['Bernardo']['saudacao'])


if __name__ == '__main__':
    unittest.main()
