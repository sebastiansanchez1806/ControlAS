"""Correo de cierre de venta 1x1 y reportes mensuales. Aquí NO se borra nada.
Reenviar un mes a mano (desde bar_backend):  python -m app.reportes 2026-12
"""
import csv
import io
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from html import escape

import pytz

from app import modelos
from app.envio import send_email
from conexion import SessionLocal

TZ = pytz.timezone("America/Bogota")


def pesos(v):
    return "$ " + f"{float(v or 0):,.0f}".replace(",", ".")


def hora(v):
    return v.strftime("%d/%m/%Y %I:%M %p") if v else "—"


def a_csv(encabezados, filas):
    def seguro(x):  # evita que Excel ejecute textos como fórmulas
        return "'" + x if isinstance(x, str) and x.startswith(("=", "+", "-", "@")) else x
    salida = io.StringIO()
    w = csv.writer(salida, delimiter=";")
    w.writerow(encabezados)
    w.writerows([[seguro(c) for c in f] for f in filas])
    return salida.getvalue()


def tabla(titulo, encabezados, filas):
    if not filas:
        return ""
    estilo = "padding:9px 8px;border-bottom:1px solid #eee;font-size:13px;text-align:"
    def fila(celdas, etiqueta="td"):
        return "<tr>" + "".join(
            f'<{etiqueta} style="{estilo}{"left" if i == 0 else "right"}">{escape(str(c))}</{etiqueta}>'
            for i, c in enumerate(celdas)) + "</tr>"
    return (f'<h3 style="margin:26px 0 8px;color:#e91e63">{escape(titulo)}</h3>'
            '<table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse">'
            + fila(encabezados, "th") + "".join(fila(f) for f in filas) + "</table>")


def plantilla(titulo, subtitulo, resumen, cuerpo):
    cajas = "".join(
        '<tr><td style="padding:10px 14px;background:#f6f6f9;border-bottom:3px solid #fff">'
        f'{escape(k)}</td><td style="padding:10px 14px;background:#f6f6f9;border-bottom:3px solid #fff;'
        f'text-align:right;font-weight:bold">{escape(str(v))}</td></tr>' for k, v in resumen)
    return f"""<!DOCTYPE html><html lang="es"><body style="margin:0;background:#eee;font-family:Arial,sans-serif;color:#222">
<div style="max-width:640px;margin:0 auto;background:#fff">
<div style="background:#111;padding:28px 20px;text-align:center;border-bottom:4px solid #e91e63">
<div style="color:#e91e63;font-weight:bold;letter-spacing:3px">CONTROL AS</div>
<h1 style="color:#fff;margin:8px 0;font-size:23px">{escape(titulo)}</h1>
<div style="color:#bbb;font-size:13px">{escape(subtitulo)}</div></div>
<div style="padding:20px"><table width="100%" cellpadding="0" cellspacing="0">{cajas}</table>{cuerpo}</div>
</div></body></html>"""


# ---------------------------- CIERRE DE VENTA 1x1 ----------------------------
def armar_correo_cierre(db, turno, ids, resumen):
    """Devuelve los argumentos de send_email, o None si el dueño no tiene correo."""
    bar = db.query(modelos.Bar).get(turno.bar_id)
    if not bar or not bar.dueno or not bar.dueno.correo:
        return None
    admin = db.query(modelos.Administrador).get(turno.administrador_id)
    ventas = db.query(modelos.VentaDetalle).filter(
        modelos.VentaDetalle.turno_id.in_(ids)).order_by(modelos.VentaDetalle.id).all()
    gastos = db.query(modelos.GastoTurno).filter(modelos.GastoTurno.turno_id.in_(ids)).all()

    productos = defaultdict(lambda: [0, 0.0])
    meseros = defaultdict(lambda: [0, 0.0])
    pagos = defaultdict(float)
    for v in ventas:
        for grupo, clave in ((productos, v.nombre_producto), (meseros, v.mesero_nombre or "Sin mesero")):
            grupo[clave][0] += v.cantidad
            grupo[clave][1] += v.subtotal
        pagos[v.metodo_pago] += v.subtotal

    mujeres = (resumen or {}).get("personas", [])
    cuerpo = (
        tabla("Productos vendidos", ["Producto", "Cant.", "Total"],
              [[n, c, pesos(t)] for n, (c, t) in productos.items()])
        + tabla("Ventas por mesero", ["Mesero", "Cant.", "Total"],
                [[n, c, pesos(t)] for n, (c, t) in meseros.items()])
        + tabla("Gastos", ["Concepto", "Valor"], [[g.concepto, pesos(g.precio)] for g in gastos])
        + tabla("Personal femenino", ["Nombre", "Turno", "Shows", "Coronitas", "Trago", "Ratos", "Total"],
                [[p["nombre"], pesos(p["valor_turno"]), p["shows"], p["coronitas"], pesos(p["trago"]),
                  pesos(p["ratos_total"]), pesos(p["total"])] for p in mujeres])
    )
    html = plantilla(
        f"Cierre de venta 1x1 · {bar.nombre}",
        f"Turno #{turno.id} · {admin.nombre if admin else 'Administrador'} · "
        f"{hora(turno.fecha_inicio)} a {hora(turno.fecha_fin)}",
        [("Venta total", pesos(sum(v.subtotal for v in ventas))),
         ("Efectivo", pesos(pagos["efectivo"])),
         ("Transferencia", pesos(sum(t for m, t in pagos.items() if m != "efectivo"))),
         ("Total gastos", pesos(turno.total_gastos)),
         ("TOTAL NETO", pesos(turno.total_neto))],
        cuerpo)
    detalle = a_csv(
        ["Hora", "Producto", "Cantidad", "Precio", "Subtotal", "Pago", "Mesero"],
        [[hora(v.fecha), v.nombre_producto, v.cantidad, v.precio_unitario, v.subtotal,
          v.metodo_pago, v.mesero_nombre or ""] for v in ventas])
    return {"to_email": bar.dueno.correo,
            "subject": f"🧾 Venta 1x1 {bar.nombre} · {hora(turno.fecha_fin)} · Neto {pesos(turno.total_neto)}",
            "html_content": html,
            "adjuntos": [(f"ventas_turno_{turno.id}.csv", detalle)]}


# ----------------------------- REPORTES MENSUALES ----------------------------
def rango_mes(mes=None):
    """'2026-12' -> (inicio, fin). Sin argumento: el mes anterior."""
    if mes:
        ini = datetime.strptime(mes, "%Y-%m")
    else:
        ultimo = datetime.now(TZ).date().replace(day=1) - timedelta(days=1)
        ini = datetime(ultimo.year, ultimo.month, 1)
    fin = datetime(ini.year + (ini.month == 12), ini.month % 12 + 1, 1)
    return ini, fin


def _facturas(db, bar, ini, fin):
    F, T = modelos.Factura, modelos.TurnoVenta
    cierres = db.query(F).filter(F.bar_id == bar.id, F.fecha >= ini.date(), F.fecha < fin.date()).all()
    turnos = db.query(T).filter(T.bar_id == bar.id, T.estado == "cerrado",
                                T.fecha_inicio >= ini, T.fecha_inicio < fin).all()
    filas = [["Cierre de caja", f.id, hora(f.hora), pesos(f.total_ingresos), pesos(f.total_gastos),
              pesos(f.total_neto)] for f in cierres]
    filas += [["Venta 1x1", t.id, hora(t.fecha_inicio), pesos(t.total_ingresos), pesos(t.total_gastos),
               pesos(t.total_neto)] for t in turnos]
    return ["Tipo", "N°", "Fecha", "Ingresos", "Gastos", "Neto"], filas


def _inventario(db, bar, ini, fin):
    F = modelos.FacturaInventario
    facturas = db.query(F).filter(F.bar_id == bar.id, F.fecha >= ini.date(), F.fecha < fin.date()).all()
    filas = [[f.fecha.strftime("%d/%m/%Y"), d.nombre_producto, d.cantidad,
              pesos(d.precio_unitario) if d.precio_unitario else "—",
              "Nuevo" if d.es_nuevo_producto else "Stock"]
             for f in facturas for d in f.detalles]
    return ["Fecha", "Producto", "Cantidad", "Precio", "Tipo"], filas


def _historial(db, bar, ini, fin):
    H = modelos.Historial
    items = db.query(H).filter(H.bar_id == bar.id, H.tiempo >= ini, H.tiempo < fin).order_by(H.tiempo).all()
    return ["Fecha", "Tipo", "Movimiento"], [[hora(h.tiempo), h.tipo, h.mensaje] for h in items]


def _tareas(db, bar, ini, fin):
    T, A = modelos.Tarea, modelos.Administrador
    tareas = db.query(T).join(A).filter(A.bar_id == bar.id, T.estado == "completada").all()
    filas = [[t.administrador.nombre, t.descripcion, (t.fecha_completada or t.fecha).strftime("%d/%m/%Y")]
             for t in tareas if ini.date() <= (t.fecha_completada or t.fecha) < fin.date()]
    return ["Administrador", "Tarea", "Completada"], filas


def enviar_reportes_mensuales(mes=None):
    ini, fin = rango_mes(mes)
    periodo = ini.strftime("%m/%Y")
    db = SessionLocal()
    try:
        for bar in db.query(modelos.Bar).all():
            if not bar.dueno or not bar.dueno.correo:
                print(f"⚠️ {bar.nombre}: el dueño no tiene correo")
                continue
            for nombre, consulta in (("Facturas y ventas", _facturas), ("Inventario", _inventario),
                                     ("Historial", _historial), ("Tareas completadas", _tareas)):
                try:  # si un reporte falla, los demás siguen
                    encabezados, filas = consulta(db, bar, ini, fin)
                    if not filas:
                        continue
                    nota = "<p>Se muestran los primeros 100 registros; el archivo adjunto los trae todos.</p>" if len(filas) > 100 else ""
                    send_email(
                        bar.dueno.correo,
                        f"📊 {nombre} {periodo} · {bar.nombre}",
                        plantilla(f"{nombre} · {bar.nombre}", f"Periodo {periodo}",
                                  [("Registros", len(filas))],
                                  nota + tabla("Detalle", encabezados, filas[:100])),
                        [(f"{nombre.replace(' ', '_')}_{ini:%Y_%m}.csv", a_csv(encabezados, filas))])
                except Exception as e:
                    db.rollback()
                    print(f"❌ {bar.nombre} / {nombre}: {e}")
    finally:
        db.close()


if __name__ == "__main__":
    enviar_reportes_mensuales(sys.argv[1] if len(sys.argv) > 1 else None)
