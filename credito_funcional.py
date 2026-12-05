"""
Módulo: credito_funcional.py
Arquitectura: Functional Core, Imperative Shell (Separación en Datos, Cálculos y Acciones)
"""

from dataclasses import dataclass
from typing import Optional
import datetime
import random

# ==============================================================================
# 0. INFRAESTRUCTURA EXTERNA SIMULADA (Estado Global Volátil)
# ==============================================================================
DB_CLIENTES: dict[str, dict] = {
    "0912345678": {"nombre": "Ana Torres", "ingresos": 1200.0, "deudas": 300.0, "es_socio_vip": True},
    "0987654321": {"nombre": "Carlos Ruiz", "ingresos": 650.0, "deudas": 400.0, "es_socio_vip": False},
}
HISTORIAL_AUDITORIA: list[dict] = []


# ==============================================================================
# 1. CAPA DE DATOS INMUTABLES (Hechos y Estructuras de Valor)
# ==============================================================================
@dataclass(frozen=True)
class ClienteInmutable:
    """Representación inmutable de un cliente extraído de la base de datos."""
    cedula: str
    nombre: str
    ingresos: float
    deudas: float
    es_socio_vip: bool


@dataclass(frozen=True)
class SolicitudEvaluacion:
    """Datos de entrada completos e inmutables requeridos para evaluar un crédito."""
    cliente: ClienteInmutable
    monto_solicitado: float
    plazo_meses: int
    score_buro: int
    fecha_evaluacion_iso: str


@dataclass(frozen=True)
class DictamenCredito:
    """Resultado inmutable de la evaluación financiera."""
    cedula: str
    aprobado: bool
    cuota_mensual: float
    tasa_aplicada: float
    fecha: str
    motivo: str


# ==============================================================================
# 2. NÚCLEO DE CÁLCULOS PUROS (Functional Core - 100% Determinista)
# Reglas: Sin datetime, sin random, sin print, sin variables globales, sin mutaciones.
# ==============================================================================
TASA_ESTANDAR: float = 0.12
TASA_VIP: float = 0.09
PORCENTAJE_CAPACIDAD_PAGO: float = 0.40
SCORE_MINIMO_APROBACION: int = 650


def calcular_capacidad_pago(ingresos: float, deudas: float) -> float:
    """Calcula el monto máximo mensual disponible para cubrir una nueva deuda."""
    return round(max(0.0, (ingresos - deudas) * PORCENTAJE_CAPACIDAD_PAGO), 2)


def calcular_cuota(monto: float, plazo_meses: int, tasa: float) -> float:
    """Calcula la cuota mensual plana aplicando la tasa indicada."""
    if plazo_meses <= 0:
        raise ValueError("El plazo en meses debe ser mayor a cero.")
    return round((monto / plazo_meses) * (1.0 + tasa), 2)


def determinar_tasa(aprobado: bool, es_socio_vip: bool) -> float:
    """Asigna tasa preferencial VIP únicamente si el crédito es aprobado y el cliente es VIP."""
    return TASA_VIP if (aprobado and es_socio_vip) else TASA_ESTANDAR


def evaluar_solicitud_credito(solicitud: SolicitudEvaluacion) -> DictamenCredito:
    """
    Función pura central del dominio.
    Transforma una SolicitudEvaluacion inmutable en un DictamenCredito inmutable.
    """
    capacidad_pago = calcular_capacidad_pago(
        ingresos=solicitud.cliente.ingresos,
        deudas=solicitud.cliente.deudas,
    )
    cuota_preliminar = calcular_cuota(
        monto=solicitud.monto_solicitado,
        plazo_meses=solicitud.plazo_meses,
        tasa=TASA_ESTANDAR,
    )

    score_valido = solicitud.score_buro >= SCORE_MINIMO_APROBACION
    capacidad_valida = cuota_preliminar <= capacidad_pago
    aprobado = score_valido and capacidad_valida

    tasa_final = determinar_tasa(
        aprobado=aprobado,
        es_socio_vip=solicitud.cliente.es_socio_vip,
    )
    cuota_final = calcular_cuota(
        monto=solicitud.monto_solicitado,
        plazo_meses=solicitud.plazo_meses,
        tasa=tasa_final,
    )

    if aprobado:
        motivo = "Aprobado con tasa VIP" if solicitud.cliente.es_socio_vip else "Aprobado con tasa estándar"
    elif not score_valido:
        motivo = f"Rechazado: score insuficiente ({solicitud.score_buro} < {SCORE_MINIMO_APROBACION})"
    else:
        motivo = f"Rechazado: cuota ({cuota_preliminar}) excede capacidad de pago ({capacidad_pago})"

    return DictamenCredito(
        cedula=solicitud.cliente.cedula,
        aprobado=aprobado,
        cuota_mensual=cuota_final,
        tasa_aplicada=tasa_final,
        fecha=solicitud.fecha_evaluacion_iso,
        motivo=motivo,
    )


# ==============================================================================
# 3. CAPA CONTENEDORA DE ACCIONES (Imperative Shell - Efectos en los Bordes)
# ==============================================================================
def leer_cliente_db(cedula: str) -> Optional[ClienteInmutable]:
    """[ACCIÓN - Lectura] Consulta la BD y convierte el registro mutable a dato inmutable."""
    registro = DB_CLIENTES.get(cedula)
    if registro is None:
        return None
    return ClienteInmutable(
        cedula=cedula,
        nombre=registro["nombre"],
        ingresos=registro["ingresos"],
        deudas=registro["deudas"],
        es_socio_vip=registro["es_socio_vip"],
    )


def consultar_api_buro(cedula: str) -> int:
    """[ACCIÓN - Red / Azar] Simula consulta externa al buró crediticio."""
    return random.choice([580, 720, 810])


def obtener_fecha_actual_iso() -> str:
    """[ACCIÓN - Reloj] Obtiene la fecha actual del sistema operativo."""
    return datetime.date.today().isoformat()


def persistir_auditoria_y_log(
    cliente: ClienteInmutable,
    dictamen: DictamenCredito,
) -> dict:
    """
    [ACCIÓN - Escritura] Registra el dictamen en auditoría, actualiza marca temporal
    de forma controlada sin mutar el objeto de dominio y emite log en consola.
    """
    resultado_serializado = {
        "cedula": dictamen.cedula,
        "aprobado": dictamen.aprobado,
        "cuota_mensual": dictamen.cuota_mensual,
        "tasa_aplicada": dictamen.tasa_aplicada,
        "fecha": dictamen.fecha,
        "motivo": dictamen.motivo,
    }

    # Actualización controlada en el borde de persistencia (copia actualizada, sin mutar el dataclass)
    DB_CLIENTES[cliente.cedula] = {
        **DB_CLIENTES[cliente.cedula],
        "ultima_evaluacion": dictamen.fecha,
    }

    HISTORIAL_AUDITORIA.append(resultado_serializado)
    print(f"[LOG {dictamen.fecha}] Solicitud procesada para {cliente.nombre}: {dictamen.aprobado} ({dictamen.motivo})")
    return resultado_serializado


def ejecutar_flujo_credito(cedula: str, monto_solicitado: float, plazo_meses: int) -> dict:
    """
    Orquestador frontera que implementa estrictamente el ciclo:
    1. Leer Estado (Acciones de entrada)
    2. Calcular Decisión (Núcleo puro)
    3. Escribir Estado (Acciones de salida)
    """
    # --- FASE 1: LEER ESTADO (Impuro / Frontera de Entrada) ---
    cliente = leer_cliente_db(cedula)
    if cliente is None:
        raise ValueError(f"Cliente con cédula {cedula} no encontrado")

    score_buro = consultar_api_buro(cedula)
    fecha_hoy = obtener_fecha_actual_iso()

    solicitud = SolicitudEvaluacion(
        cliente=cliente,
        monto_solicitado=monto_solicitado,
        plazo_meses=plazo_meses,
        score_buro=score_buro,
        fecha_evaluacion_iso=fecha_hoy,
    )

    # --- FASE 2: CALCULAR DECISIÓN (Puro / Núcleo) ---
    dictamen = evaluar_solicitud_credito(solicitud)

    # --- FASE 3: ESCRIBIR ESTADO (Impuro / Frontera de Salida) ---
    return persistir_auditoria_y_log(cliente, dictamen)


if __name__ == "__main__":
    ejecutar_flujo_credito("0912345678", 1500.0, 12)
