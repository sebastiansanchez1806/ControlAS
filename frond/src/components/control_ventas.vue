<template>
  <div class="dueno">
    <!-- Header -->
    <header class="header">
      <button type="button" class="btn-icono" @click="volver" aria-label="Volver">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14.5 5.5L8 12l6.5 6.5" /></svg>
      </button>

      <div class="titulo-header">
        <span class="subtitulo">Panel del dueño</span>
        <h1 class="titulo-principal">Control de ventas</h1>
      </div>

      <button
        type="button"
        class="btn-icono btn-actualizar"
        :class="{ girando }"
        @click="actualizarVisita"
        aria-label="Actualizar datos"
      >
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path d="M20 11a8 8 0 1 0-2.3 5.7" />
          <path d="M20 4v7h-7" />
        </svg>
      </button>
    </header>

    <main class="contenedor">
      <!-- Resumen -->
      <section class="resumen" aria-label="Resumen de venta">
        <template v-if="hayTurnoAbierto">
          <p v-if="fechaInicio" class="resumen-fecha">
            Inicio: {{ formatearFechaHora(fechaInicio) }}
          </p>
          <p class="resumen-label">Venta actual</p>
          <p class="resumen-valor">
            <span class="moneda">$</span>{{ formatearMoneda(ventaTotal) }}
          </p>
          <p class="resumen-fecha">Consultado el {{ formatearFechaHora(horaVisita) }}</p>

          <div
            class="barra-metodos"
            role="img"
            :aria-label="`Efectivo ${pctEfectivo}%, transferencia ${100 - pctEfectivo}%`"
          >
            <span class="tramo tramo-efectivo" :style="{ width: pctEfectivo + '%' }"></span>
            <span class="tramo tramo-transf"></span>
          </div>

          <div class="metodos">
            <div class="metodo">
              <span class="punto punto-efectivo"></span>
              <div>
                <span class="metodo-nombre">Efectivo</span>
                <strong class="metodo-valor">$ {{ formatearMoneda(totalEfectivo) }}</strong>
              </div>
            </div>
            <div class="metodo">
              <span class="punto punto-transf"></span>
              <div>
                <span class="metodo-nombre">Transferencia</span>
                <strong class="metodo-valor">$ {{ formatearMoneda(totalTransferencia) }}</strong>
              </div>
            </div>
          </div>
        </template>

        <template v-else>
          <p class="resumen-label">Sin turno activo</p>
          <p class="resumen-valor" style="font-size: 1.4rem; opacity: 0.7;">
            Aún no hay ventas iniciadas
          </p>
          <p class="resumen-fecha">Cuando un administrador inicie un turno, aparecerá aquí.</p>
        </template>
      </section>

      <!-- Acceso a facturas -->
      <button type="button" class="acceso-facturas" @click="cargarHistorial">
        <span class="acceso-icono" aria-hidden="true">
          <svg viewBox="0 0 24 24">
            <path d="M6 3.5h12a1 1 0 0 1 1 1V21l-3-2-2 2-2-2-2 2-2-2-3 2V4.5a1 1 0 0 1 1-1z" />
            <path d="M9 8.5h6M9 12.5h6" />
          </svg>
        </span>
        <span class="acceso-textos">
          <strong>Facturas generadas</strong>
          <small>Revisa los turnos que ya cerraste</small>
        </span>
        <svg class="acceso-flecha" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M9.5 5.5L16 12l-6.5 6.5" />
        </svg>
      </button>

      <!-- Buscador -->
      <div class="buscador">
        <svg class="buscador-icono" viewBox="0 0 24 24" aria-hidden="true">
          <circle cx="11" cy="11" r="6.5" />
          <path d="M16 16l4.5 4.5" />
        </svg>
        <input
          v-model="busqueda"
          type="search"
          class="input-buscador"
          placeholder="Buscar producto"
          aria-label="Buscar producto"
          autocomplete="off"
        />
      </div>

      <!-- Productos -->
      <section class="panel" aria-labelledby="titulo-productos">
        <div class="panel-cabecera">
          <h2 id="titulo-productos">Vendido por producto</h2>
          <span class="panel-sub">{{ resumenVisibles.length }} de {{ resumenFiltrado.length }}</span>
        </div>

        <ul v-if="resumenVisibles.length > 0" class="lista">
          <li v-for="item in resumenVisibles" :key="item.nombre" class="fila">
            <span class="fila-rank" :class="{ top: item.puesto <= 3 }">{{ item.puesto }}</span>
            <img :src="item.imagen" :alt="item.nombre" class="fila-img" loading="lazy" decoding="async" />
            <div class="fila-info">
              <strong class="fila-nombre">{{ item.nombre }}</strong>
              <span class="fila-barra" aria-hidden="true">
                <span class="fila-barra-fill" :style="{ width: porcentajeDe(item) + '%' }"></span>
              </span>
            </div>
            <span class="fila-cant">
              <strong>{{ item.cantidadVendida }}</strong>
              <small>vendidos</small>
            </span>
          </li>
        </ul>

        <p v-else class="vacio">
          Ningún producto coincide con “{{ busqueda }}”. Prueba con otro nombre.
        </p>

        <div
          v-if="hayMasPorCargar"
          ref="centinela"
          class="cargando"
          role="status"
          aria-live="polite"
        >
          <span class="spinner" aria-hidden="true"></span>
          Cargando más productos…
        </div>
      </section>
    </main>

    <!-- Hoja: lista de facturas -->
    <Transition name="hoja">
      <div v-if="mostrarHistorial" class="hoja-fondo" @click.self="cerrarHistorial">
        <section class="hoja" role="dialog" aria-modal="true" aria-labelledby="titulo-historial">
          <span class="hoja-agarre" aria-hidden="true"></span>

          <header class="hoja-cabecera">
            <div>
              <h2 id="titulo-historial">Facturas generadas</h2>
              <p v-if="!cargandoHistorial && !errorHistorial">
                {{ turnosCerrados.length }}
                {{ turnosCerrados.length === 1 ? 'turno cerrado' : 'turnos cerrados' }}
              </p>
            </div>
            <button type="button" class="btn-cerrar" @click="cerrarHistorial" aria-label="Cerrar">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 6.5l11 11M17.5 6.5l-11 11" /></svg>
            </button>
          </header>

          <div class="hoja-cuerpo">
            <div v-if="cargandoHistorial" class="estado" role="status" aria-live="polite">
              <span class="spinner spinner-grande" aria-hidden="true"></span>
              <p>Buscando tus facturas…</p>
            </div>

            <div v-else-if="errorHistorial" class="estado">
              <p class="estado-titulo">No pudimos cargar las facturas</p>
              <p>Revisa tu conexión e inténtalo otra vez.</p>
              <button type="button" class="btn-secundario" @click="cargarHistorial">Reintentar</button>
            </div>

            <div v-else-if="turnosCerrados.length === 0" class="estado">
              <p class="estado-titulo">Aún no hay facturas</p>
              <p>Cuando se cierre un turno, su factura aparecerá aquí.</p>
            </div>

            <ul v-else class="lista-facturas">
              <li v-for="turno in turnosCerrados" :key="turno.id">
                <button type="button" class="factura-item" @click="verDetalle(turno)">
                  <span class="factura-fecha" aria-hidden="true">
                    <strong>{{ diaDe(turno.fecha_fin) }}</strong>
                    <small>{{ mesDe(turno.fecha_fin) }}</small>
                  </span>

                  <span class="factura-centro">
                    <span class="factura-horas">
                      {{ horaDe(turno.fecha_inicio) }} – {{ horaDe(turno.fecha_fin) }}
                    </span>
                    <span v-if="duracionDe(turno)" class="factura-duracion">
                      {{ duracionDe(turno) }} de turno
                    </span>
                    <span class="mini-barra" aria-hidden="true">
                      <span class="mini-barra-fill" :style="{ width: pctEfectivoDe(turno) + '%' }"></span>
                    </span>
                  </span>

                  <span class="factura-total">
                    <strong>$ {{ formatearMoneda(turno.total_ingresos) }}</strong>
                    <small>ingresos</small>
                  </span>

                  <svg class="factura-flecha" viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M9.5 5.5L16 12l-6.5 6.5" />
                  </svg>
                </button>
              </li>
            </ul>
          </div>
        </section>
      </div>
    </Transition>

    <!-- Hoja: detalle de factura -->
    <Transition name="hoja">
      <div v-if="turnoSeleccionado" class="hoja-fondo hoja-fondo-detalle" @click.self="cerrarDetalle">
        <section class="hoja" role="dialog" aria-modal="true" aria-labelledby="titulo-detalle">
          <span class="hoja-agarre" aria-hidden="true"></span>

          <header class="hoja-cabecera">
            <div>
              <h2 id="titulo-detalle">Factura de turno</h2>
              <p>
                {{ formatearFechaHora(new Date(turnoSeleccionado.fecha_inicio)) }}
                →
                {{ formatearFechaHora(new Date(turnoSeleccionado.fecha_fin)) }}
              </p>
            </div>
            <button type="button" class="btn-cerrar" @click="cerrarDetalle" aria-label="Cerrar detalle">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 6.5l11 11M17.5 6.5l-11 11" /></svg>
            </button>
          </header>

          <div class="hoja-cuerpo">
            <div class="neto">
              <span class="neto-label">Neto del turno</span>
              <strong class="neto-valor">
                <span class="moneda">$</span>{{ formatearMoneda(turnoSeleccionado.total_neto) }}
              </strong>
              <span class="neto-formula">
                Ingresos $ {{ formatearMoneda(turnoSeleccionado.total_ingresos) }}
                − Gastos $ {{ formatearMoneda(turnoSeleccionado.total_gastos) }}
              </span>
            </div>

            <div class="desglose">
              <div class="desglose-item">
                <span class="punto punto-efectivo"></span>
                <span class="desglose-nombre">Efectivo</span>
                <strong>$ {{ formatearMoneda(turnoSeleccionado.total_efectivo) }}</strong>
              </div>
              <div class="desglose-item">
                <span class="punto punto-transf"></span>
                <span class="desglose-nombre">Transferencia</span>
                <strong>$ {{ formatearMoneda(turnoSeleccionado.total_transferencia) }}</strong>
              </div>
              <div class="desglose-item">
                <span class="punto punto-gasto"></span>
                <span class="desglose-nombre">Gastos</span>
                <strong>$ {{ formatearMoneda(turnoSeleccionado.total_gastos) }}</strong>
              </div>
            </div>

            <div class="bloque">
              <div class="bloque-cabecera">
                <h3>Productos vendidos</h3>
                <span>{{ (turnoSeleccionado.ventas || []).length }}</span>
              </div>

              <ul v-if="(turnoSeleccionado.ventas || []).length" class="items">
                <li v-for="(item, i) in turnoSeleccionado.ventas" :key="item.nombre + i" class="item-venta">
                  <img :src="item.imagen || IMG_VACIA" :alt="item.nombre" class="item-img" loading="lazy" />
                  <span class="item-info">
                    <strong class="item-nombre">{{ item.nombre }}</strong>
                    <small>{{ item.cantidad }} {{ item.cantidad === 1 ? 'unidad' : 'unidades' }}</small>
                  </span>
                  <strong class="item-precio">$ {{ formatearMoneda(item.subtotal) }}</strong>
                </li>
              </ul>
              <p v-else class="bloque-vacio">No se registraron ventas en este turno.</p>
            </div>

            <!-- Gastos (sin duplicados) -->
            <div class="bloque">
              <div class="bloque-cabecera">
                <h3>Gastos</h3>
                <span>{{ gastosUnicos.length }}</span>
              </div>

              <ul v-if="gastosUnicos.length" class="items">
                <li v-for="(g, i) in gastosUnicos" :key="i" class="item-gasto">
                  <span class="item-nombre">{{ g.concepto }}</span>
                  <strong class="item-precio item-precio-gasto">− $ {{ formatearMoneda(g.precio) }}</strong>
                </li>
              </ul>
              <p v-else class="bloque-vacio">Sin gastos registrados.</p>
            </div>
          </div>

          <footer class="hoja-pie">
            <button type="button" class="btn-prim" @click="cerrarDetalle">Listo</button>
          </footer>
        </section>
      </div>
    </Transition>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'
import axios from 'axios'
import { API_BASE_URL } from '@/config/api'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const IMG_VACIA =
  "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Crect width='24' height='24' fill='%232c2830'/%3E%3Cpath d='M7 16l3.5-4 2.5 3 2-2 2 3' fill='none' stroke='%23a39ca8' stroke-width='1.4' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E"

const barId = computed(() => route.params.barId || route.query.barId)

const horaVisita = ref(new Date())
const girando = ref(false)
const cargando = ref(true)

const ventasRealizadas = ref([])
const totalEfectivo = ref(0)
const totalTransferencia = ref(0)
const fechaInicio = ref(null)
const hayTurnoAbierto = ref(false)

const busqueda = ref('')
const tamanoLote = 8
const limiteVisible = ref(tamanoLote)

const ventaTotal = computed(() => totalEfectivo.value + totalTransferencia.value)

const pctEfectivo = computed(() =>
  ventaTotal.value ? Math.round((totalEfectivo.value / ventaTotal.value) * 100) : 0
)

const resumenPorProducto = computed(() => {
  const mapa = {}
  for (const venta of ventasRealizadas.value) {
    if (!mapa[venta.producto]) {
      mapa[venta.producto] = {
        nombre: venta.producto,
        imagen: venta.imagen || IMG_VACIA,
        cantidadVendida: 0
      }
    }
    mapa[venta.producto].cantidadVendida += venta.cantidad
  }
  return Object.values(mapa)
    .sort((a, b) => b.cantidadVendida - a.cantidadVendida)
    .map((item, i) => ({ ...item, puesto: i + 1 }))
    .reverse()
})

const maxVendido = computed(
  () => resumenPorProducto.value[resumenPorProducto.value.length - 1]?.cantidadVendida || 1
)
const porcentajeDe = (item) => Math.max(6, Math.round((item.cantidadVendida / maxVendido.value) * 100))

const resumenFiltrado = computed(() => {
  const q = busqueda.value.toLowerCase().trim()
  if (!q) return resumenPorProducto.value
  return resumenPorProducto.value.filter(item => item.nombre.toLowerCase().includes(q))
})

const resumenVisibles = computed(() => resumenFiltrado.value.slice(0, limiteVisible.value))
const hayMasPorCargar = computed(() => limiteVisible.value < resumenFiltrado.value.length)

const centinela = ref(null)
let observador = null
let cargandoLote = false

const cargarMas = () => {
  if (cargandoLote || !hayMasPorCargar.value) return
  cargandoLote = true
  setTimeout(() => {
    limiteVisible.value += tamanoLote
    cargandoLote = false
  }, 350)
}

const observar = () => {
  observador?.disconnect()
  if (!centinela.value) return
  observador = new IntersectionObserver(
    (entradas) => {
      if (entradas[0].isIntersecting) cargarMas()
    },
    { rootMargin: '0px 0px 200px 0px' }
  )
  observador.observe(centinela.value)
}

watch([centinela, limiteVisible], () => nextTick(observar), { flush: 'post' })
watch(busqueda, () => { limiteVisible.value = tamanoLote })

const formatearMoneda = (valor) => new Intl.NumberFormat('es-CO').format(valor || 0)

const formatearFechaHora = (d) =>
  d && !isNaN(d)
    ? new Intl.DateTimeFormat('es-CO', {
        day: 'numeric',
        month: 'short',
        hour: 'numeric',
        minute: '2-digit',
        hour12: true
      }).format(d)
    : '—'

const aFecha = (v) => {
  const d = new Date(v)
  return isNaN(d) ? null : d
}

const diaDe = (v) => {
  const d = aFecha(v)
  return d ? d.getDate() : '—'
}

const mesDe = (v) => {
  const d = aFecha(v)
  return d ? new Intl.DateTimeFormat('es-CO', { month: 'short' }).format(d).replace('.', '') : ''
}

const horaDe = (v) => {
  const d = aFecha(v)
  return d
    ? new Intl.DateTimeFormat('es-CO', { hour: 'numeric', minute: '2-digit', hour12: true }).format(d)
    : '—'
}

const duracionDe = (t) => {
  const ini = aFecha(t.fecha_inicio)
  const fin = aFecha(t.fecha_fin)
  if (!ini || !fin) return ''
  const ms = fin - ini
  if (!(ms > 0)) return ''
  const h = Math.floor(ms / 3600000)
  const m = Math.round((ms % 3600000) / 60000)
  return h ? `${h} h ${m} min` : `${m} min`
}

const pctEfectivoDe = (t) => {
  const ef = Number(t.total_efectivo) || 0
  const tr = Number(t.total_transferencia) || 0
  const total = ef + tr
  return total ? Math.round((ef / total) * 100) : 0
}

// Gastos sin duplicados
const gastosUnicos = computed(() => {
  if (!turnoSeleccionado.value?.gastos) return []
  const mapa = new Map()
  for (const g of turnoSeleccionado.value.gastos) {
    const clave = `${g.concepto}|${g.precio}`
    if (!mapa.has(clave)) {
      mapa.set(clave, g)
    }
  }
  return Array.from(mapa.values())
})

const cargarDatos = async () => {
  if (!barId.value) return
  try {
    cargando.value = true
    const res = await axios.get(`${API_BASE_URL}/venta_1x1/turno_abierto_bar/${barId.value}`)
    if (res.data.existe) {
      hayTurnoAbierto.value = true
      fechaInicio.value = res.data.fecha_inicio ? new Date(res.data.fecha_inicio) : null
      totalEfectivo.value = res.data.total_efectivo || 0
      totalTransferencia.value = res.data.total_transferencia || 0
      ventasRealizadas.value = (res.data.ventas || []).map(v => ({
        id: v.id,
        producto: v.nombre_producto,
        imagen: v.imagen || IMG_VACIA,
        cantidad: v.cantidad,
        total: v.subtotal,
        metodoPago: v.metodo_pago
      }))
    } else {
      hayTurnoAbierto.value = false
      fechaInicio.value = null
      totalEfectivo.value = 0
      totalTransferencia.value = 0
      ventasRealizadas.value = []
    }
    horaVisita.value = new Date()
  } catch (e) {
    console.error('Error cargando turno del bar:', e)
    hayTurnoAbierto.value = false
  } finally {
    cargando.value = false
  }
}

const actualizarVisita = async () => {
  girando.value = true
  await cargarDatos()
  setTimeout(() => (girando.value = false), 600)
}

const volver = () => {
  router.back()
}

const mostrarHistorial = ref(false)
const cargandoHistorial = ref(false)
const errorHistorial = ref(false)
const turnosCerrados = ref([])
const turnoSeleccionado = ref(null)

const cargarHistorial = async () => {
  if (!barId.value) return
  mostrarHistorial.value = true
  cargandoHistorial.value = true
  errorHistorial.value = false
  try {
    const res = await axios.get(`${API_BASE_URL}/venta_1x1/turnos_cerrados/${barId.value}`)
    const lista = Array.isArray(res.data) ? res.data : []
    turnosCerrados.value = [...lista].sort(
      (a, b) => new Date(b.fecha_fin) - new Date(a.fecha_fin)
    )
  } catch (e) {
    console.error('Error cargando historial:', e)
    errorHistorial.value = true
  } finally {
    cargandoHistorial.value = false
  }
}

const cerrarHistorial = () => {
  mostrarHistorial.value = false
}

const verDetalle = (turno) => {
  turnoSeleccionado.value = turno
}

const cerrarDetalle = () => {
  turnoSeleccionado.value = null
}

watch([mostrarHistorial, turnoSeleccionado], ([hist, det]) => {
  document.body.style.overflow = hist || det ? 'hidden' : ''
})

const alTeclear = (e) => {
  if (e.key !== 'Escape') return
  if (turnoSeleccionado.value) cerrarDetalle()
  else if (mostrarHistorial.value) cerrarHistorial()
}

onMounted(() => {
  cargarDatos()
  window.addEventListener('keydown', alTeclear)
})

onBeforeUnmount(() => {
  observador?.disconnect()
  window.removeEventListener('keydown', alTeclear)
  document.body.style.overflow = ''
})
</script>
<style scoped>
.dueno {
  --bg: #0b0a0c;
  --superficie: #161418;
  --superficie-2: #1f1c22;
  --borde: #2c2830;
  --texto: #f7f4f8;
  --texto-suave: #a39ca8;
  --rosa: #ff2a85;
  --rosa-claro: #ff7ab5;
  --azul: #5b9bff;
  --ambar: #ffb547;

  min-height: 100vh;
  min-height: 100dvh;
  background:
    radial-gradient(700px 380px at 90% -8%, rgba(255, 42, 133, 0.16), transparent 60%),
    radial-gradient(600px 320px at 0% 0%, rgba(91, 155, 255, 0.10), transparent 55%),
    var(--bg);
  color: var(--texto);
  font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
  padding-bottom: max(32px, env(safe-area-inset-bottom));
  -webkit-text-size-adjust: 100%;
}

.dueno *,
.dueno *::before,
.dueno *::after {
  box-sizing: border-box;
}

.dueno button,
.dueno input {
  font-family: inherit;
}

.dueno :focus-visible {
  outline: 2px solid var(--rosa-claro);
  outline-offset: 2px;
}

/* ---------- Header ---------- */
.header {
  position: sticky;
  top: 0;
  z-index: 10;
  display: grid;
  grid-template-columns: 44px 1fr 44px;
  align-items: center;
  gap: 8px;
  padding: calc(10px + env(safe-area-inset-top)) 12px 10px;
  background: rgba(11, 10, 12, 0.82);
  -webkit-backdrop-filter: blur(14px);
  backdrop-filter: blur(14px);
  border-bottom: 1px solid var(--borde);
}

.btn-icono {
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  padding: 0;
  background: var(--superficie);
  border: 1px solid var(--borde);
  border-radius: 14px;
  color: var(--texto);
  cursor: pointer;
  transition: background 0.15s, border-color 0.15s, transform 0.1s;
  -webkit-tap-highlight-color: transparent;
}

.btn-icono:active {
  transform: scale(0.94);
}

.btn-icono svg {
  width: 22px;
  height: 22px;
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.btn-actualizar {
  color: var(--rosa-claro);
  border-color: rgba(255, 42, 133, 0.5);
}

.btn-actualizar.girando svg {
  animation: girar 0.6s ease;
}

@keyframes girar {
  to { transform: rotate(360deg); }
}

.titulo-header {
  min-width: 0;
  text-align: center;
  line-height: 1.2;
}

.subtitulo {
  display: block;
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--rosa-claro);
}

.titulo-principal {
  margin: 2px 0 0;
  font-size: 1.1rem;
  font-weight: 800;
  letter-spacing: -0.01em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* ---------- Layout ---------- */
.contenedor {
  max-width: 760px;
  margin: 0 auto;
  padding: 16px 14px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

/* ---------- Resumen ---------- */
.resumen {
  padding: 20px 18px 18px;
  border-radius: 24px;
  border: 1px solid rgba(255, 42, 133, 0.45);
  background:
    radial-gradient(420px 200px at 100% 0%, rgba(255, 42, 133, 0.18), transparent 70%),
    var(--superficie);
}

.resumen > p {
  margin: 0;
}

.resumen-label {
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--texto-suave);
}

.resumen-valor {
  margin-top: 4px !important;
  font-size: clamp(2.1rem, 11vw, 3.2rem);
  font-weight: 800;
  line-height: 1.05;
  letter-spacing: -0.03em;
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
}

.moneda {
  margin-right: 6px;
  font-size: 0.55em;
  font-weight: 700;
  color: var(--rosa-claro);
  vertical-align: 0.28em;
}

.resumen-fecha {
  margin-top: 6px !important;
  font-size: 0.82rem;
  color: var(--texto-suave);
}

.barra-metodos {
  display: flex;
  height: 10px;
  margin-top: 18px;
  border-radius: 999px;
  overflow: hidden;
  background: var(--azul);
}

.tramo-efectivo {
  background: var(--rosa);
  transition: width 0.5s ease;
}

.tramo-transf {
  flex: 1;
}

.metodos {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
  margin-top: 14px;
}

.metodo {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  min-width: 0;
}

.punto {
  flex: none;
  width: 10px;
  height: 10px;
  margin-top: 5px;
  border-radius: 50%;
}

.punto-efectivo { background: var(--rosa); }
.punto-transf { background: var(--azul); }
.punto-gasto { background: var(--ambar); }

.metodo-nombre {
  display: block;
  font-size: 0.8rem;
  color: var(--texto-suave);
}

.metodo-valor {
  display: block;
  margin-top: 2px;
  font-size: 1rem;
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
}

/* ---------- Acceso a facturas ---------- */
.acceso-facturas {
  display: flex;
  align-items: center;
  gap: 14px;
  width: 100%;
  min-height: 72px;
  padding: 12px 14px;
  background: var(--superficie);
  border: 1px solid var(--borde);
  border-radius: 20px;
  color: var(--texto);
  text-align: left;
  cursor: pointer;
  transition: border-color 0.15s, transform 0.1s, background 0.15s;
  -webkit-tap-highlight-color: transparent;
}

.acceso-facturas:active {
  transform: scale(0.98);
  border-color: var(--rosa);
  background: var(--superficie-2);
}

.acceso-icono {
  flex: none;
  display: grid;
  place-items: center;
  width: 46px;
  height: 46px;
  border-radius: 14px;
  background: linear-gradient(135deg, #ff2a85 0%, #ff5fa2 100%);
  box-shadow: 0 6px 16px rgba(255, 42, 133, 0.28);
}

.acceso-icono svg {
  width: 24px;
  height: 24px;
  fill: none;
  stroke: #fff;
  stroke-width: 1.9;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.acceso-textos {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.acceso-textos strong {
  font-size: 1rem;
  font-weight: 800;
}

.acceso-textos small {
  font-size: 0.8rem;
  color: var(--texto-suave);
}

.acceso-flecha {
  flex: none;
  width: 22px;
  height: 22px;
  fill: none;
  stroke: var(--texto-suave);
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
}

/* ---------- Buscador ---------- */
.buscador {
  position: relative;
}

.buscador-icono {
  position: absolute;
  left: 14px;
  top: 50%;
  width: 20px;
  height: 20px;
  transform: translateY(-50%);
  fill: none;
  stroke: var(--texto-suave);
  stroke-width: 2;
  stroke-linecap: round;
  pointer-events: none;
}

.input-buscador {
  width: 100%;
  height: 50px;
  padding: 0 16px 0 44px;
  background: var(--superficie);
  border: 1px solid var(--borde);
  border-radius: 16px;
  color: var(--texto);
  font-size: 16px; /* evita el zoom automático en iOS */
  -webkit-appearance: none;
  appearance: none;
}

.input-buscador::placeholder {
  color: var(--texto-suave);
}

.input-buscador:focus {
  outline: none;
  border-color: var(--rosa);
  box-shadow: 0 0 0 3px rgba(255, 42, 133, 0.18);
}

/* ---------- Panel de productos ---------- */
.panel {
  padding: 16px 12px 12px;
  background: var(--superficie);
  border: 1px solid var(--borde);
  border-radius: 24px;
}

.panel-cabecera {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 8px;
  padding: 0 6px 12px;
}

.panel-cabecera h2 {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 800;
}

.panel-sub {
  font-size: 0.8rem;
  color: var(--texto-suave);
  white-space: nowrap;
}

.lista {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.fila {
  display: grid;
  grid-template-columns: 22px 52px minmax(0, 1fr) auto;
  align-items: center;
  gap: 10px;
  padding: 10px;
  background: var(--superficie-2);
  border-radius: 16px;
}

.fila-rank {
  font-size: 0.85rem;
  font-weight: 700;
  text-align: center;
  color: var(--texto-suave);
  font-variant-numeric: tabular-nums;
}

.fila-rank.top {
  color: var(--rosa-claro);
}

.fila-img {
  width: 52px;
  height: 52px;
  object-fit: cover;
  border-radius: 12px;
  background: var(--borde);
}

.fila-info {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}

.fila-nombre {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  font-size: 0.92rem;
  font-weight: 700;
  line-height: 1.25;
}

.fila-barra {
  display: block;
  height: 5px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.08);
  overflow: hidden;
}

.fila-barra-fill {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, var(--rosa), var(--rosa-claro));
  transition: width 0.5s ease;
}

.fila-cant {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  line-height: 1.1;
}

.fila-cant strong {
  font-size: 1.25rem;
  font-weight: 800;
  color: var(--rosa-claro);
  font-variant-numeric: tabular-nums;
}

.fila-cant small {
  margin-top: 2px;
  font-size: 0.7rem;
  color: var(--texto-suave);
}

.cargando {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  min-height: 56px;
  margin-top: 6px;
  font-size: 0.85rem;
  color: var(--texto-suave);
}

.spinner {
  width: 18px;
  height: 18px;
  border: 2px solid rgba(255, 42, 133, 0.25);
  border-top-color: var(--rosa);
  border-radius: 50%;
  animation: girar 0.7s linear infinite;
}

.spinner-grande {
  width: 30px;
  height: 30px;
  border-width: 3px;
}

.vacio {
  margin: 0;
  padding: 28px 16px;
  text-align: center;
  color: var(--texto-suave);
  line-height: 1.5;
}

/* =====================================================
   Hojas (bottom sheets): lista y detalle de facturas
   ===================================================== */
.hoja-fondo {
  position: fixed;
  inset: 0;
  z-index: 50;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  background: rgba(0, 0, 0, 0.72);
  -webkit-backdrop-filter: blur(4px);
  backdrop-filter: blur(4px);
}

.hoja-fondo-detalle {
  z-index: 60;
}

.hoja {
  display: flex;
  flex-direction: column;
  width: 100%;
  max-width: 560px;
  height: 92vh;
  height: 92dvh;
  background: linear-gradient(180deg, #1b181e 0%, #141217 100%);
  border: 1px solid var(--borde);
  border-bottom: 0;
  border-top: 2px solid var(--rosa);
  border-radius: 28px 28px 0 0;
  box-shadow: 0 -20px 60px rgba(0, 0, 0, 0.5);
  overflow: hidden;
}

.hoja-agarre {
  flex: none;
  width: 40px;
  height: 4px;
  margin: 10px auto 0;
  border-radius: 999px;
  background: var(--borde);
}

.hoja-cabecera {
  flex: none;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 16px 14px 20px;
  border-bottom: 1px solid var(--borde);
}

.hoja-cabecera > div {
  min-width: 0;
}

.hoja-cabecera h2 {
  margin: 0;
  font-size: 1.3rem;
  font-weight: 800;
  letter-spacing: -0.01em;
}

.hoja-cabecera p {
  margin: 4px 0 0;
  font-size: 0.85rem;
  color: var(--texto-suave);
}

.btn-cerrar {
  flex: none;
  display: grid;
  place-items: center;
  width: 40px;
  height: 40px;
  padding: 0;
  background: var(--superficie-2);
  border: 1px solid var(--borde);
  border-radius: 12px;
  color: var(--texto);
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}

.btn-cerrar:active {
  transform: scale(0.92);
}

.btn-cerrar svg {
  width: 20px;
  height: 20px;
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
}

.hoja-cuerpo {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  -webkit-overflow-scrolling: touch;
  padding: 16px 14px calc(20px + env(safe-area-inset-bottom));
}

.hoja-pie {
  flex: none;
  padding: 12px 14px calc(12px + env(safe-area-inset-bottom));
  background: rgba(20, 18, 23, 0.95);
  border-top: 1px solid var(--borde);
}

/* ---------- Estados (cargando / error / vacío) ---------- */
.estado {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  padding: 56px 20px;
  text-align: center;
  color: var(--texto-suave);
  line-height: 1.5;
}

.estado p {
  margin: 0;
}

.estado-titulo {
  font-size: 1.05rem;
  font-weight: 800;
  color: var(--texto);
}

.btn-secundario {
  min-height: 46px;
  margin-top: 8px;
  padding: 0 24px;
  background: var(--superficie-2);
  border: 1px solid var(--rosa);
  border-radius: 14px;
  color: var(--rosa-claro);
  font-size: 0.95rem;
  font-weight: 800;
  cursor: pointer;
}

.btn-secundario:active {
  transform: scale(0.96);
}

/* ---------- Lista de facturas ---------- */
.lista-facturas {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.factura-item {
  display: grid;
  grid-template-columns: 54px minmax(0, 1fr) auto 18px;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 12px;
  background: var(--superficie-2);
  border: 1px solid var(--borde);
  border-radius: 18px;
  color: var(--texto);
  text-align: left;
  cursor: pointer;
  transition: border-color 0.15s, transform 0.1s, background 0.15s;
  -webkit-tap-highlight-color: transparent;
}

.factura-item:active {
  transform: scale(0.985);
  border-color: var(--rosa);
}

.factura-fecha {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 54px;
  border-radius: 14px;
  background: rgba(255, 42, 133, 0.12);
  border: 1px solid rgba(255, 42, 133, 0.35);
  line-height: 1;
}

.factura-fecha strong {
  font-size: 1.3rem;
  font-weight: 800;
  color: var(--texto);
  font-variant-numeric: tabular-nums;
}

.factura-fecha small {
  margin-top: 3px;
  font-size: 0.7rem;
  font-weight: 700;
  color: var(--rosa-claro);
  text-transform: capitalize;
}

.factura-centro {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}

.factura-horas {
  font-size: 0.9rem;
  font-weight: 700;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.factura-duracion {
  font-size: 0.75rem;
  color: var(--texto-suave);
}

.mini-barra {
  display: block;
  height: 4px;
  margin-top: 5px;
  border-radius: 999px;
  background: var(--azul);
  overflow: hidden;
}

.mini-barra-fill {
  display: block;
  height: 100%;
  background: var(--rosa);
}

.factura-total {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  line-height: 1.15;
}

.factura-total strong {
  font-size: 1rem;
  font-weight: 800;
  color: var(--rosa-claro);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.factura-total small {
  margin-top: 2px;
  font-size: 0.7rem;
  color: var(--texto-suave);
}

.factura-flecha {
  width: 18px;
  height: 18px;
  fill: none;
  stroke: var(--texto-suave);
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
}

/* ---------- Detalle de factura ---------- */
.neto {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 22px 16px;
  text-align: center;
  background:
    radial-gradient(300px 140px at 50% 0%, rgba(255, 255, 255, 0.18), transparent 70%),
    linear-gradient(135deg, #ff2a85 0%, #b80f5f 100%);
  border-radius: 22px;
  box-shadow: 0 10px 26px rgba(255, 42, 133, 0.28);
}

.neto-label {
  font-size: 0.85rem;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.85);
}

.neto-valor {
  font-size: clamp(2rem, 10vw, 2.8rem);
  font-weight: 800;
  line-height: 1.1;
  letter-spacing: -0.02em;
  color: #fff;
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
}

.neto-valor .moneda {
  color: rgba(255, 255, 255, 0.8);
}

.neto-formula {
  margin-top: 4px;
  font-size: 0.78rem;
  color: rgba(255, 255, 255, 0.8);
  font-variant-numeric: tabular-nums;
}

.desglose {
  display: flex;
  flex-direction: column;
  margin-top: 12px;
  padding: 4px 14px;
  background: var(--superficie-2);
  border: 1px solid var(--borde);
  border-radius: 18px;
}

.desglose-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 13px 0;
}

.desglose-item + .desglose-item {
  border-top: 1px solid var(--borde);
}

.desglose-item .punto {
  margin-top: 0;
}

.desglose-nombre {
  flex: 1;
  font-size: 0.9rem;
  color: var(--texto-suave);
}

.desglose-item strong {
  font-size: 0.98rem;
  font-variant-numeric: tabular-nums;
}

.bloque {
  margin-top: 22px;
}

.bloque-cabecera {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 4px 10px;
}

.bloque-cabecera h3 {
  margin: 0;
  font-size: 1.02rem;
  font-weight: 800;
}

.bloque-cabecera span {
  min-width: 26px;
  padding: 2px 9px;
  border-radius: 999px;
  background: var(--superficie-2);
  border: 1px solid var(--borde);
  font-size: 0.78rem;
  font-weight: 700;
  text-align: center;
  color: var(--texto-suave);
}

.bloque-vacio {
  margin: 0;
  padding: 18px 14px;
  text-align: center;
  font-size: 0.88rem;
  color: var(--texto-suave);
  background: var(--superficie-2);
  border: 1px dashed var(--borde);
  border-radius: 16px;
}

.items {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.item-venta {
  display: grid;
  grid-template-columns: 46px minmax(0, 1fr) auto;
  align-items: center;
  gap: 12px;
  padding: 10px;
  background: var(--superficie-2);
  border-radius: 14px;
}

.item-img {
  width: 46px;
  height: 46px;
  object-fit: cover;
  border-radius: 11px;
  background: var(--borde);
}

.item-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.item-nombre {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  font-size: 0.9rem;
  font-weight: 700;
  line-height: 1.25;
}

.item-info small {
  font-size: 0.75rem;
  color: var(--texto-suave);
}

.item-precio {
  font-size: 0.95rem;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.item-gasto {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 13px 14px;
  background: var(--superficie-2);
  border-left: 3px solid var(--ambar);
  border-radius: 12px;
}

.item-gasto .item-nombre {
  font-weight: 600;
}

.item-precio-gasto {
  color: var(--ambar);
}

.btn-prim {
  width: 100%;
  min-height: 52px;
  background: linear-gradient(135deg, #ff2a85 0%, #ff5fa2 100%);
  color: #fff;
  border: none;
  border-radius: 14px;
  font-size: 1rem;
  font-weight: 800;
  cursor: pointer;
  box-shadow: 0 6px 16px rgba(255, 42, 133, 0.28);
  -webkit-tap-highlight-color: transparent;
}

.btn-prim:active {
  transform: scale(0.97);
}

/* ---------- Transiciones de las hojas ---------- */
.hoja-enter-active,
.hoja-leave-active {
  transition: opacity 0.22s ease;
}

.hoja-enter-active .hoja,
.hoja-leave-active .hoja {
  transition: transform 0.3s cubic-bezier(0.2, 0.8, 0.2, 1);
}

.hoja-enter-from,
.hoja-leave-to {
  opacity: 0;
}


.hoja-enter-from .hoja,
.hoja-leave-to .hoja {
  transform: translateY(60px);
}

/* ---------- Pantallas pequeñas ---------- */
@media (max-width: 380px) {
  .factura-item {
    grid-template-columns: 48px minmax(0, 1fr) auto;
    gap: 10px;
    padding: 10px;
  }
  .factura-flecha {
    display: none;
  }
  .factura-fecha {
    height: 48px;
  }
  .factura-fecha strong {
    font-size: 1.15rem;
  }
  .factura-total strong {
    font-size: 0.92rem;
  }
}

@media (max-width: 360px) {
  .fila {
    grid-template-columns: 44px minmax(0, 1fr) auto;
  }
  .fila-rank {
    display: none;
  }
  .fila-img {
    width: 44px;
    height: 44px;
  }
}

/* ---------- Tablet y escritorio ---------- */
@media (min-width: 640px) {
  .header {
    padding-left: 24px;
    padding-right: 24px;
  }
  .contenedor {
    padding: 24px;
    gap: 18px;
  }
  .resumen {
    padding: 28px;
  }
  .panel {
    padding: 20px 16px 16px;
  }
  .fila {
    padding: 12px 14px;
    gap: 14px;
  }
  .fila-img {
    width: 56px;
    height: 56px;
  }

  .hoja-fondo {
    align-items: center;
    padding: 24px;
  }
  .hoja {
    height: auto;
    max-height: 86vh;
    max-height: 86dvh;
    border: 1px solid var(--borde);
    border-top: 2px solid var(--rosa);
    border-radius: 26px;
  }
  .hoja-agarre {
    display: none;
  }
  .hoja-cabecera {
    padding-top: 20px;
  }
  .hoja-cuerpo {
    padding-bottom: 20px;
  }
  .hoja-pie {
    padding-bottom: 12px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .dueno *,
  .hoja-enter-active,
  .hoja-leave-active,
  .hoja-enter-active .hoja,
  .hoja-leave-active .hoja {
    animation: none !important;
    transition: none !important;
  }
}
</style>