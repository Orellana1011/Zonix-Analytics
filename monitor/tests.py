from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Pasillo, RegistroFlujo
from .vision_engine import MODO_SIMULADOR, detectar_flujo_anonimo_cuadrantes


class ZonixTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="demo_admin", password="Password123!")
        self.pasillo = Pasillo.objects.create(
            codigo="P-09",
            nombre="Pasillo de Prueba",
            visitas=120,
            tiempo_promedio_seg=40.0,
            fila=1,
            columna=1,
        )
        self.pasillo_vision = Pasillo.objects.create(
            codigo="P-01",
            nombre="Pasillo de Visión",
            visitas=10,
            tiempo_promedio_seg=20.0,
            fila=1,
            columna=1,
        )

    def test_clasificacion_zona_caliente(self):
        self.assertEqual(self.pasillo.zona_termica, "caliente")

    @patch("monitor.vision_engine.random.random", return_value=1.0)
    @patch("monitor.vision_engine.cv2.VideoCapture")
    def test_camara_no_disponible_usa_simulador_y_libera_captura(
        self, video_capture, random_value
    ):
        video_capture.return_value.isOpened.return_value = False

        conteo, modo = detectar_flujo_anonimo_cuadrantes()

        self.assertEqual(modo, MODO_SIMULADOR)
        self.assertEqual(set(conteo.values()), {0})
        video_capture.return_value.release.assert_called_once_with()

    def test_dashboard_requiere_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)

    def test_registro_flujo_valido_en_dashboard(self):
        self.client.login(username="demo_admin", password="Password123!")
        response = self.client.post(
            reverse("dashboard"),
            {
                "pasillo": self.pasillo.id,
                "visitas_sumadas": 10,
                "permanencia_seg": 30.0,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.pasillo.refresh_from_db()
        self.assertEqual(self.pasillo.visitas, 130)
        self.assertEqual(self.pasillo.tiempo_promedio_seg, 39.2)
        self.assertEqual(RegistroFlujo.objects.count(), 1)

    def test_registro_invalido_no_modifica_pasillo_ni_crea_historial(self):
        self.client.login(username="demo_admin", password="Password123!")
        response = self.client.post(
            reverse("dashboard"),
            {
                "pasillo": self.pasillo.id,
                "visitas_sumadas": 0,
                "permanencia_seg": 30.0,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.pasillo.refresh_from_db()
        self.assertEqual(self.pasillo.visitas, 120)
        self.assertEqual(RegistroFlujo.objects.count(), 0)

    @patch("monitor.views.detectar_flujo_anonimo_cuadrantes")
    def test_flujo_simulado_se_guarda_con_origen_explicito(self, detectar_flujo):
        detectar_flujo.return_value = (
            {"P-01": 1, "P-02": 0, "P-03": 0, "P-04": 0},
            MODO_SIMULADOR,
        )
        self.user.is_staff = True
        self.user.save()
        self.client.login(username="demo_admin", password="Password123!")

        response = self.client.post(reverse("capturar_vision"))

        self.assertEqual(response.status_code, 302)
        registro = RegistroFlujo.objects.get()
        self.assertEqual(registro.origen, "VISION_SIMULADA")
        self.assertIn("no equivale a personas contadas", list(response.wsgi_request._messages)[0].message)
        self.pasillo_vision.refresh_from_db()
        self.assertEqual(self.pasillo_vision.visitas, 11)