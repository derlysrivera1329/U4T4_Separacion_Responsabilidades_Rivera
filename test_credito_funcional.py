"""
Módulo: test_credito_funcional.py
Suite de pruebas unitarias deterministas sobre el Núcleo Puro (sin mocks ni parches).
Ejecución: pytest -v test_credito_funcional.py
"""

from dataclasses import FrozenInstanceError
import pytest

from credito_funcional import (
    ClienteInmutable,
    DictamenCredito,
    SolicitudEvaluacion,
    evaluar_solicitud_credito,
)


def test_aprobada_con_tasa_vip() -> None:
    """Caso 1: Cliente VIP con buen score y capacidad de pago suficiente -> Tasa 9%."""
    # Capacidad: (1200 - 300) * 0.40 = 360.0
    # Cuota preliminar (12%): (1500 / 12) * 1.12 = 140.0 <= 360.0
    # Cuota final VIP (9%): (1500 / 12) * 1.09 = 136.25
    cliente = ClienteInmutable("0912345678", "Ana Torres", 1200.0, 300.0, es_socio_vip=True)
    solicitud = SolicitudEvaluacion(
        cliente=cliente,
        monto_solicitado=1500.0,
        plazo_meses=12,
        score_buro=750,
        fecha_evaluacion_iso="2026-12-04",
    )

    dictamen = evaluar_solicitud_credito(solicitud)

    assert dictamen == DictamenCredito(
        cedula="0912345678",
        aprobado=True,
        cuota_mensual=136.25,
        tasa_aplicada=0.09,
        fecha="2026-12-04",
        motivo="Aprobado con tasa VIP",
    )


def test_aprobada_tasa_estandar() -> None:
    """Caso 2: Cliente NO VIP con score límite (650) y capacidad suficiente -> Tasa 12%."""
    # Capacidad: (1000 - 200) * 0.40 = 320.0
    # Cuota (12%): (2400 / 12) * 1.12 = 224.0 <= 320.0
    cliente = ClienteInmutable("0999999999", "Luis Mora", 1000.0, 200.0, es_socio_vip=False)
    solicitud = SolicitudEvaluacion(
        cliente=cliente,
        monto_solicitado=2400.0,
        plazo_meses=12,
        score_buro=650,  # Caso límite exacto
        fecha_evaluacion_iso="2026-12-04",
    )

    dictamen = evaluar_solicitud_credito(solicitud)

    assert dictamen.aprobado is True
    assert dictamen.tasa_aplicada == 0.12
    assert dictamen.cuota_mensual == 224.0


def test_rechazada_por_score_insuficiente() -> None:
    """Caso 3: Cliente VIP con alta capacidad de pago pero score < 650 -> Rechazado (tasa 12%)."""
    cliente = ClienteInmutable("0912345678", "Ana Torres", 2000.0, 100.0, es_socio_vip=True)
    solicitud = SolicitudEvaluacion(
        cliente=cliente,
        monto_solicitado=1000.0,
        plazo_meses=12,
        score_buro=649,  # Justo debajo del umbral de 650
        fecha_evaluacion_iso="2026-12-04",
    )

    dictamen = evaluar_solicitud_credito(solicitud)

    assert dictamen.aprobado is False
    assert dictamen.tasa_aplicada == 0.12  # No recibe beneficio VIP por ser rechazada
    assert "score insuficiente" in dictamen.motivo


def test_rechazada_por_capacidad_pago_excedida() -> None:
    """Caso 4: Excelente score (810) pero cuota supera el 40% de ingreso disponible -> Rechazado."""
    # Capacidad: (650 - 400) * 0.40 = 100.0
    # Cuota preliminar (12%): (1200 / 12) * 1.12 = 112.0 > 100.0
    cliente = ClienteInmutable("0987654321", "Carlos Ruiz", 650.0, 400.0, es_socio_vip=False)
    solicitud = SolicitudEvaluacion(
        cliente=cliente,
        monto_solicitado=1200.0,
        plazo_meses=12,
        score_buro=810,
        fecha_evaluacion_iso="2026-12-04",
    )

    dictamen = evaluar_solicitud_credito(solicitud)

    assert dictamen.aprobado is False
    assert dictamen.cuota_mensual == 112.0
    assert "excede capacidad de pago" in dictamen.motivo


def test_transparencia_referencial_e_inmutabilidad() -> None:
    """Verifica determinismo absoluto (mismo input -> mismo output) y bloqueo de mutación."""
    cliente = ClienteInmutable("0912345678", "Ana Torres", 1200.0, 300.0, es_socio_vip=True)
    solicitud = SolicitudEvaluacion(cliente, 1500.0, 12, 720, "2026-12-04")

    resultado_1 = evaluar_solicitud_credito(solicitud)
    resultado_2 = evaluar_solicitud_credito(solicitud)

    # Transparencia referencial
    assert resultado_1 == resultado_2

    # Inmutabilidad garantizada por @dataclass(frozen=True)
    with pytest.raises(FrozenInstanceError):
        resultado_1.aprobado = False  # type: ignore[misc]
