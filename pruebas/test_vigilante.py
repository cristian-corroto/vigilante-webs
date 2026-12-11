"""Pruebas sin red: Globalping y las webs se sustituyen por respuestas simuladas.

    python -m unittest discover -s pruebas
"""
import os
import sys
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import contenido  # noqa: E402
import vigilar    # noqa: E402

MOVISTAR, VODAFONE, ORANGE, DIGI = vigilar.OPERADORAS
JPEG = b'\xff\xd8\xff' + b'\x00' * 2000
HORA = 3600
T0 = 1_765_000_000   # una fecha real (segundos desde 1970), como time.time()


class Avisos(unittest.TestCase):
    """Cuándo se avisa: margen por web, recordatorio cada 6 h y recuperación."""

    def test_sin_margen_avisa_al_primer_fallo(self):
        estado = {}
        mins, avisar = vigilar.registrar(estado, 'web', 'no abre en Digi', 0, T0 + 1000)
        self.assertEqual(mins, 0)
        self.assertTrue(avisar)

    def test_respeta_el_margen_de_la_web(self):
        estado = {}
        self.assertFalse(vigilar.registrar(estado, 'web', 'caída', 120, T0)[1])
        self.assertFalse(vigilar.registrar(estado, 'web', 'caída', 120, T0 + 119 * 60)[1])
        self.assertTrue(vigilar.registrar(estado, 'web', 'caída', 120, T0 + 120 * 60)[1])

    def test_recuerda_cada_6_horas_y_no_antes(self):
        estado = {}
        self.assertTrue(vigilar.registrar(estado, 'web', 'caída', 0, T0)[1])
        self.assertFalse(vigilar.registrar(estado, 'web', 'caída', 0, T0 + 15 * 60)[1])
        self.assertFalse(vigilar.registrar(estado, 'web', 'caída', 0, T0 + 6 * HORA - 1)[1])
        self.assertTrue(vigilar.registrar(estado, 'web', 'caída', 0, T0 + 6 * HORA)[1])

    def test_al_recuperarse_se_olvida_el_fallo(self):
        estado = {}
        vigilar.registrar(estado, 'web', 'caída', 0, T0)
        self.assertEqual(vigilar.registrar(estado, 'web', None, 0, T0 + 60), (None, False))
        self.assertNotIn('web', estado)
        # Un fallo nuevo vuelve a contar desde cero y avisa enseguida.
        self.assertEqual(vigilar.registrar(estado, 'web', 'caída', 0, T0 + 2 * HORA), (0, True))


class Operadoras(unittest.TestCase):
    """Una operadora solo cuenta como caída si también falla la segunda opinión."""

    WEB = {'nombre': 'web', 'url': 'https://ejemplo.es/'}

    def test_todo_bien_no_pide_segunda_opinion(self):
        todas = {a: True for a in vigilar.OPERADORAS}
        with mock.patch.object(vigilar, 'medir', return_value=todas) as medir:
            self.assertEqual(vigilar.comprobar(self.WEB), ([], []))
        medir.assert_called_once()

    def test_fallo_puntual_de_una_sonda_no_cuenta(self):
        primera = {MOVISTAR: True, VODAFONE: False, ORANGE: True, DIGI: True}
        with mock.patch.object(vigilar, 'medir', side_effect=[primera, {VODAFONE: True}]) as medir:
            self.assertEqual(vigilar.comprobar(self.WEB), ([], []))
        self.assertEqual(medir.call_args.args[1], [VODAFONE])
        self.assertEqual(medir.call_args.kwargs, {'sondas': 2})

    def test_bloqueo_en_una_sola_operadora(self):
        primera = {MOVISTAR: True, VODAFONE: True, ORANGE: True, DIGI: False}
        with mock.patch.object(vigilar, 'medir', side_effect=[primera, {DIGI: False}]):
            self.assertEqual(vigilar.comprobar(self.WEB), (['Digi'], []))

    def test_operadora_sin_sonda_se_indica_aparte(self):
        sin_orange = {MOVISTAR: True, VODAFONE: True, DIGI: True}
        with mock.patch.object(vigilar, 'medir', return_value=sin_orange):
            self.assertEqual(vigilar.comprobar(self.WEB), ([], ['Orange']))


class Imagenes(unittest.TestCase):
    """Una foto solo vale si es una imagen de verdad, no si el servidor dice 200."""

    def test_reconoce_formatos_por_su_firma(self):
        self.assertTrue(contenido.es_imagen(JPEG))
        self.assertTrue(contenido.es_imagen(b'\x89PNG\r\n\x1a\n' + b'\x00' * 10))
        self.assertTrue(contenido.es_imagen(b'RIFF\x00\x00\x00\x00WEBPVP8 '))
        self.assertTrue(contenido.es_imagen(b'\x00\x00\x00\x1cftypavif'))

    def test_rechaza_html_y_respuestas_corruptas(self):
        self.assertFalse(contenido.es_imagen(b'<!DOCTYPE html><html>'))
        self.assertFalse(contenido.es_imagen(b'\x1f\x8b\x08\x00'))   # gzip sin descomprimir

    def test_foto_valida(self):
        with mock.patch.object(contenido, 'pedir', return_value=(200, 'image/jpeg', JPEG)):
            self.assertEqual(contenido.foto('https://ejemplo.es/', '/a.jpg', 'foto'), [])

    def test_foto_que_devuelve_una_pagina_de_error(self):
        html = (200, 'image/jpeg', b'<html>' + b' ' * 2000)
        with mock.patch.object(contenido, 'pedir', return_value=html):
            self.assertIn('no es una imagen válida', contenido.foto('https://ejemplo.es/', '/a.jpg', 'foto')[0])

    def test_foto_que_no_descarga(self):
        error = urllib.error.URLError('timeout')
        with mock.patch.object(contenido, 'pedir', side_effect=error):
            self.assertIn('no descarga', contenido.foto('https://ejemplo.es/', '/a.jpg', 'foto')[0])


class Contenido(unittest.TestCase):

    def test_corte_de_red_del_runner_espera_antes_de_avisar(self):
        web = {'margen_min': 0}
        corte = [contenido.NO_REVISADO + ': <urlopen error timed out>']
        self.assertEqual(vigilar.margen_contenido(web, corte), vigilar.MARGEN_RED_MIN)
        self.assertEqual(vigilar.margen_contenido({'margen_min': 120}, corte), 120)

    def test_contenido_roto_avisa_con_el_margen_de_la_web(self):
        self.assertEqual(vigilar.margen_contenido({'margen_min': 0}, ['el portfolio no muestra fotos']), 0)
        mezcla = [contenido.NO_REVISADO + ': timeout', 'foto rota']
        self.assertEqual(vigilar.margen_contenido({'margen_min': 0}, mezcla), 0)

    def test_web_sin_comprobacion_de_contenido(self):
        self.assertEqual(contenido.comprobar_contenido({'url': 'https://ejemplo.es/'}), [])

    def test_fallo_pasajero_no_avisa(self):
        with mock.patch.object(vigilar, 'comprobar_contenido', side_effect=[['foto rota'], []]), \
             mock.patch.object(vigilar.time, 'sleep') as dormir:
            self.assertEqual(vigilar.revisar_contenido({'contenido': 'x'}), [])
        dormir.assert_called_once_with(30)

    def test_fallo_que_persiste_se_informa(self):
        with mock.patch.object(vigilar, 'comprobar_contenido', return_value=['foto rota']), \
             mock.patch.object(vigilar.time, 'sleep'):
            self.assertEqual(vigilar.revisar_contenido({'contenido': 'x'}), ['foto rota'])


if __name__ == '__main__':
    unittest.main()
