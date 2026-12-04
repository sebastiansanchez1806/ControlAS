<template>
  <div class="dueno">
    <!-- Luces de fondo -->
    <div class="fondo" aria-hidden="true">
      <span class="orbe orbe-1"></span>
      <span class="orbe orbe-2"></span>
    </div>

    <!-- Header -->
    <header class="header">
      <button type="button" class="btn-icono" @click="volver" aria-label="Volver">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14.5 5.5L8 12l6.5 6.5" /></svg>
      </button>

      <div class="titulo-header">
        <span class="subtitulo">Panel del dueño</span>
        <h1 class="titulo-principal">Control de ventas</h1>
      </div>

      <div class="acciones-header">
        <button
          type="button"
          class="btn-facturas"
          @click="cargarHistorial"
          aria-label="Facturas generadas"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M6 3.5h12a1 1 0 0 1 1 1V21l-3-2-2 2-2-2-2 2-2-2-3 2V4.5a1 1 0 0 1 1-1z" />
            <path d="M9 8.5h6M9 12.5h6" />
          </svg>
          <span class="btn-facturas-texto">Facturas</span>
          <span v-if="turnosCerrados.length" class="btn-facturas-badge">{{ turnosCerrados.length }}</span>
        </button>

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
      </div>
    </header>

    <main class="contenedor">
      <!-- Error de carga -->
      <div v-if="errorCarga" class="alerta" role="alert">
        <span>No pudimos actualizar los datos. Revisa tu conexión.</span>
        <button type="button" class="alerta-btn" @click="actualizarVisita">Reintentar</button>
      </div>

      <!-- Resumen -->
      <section class="resumen" aria-label="Resumen de venta">
        <!-- Cargando por primera vez -->
        <template v-if="primeraCarga">
          <div class="sk sk-linea sk-corta"></div>
          <div class="sk sk-linea sk-grande"></div>
          <div class="sk-chips">
            <div class="sk sk-chip"></div>
            <div class="sk sk-chip"></div>
            <div class="sk sk-chip"></div>
            <div class="sk sk-chip"></div>
          </div>
        </template>

        <template v-else-if="hayTurnoAbierto">
          <div class="resumen-top">
            <span class="en-vivo"><span class="en-vivo-punto"></span>Turno en curso</span>
            <span v-if="fechaInicio" class="resumen-fecha">Desde {{ formatearFechaHora(fechaInicio) }}</span>
          </div>

          <p class="resumen-label">Venta actual</p>
          <p class="resumen-valor">
            <span class="moneda">$</span>{{ formatearMoneda(ventaMostrada) }}
          </p>

          <!-- Datos clave -->
          <div class="chips">
            <div class="chip">
              <span class="chip-valor">{{ unidadesTotales }}</span>
              <span class="chip-label">Unidades</span>
            </div>
            <div class="chip">
              <span class="chip-valor">{{ resumenPorProducto.length }}</span>
              <span class="chip-label">Productos</span>
            </div>
            <div class="chip chip-gasto">
              <span class="chip-valor">$ {{ formatearMoneda(totalGastosActual) }}</span>
              <span class="chip-label">Gastos</span>
            </div>
            <div class="chip chip-neto">
              <span class="chip-valor">$ {{ formatearMoneda(netoMostrado) }}</span>
              <span class="chip-label">Neto parcial</span>
            </div>
          </div>

          <!-- Gastos en tiempo real -->
          <div v-if="gastosActuales.length > 0" class="gastos-actuales">
            <div class="gastos-header">
              <span class="punto punto-gasto"></span>
              <strong>Gastos del turno</strong>
              <span class="gastos-cuenta">{{ gastosActuales.length }}</span>
              <span class="gastos-total">− $ {{ formatearMoneda(totalGastosActual) }}</span>
            </div>

            <TransitionGroup name="gasto" tag="ul" class="gastos-lista">
              <li v-for="g in gastosVisiblesActuales" :key="g.id ?? g.concepto + g.precio">
                <span class="gasto-concepto">{{ g.concepto }}</span>
                <strong>− $ {{ formatearMoneda(g.precio) }}</strong>
              </li>
            </TransitionGroup>

            <button
              v-if="gastosActuales.length > LIMITE_GASTOS"
              type="button"
              class="ver-mas"
              :aria-expanded="verTodosGastos"
              @click="verTodosGastos = !verTodosGastos"
            >
              {{ verTodosGastos ? 'Ver menos' : `Ver ${gastosActuales.length - LIMITE_GASTOS} más` }}
              <svg viewBox="0 0 24 24" aria-hidden="true" :class="{ abierto: verTodosGastos }">
                <path d="M6 9.5l6 6 6-6" />
              </svg>
            </button>
          </div>

          <p class="resumen-fecha resumen-consulta">Actualizado a las {{ formatearHora(horaVisita) }}</p>
        </template>

        <template v-else>
          <div class="sin-turno">
            <span class="sin-turno-icono" aria-hidden="true">
              <svg viewBox="0 0 24 24">
                <circle cx="12" cy="12" r="8.5" />
                <path d="M12 7.5V12l3 2" />
              </svg>
            </span>
            <p class="sin-turno-titulo">No hay turno activo</p>
            <p class="sin-turno-texto">
              Cuando un administrador inicie un turno, las ventas aparecerán aquí.
            </p>
          </div>
        </template>
      </section>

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
          <li
            v-for="(item, i) in resumenVisibles"
            :key="item.nombre"
            class="fila"
            :class="{ 'fila-podio': item.puesto <= 3 && !busqueda }"
            :style="{ '--i': i % tamanoLote }"
          >
            <span class="fila-rank" :class="'rank-' + (item.puesto <= 3 ? item.puesto : 'n')">{{ item.puesto }}</span>
            <img :src="item.imagen" :alt="item.nombre" class="fila-img" loading="lazy" decoding="async" />
            <div class="fila-info">
              <strong class="fila-nombre">{{ item.nombre }}</strong>
              <span class="fila-barra" aria-hidden="true">
                <span class="fila-barra-fill" :style="{ width: porcentajeDe(item) + '%' }"></span>
              </span>
            </div>
            <span class="fila-cant">
              <strong>{{ item.cantidadVendida }}</strong>
              <small>{{ item.cantidadVendida === 1 ? 'vendido' : 'vendidos' }}</small>
            </span>
          </li>
        </ul>

        <p v-else-if="busqueda" class="vacio">
          Ningún producto coincide con “{{ busqueda }}”. Prueba con otro nombre.
        </p>
        <p v-else class="vacio">Todavía no hay productos vendidos en este turno.</p>

        <div v-if="hayMasPorCargar" ref="centinela" class="cargando" role="status" aria-live="polite">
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
              <li v-for="(turno, i) in turnosCerrados" :key="turno.id" :style="{ '--i': Math.min(i, 8) }" class="factura-li">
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
                <span>Ingresos $ {{ formatearMoneda(turnoSeleccionado.total_ingresos) }}</span>
                <span class="neto-menos">−</span>
                <span>Gastos $ {{ formatearMoneda(turnoSeleccionado.total_gastos) }}</span>
              </span>
            </div>

            <div class="bloque">
              <div class="bloque-cabecera">
                <h3>Productos vendidos</h3>
                <span>{{ ventasDetalle.length }}</span>
              </div>
              <ul v-if="ventasDetalle.length" class="items">
                <li
                  v-for="(item, i) in ventasDetalle"
                  :key="item.nombre + i"
                  class="item-venta"
                  :style="{ '--i': Math.min(i, 8) }"
                >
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

            <div class="bloque">
              <div class="bloque-cabecera">
                <h3>Gastos</h3>
                <span>{{ gastosUnicos.length }}</span>
              </div>

              <template v-if="gastosUnicos.length">
                <TransitionGroup name="gasto" tag="ul" class="items">
                  <li v-for="(g, i) in gastosVisiblesDetalle" :key="g.concepto + '|' + g.precio" class="item-gasto">
                    <span class="item-nombre">{{ g.concepto }}</span>
                    <strong class="item-precio item-precio-gasto">− $ {{ formatearMoneda(g.precio) }}</strong>
                  </li>
                </TransitionGroup>

                <button
                  v-if="gastosUnicos.length > LIMITE_GASTOS"
                  type="button"
                  class="ver-mas ver-mas-centro"
                  :aria-expanded="verTodosGastosDetalle"
                  @click="verTodosGastosDetalle = !verTodosGastosDetalle"
                >
                  {{ verTodosGastosDetalle ? 'Ver menos' : `Ver ${gastosUnicos.length - LIMITE_GASTOS} más` }}
                  <svg viewBox="0 0 24 24" aria-hidden="true" :class="{ abierto: verTodosGastosDetalle }">
                    <path d="M6 9.5l6 6 6-6" />
                  </svg>
                </button>
              </template>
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

/* ---------- Estado ---------- */
const horaVisita = ref(new Date())
const girando = ref(false)
const primeraCarga = ref(true)
const errorCarga = ref(false)
const gastosActuales = ref([])
const totalGastosActual = ref(0)
const ventasRealizadas = ref([])
const fechaInicio = ref(null)
const hayTurnoAbierto = ref(false)

const busqueda = ref('')
const tamanoLote = 8
const limiteVisible = ref(tamanoLote)

/* Gastos: ver más / ver menos */
const LIMITE_GASTOS = 3
const verTodosGastos = ref(false)
const verTodosGastosDetalle = ref(false)

const gastosVisiblesActuales = computed(() =>
  verTodosGastos.value ? gastosActuales.value : gastosActuales.value.slice(0, LIMITE_GASTOS)
)

/* ---------- Totales ---------- */
const ventaTotal = computed(() =>
  ventasRealizadas.value.reduce((suma, v) => suma + (v.total || 0), 0)
)

const unidadesTotales = computed(() =>
  ventasRealizadas.value.reduce((suma, v) => suma + (v.cantidad || 0), 0)
)

const netoParcial = computed(() => ventaTotal.value - (totalGastosActual.value || 0))

/* ---------- Números animados (cuentan hasta el valor nuevo) ---------- */
const prefiereMenosMovimiento = () =>
  typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

const crearContador = (fuente) => {
  const mostrado = ref(0)
  let raf = null
  const animar = (hasta) => {
    cancelAnimationFrame(raf)
    const desde = mostrado.value
    if (prefiereMenosMovimiento() || desde === hasta) {
      mostrado.value = hasta
      return
    }
    const duracion = 900
    const t0 = performance.now()
    const paso = (t) => {
      const p = Math.min(1, (t - t0) / duracion)
      const suave = 1 - Math.pow(1 - p, 3)
      mostrado.value = Math.round(desde + (hasta - desde) * suave)
      if (p < 1) raf = requestAnimationFrame(paso)
    }
    raf = requestAnimationFrame(paso)
  }
  watch(fuente, animar, { immediate: true })
  return { mostrado, parar: () => cancelAnimationFrame(raf) }
}

const contadorVenta = crearContador(ventaTotal)
const contadorNeto = crearContador(netoParcial)
const ventaMostrada = contadorVenta.mostrado
const netoMostrado = contadorNeto.mostrado

/* ---------- Productos ---------- */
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
  // Más vendido primero (puesto 1 = el que más se vende)
  return Object.values(mapa)
    .sort((a, b) => b.cantidadVendida - a.cantidadVendida)
    .map((item, i) => ({ ...item, puesto: i + 1 }))
})

const maxVendido = computed(() => resumenPorProducto.value[0]?.cantidadVendida || 1)
const porcentajeDe = (item) =>
  Math.max(6, Math.round((item.cantidadVendida / maxVendido.value) * 100))

const resumenFiltrado = computed(() => {
  const q = busqueda.value.toLowerCase().trim()
  if (!q) return resumenPorProducto.value
  return resumenPorProducto.value.filter((item) => item.nombre.toLowerCase().includes(q))
})

const resumenVisibles = computed(() => resumenFiltrado.value.slice(0, limiteVisible.value))
const hayMasPorCargar = computed(() => limiteVisible.value < resumenFiltrado.value.length)

/* ---------- Scroll infinito ---------- */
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
watch(busqueda, () => {
  limiteVisible.value = tamanoLote
})

/* ---------- Formatos ---------- */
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

const formatearHora = (d) =>
  d && !isNaN(d)
    ? new Intl.DateTimeFormat('es-CO', { hour: 'numeric', minute: '2-digit', hour12: true }).format(d)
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

const horaDe = (v) => formatearHora(aFecha(v))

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

/* ---------- Detalle de factura ---------- */
const turnoSeleccionado = ref(null)

const ventasDetalle = computed(() => turnoSeleccionado.value?.ventas || [])

const gastosUnicos = computed(() => {
  if (!turnoSeleccionado.value?.gastos) return []
  const mapa = new Map()
  for (const g of turnoSeleccionado.value.gastos) {
    const clave = `${g.concepto}|${g.precio}`
    if (!mapa.has(clave)) mapa.set(clave, g)
  }
  return Array.from(mapa.values())
})

const gastosVisiblesDetalle = computed(() =>
  verTodosGastosDetalle.value ? gastosUnicos.value : gastosUnicos.value.slice(0, LIMITE_GASTOS)
)

/* ---------- Datos del turno abierto ---------- */
const cargarDatos = async () => {
  if (!barId.value) {
    primeraCarga.value = false
    return
  }
  try {
    errorCarga.value = false
    const res = await axios.get(`${API_BASE_URL}/venta_1x1/turno_abierto_bar/${barId.value}`)
    if (res.data.existe) {
      hayTurnoAbierto.value = true
      fechaInicio.value = res.data.fecha_inicio ? new Date(res.data.fecha_inicio) : null
      gastosActuales.value = res.data.gastos || []
      totalGastosActual.value = res.data.total_gastos || 0
      ventasRealizadas.value = (res.data.ventas || []).map((v) => ({
        id: v.id,
        producto: v.nombre_producto,
        imagen: v.imagen || IMG_VACIA,
        cantidad: v.cantidad,
        total: v.subtotal
      }))
    } else {
      hayTurnoAbierto.value = false
      fechaInicio.value = null
      gastosActuales.value = []
      totalGastosActual.value = 0
      ventasRealizadas.value = []
    }
    if (gastosActuales.value.length <= LIMITE_GASTOS) verTodosGastos.value = false
    horaVisita.value = new Date()
  } catch (e) {
    console.error('Error cargando turno del bar:', e)
    errorCarga.value = true
  } finally {
    primeraCarga.value = false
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

/* ---------- Historial de facturas ---------- */
const mostrarHistorial = ref(false)
const cargandoHistorial = ref(false)
const errorHistorial = ref(false)
const turnosCerrados = ref([])

const pedirTurnosCerrados = async () => {
  const res = await axios.get(`${API_BASE_URL}/venta_1x1/turnos_cerrados/${barId.value}`)
  const lista = Array.isArray(res.data) ? res.data : []
  turnosCerrados.value = [...lista].sort((a, b) => new Date(b.fecha_fin) - new Date(a.fecha_fin))
}

const cargarHistorial = async () => {
  if (!barId.value) return
  mostrarHistorial.value = true
  cargandoHistorial.value = true
  errorHistorial.value = false
  try {
    await pedirTurnosCerrados()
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
  verTodosGastosDetalle.value = false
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

/* ---------- Ciclo de vida ---------- */
let temporizador = null

onMounted(() => {
  cargarDatos()
  // Trae el número de facturas en silencio para mostrarlo en el header
  if (barId.value) pedirTurnosCerrados().catch(() => {})
  // Refresco automático cada 30 s (solo si la pestaña está visible)
  temporizador = setInterval(() => {
    if (!document.hidden && !mostrarHistorial.value && !turnoSeleccionado.value) cargarDatos()
  }, 30000)
  window.addEventListener('keydown', alTeclear)
})

onBeforeUnmount(() => {
  observador?.disconnect()
  clearInterval(temporizador)
  contadorVenta.parar()
  contadorNeto.parar()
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
  --oro: #ffc94d;
  --plata: #cfd3dc;
  --bronce: #e0915a;
  --ease: cubic-bezier(0.2, 0.8, 0.2, 1);

  position: relative;
  min-height: 100vh;
  min-height: 100dvh;
  background: var(--bg);
  color: var(--texto);
  font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
  padding-bottom: max(32px, env(safe-area-inset-bottom));
  -webkit-text-size-adjust: 100%;
  overflow-x: hidden;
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

/* ---------- Fondo con luces ---------- */
.fondo {
  position: fixed;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  overflow: hidden;
}

.orbe {
  position: absolute;
  border-radius: 50%;
  filter: blur(70px);
  opacity: 0.55;
  will-change: transform;
}

.orbe-1 {
  top: -120px;
  right: -90px;
  width: 340px;
  height: 340px;
  background: rgba(255, 42, 133, 0.38);
  animation: flotar 14s ease-in-out infinite alternate;
}

.orbe-2 {
  top: 140px;
  left: -140px;
  width: 300px;
  height: 300px;
  background: rgba(91, 155, 255, 0.22);
  animation: flotar 18s ease-in-out infinite alternate-reverse;
}

@keyframes flotar {
  from { transform: translate3d(0, 0, 0) scale(1); }
  to { transform: translate3d(-40px, 50px, 0) scale(1.15); }
}

/* ---------- Header ---------- */
.header {
  position: sticky;
  top: 0;
  z-index: 10;
  display: grid;
  grid-template-columns: 44px minmax(0, 1fr) auto;
  align-items: center;
  gap: 8px;
  padding: calc(10px + env(safe-area-inset-top)) 12px 10px;
  background: rgba(11, 10, 12, 0.78);
  -webkit-backdrop-filter: blur(16px) saturate(140%);
  backdrop-filter: blur(16px) saturate(140%);
  border-bottom: 1px solid var(--borde);
}

.acciones-header {
  display: flex;
  align-items: center;
  gap: 8px;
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

/* Botón de facturas en el header */
.btn-facturas {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  height: 44px;
  padding: 0 14px 0 12px;
  overflow: hidden;
  background: linear-gradient(135deg, #ff2a85 0%, #ff5fa2 100%);
  border: none;
  border-radius: 14px;
  color: #fff;
  font-size: 0.88rem;
  font-weight: 800;
  cursor: pointer;
  box-shadow: 0 6px 18px rgba(255, 42, 133, 0.32);
  transition: transform 0.1s, box-shadow 0.2s;
  -webkit-tap-highlight-color: transparent;
}

.btn-facturas::after {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(110deg, transparent 30%, rgba(255, 255, 255, 0.45) 50%, transparent 70%);
  transform: translateX(-120%);
  animation: brillo 5s ease-in-out infinite 1.5s;
}

@keyframes brillo {
  0%, 60% { transform: translateX(-120%); }
  100% { transform: translateX(120%); }
}

.btn-facturas:active {
  transform: scale(0.95);
}

.btn-facturas svg {
  width: 20px;
  height: 20px;
  fill: none;
  stroke: #fff;
  stroke-width: 1.9;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.btn-facturas-badge {
  min-width: 20px;
  padding: 1px 6px;
  border-radius: 999px;
  background: rgba(0, 0, 0, 0.28);
  font-size: 0.72rem;
  font-weight: 800;
  text-align: center;
  font-variant-numeric: tabular-nums;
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
  font-size: 1.05rem;
  font-weight: 800;
  letter-spacing: -0.01em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* ---------- Layout ---------- */
.contenedor {
  position: relative;
  z-index: 1;
  max-width: 760px;
  margin: 0 auto;
  padding: 16px 14px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

/* ---------- Alerta de error ---------- */
.alerta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 14px;
  border-radius: 16px;
  background: rgba(255, 181, 71, 0.1);
  border: 1px solid rgba(255, 181, 71, 0.45);
  color: var(--ambar);
  font-size: 0.85rem;
  line-height: 1.35;
}

.alerta-btn {
  flex: none;
  padding: 8px 14px;
  background: transparent;
  border: 1px solid var(--ambar);
  border-radius: 10px;
  color: var(--ambar);
  font-weight: 800;
  font-size: 0.82rem;
  cursor: pointer;
}

/* ---------- Resumen ---------- */
.resumen {
  position: relative;
  overflow: hidden;
  padding: 20px 18px 16px;
  border-radius: 26px;
  border: 1px solid rgba(255, 42, 133, 0.45);
  background:
    radial-gradient(420px 200px at 100% 0%, rgba(255, 42, 133, 0.2), transparent 70%),
    var(--superficie);
  box-shadow: 0 20px 50px rgba(255, 42, 133, 0.08);
  animation: aparecer 0.6s var(--ease) both;
}

/* Reflejo que cruza la tarjeta */
.resumen::after {
  content: '';
  position: absolute;
  inset: 0;
  pointer-events: none;
  background: linear-gradient(115deg, transparent 40%, rgba(255, 255, 255, 0.05) 50%, transparent 60%);
  transform: translateX(-100%);
  animation: reflejo 7s ease-in-out infinite 1s;
}

@keyframes reflejo {
  0%, 55% { transform: translateX(-100%); }
  100% { transform: translateX(100%); }
}

@keyframes aparecer {
  from { opacity: 0; transform: translateY(14px); }
  to { opacity: 1; transform: none; }
}

.resumen > p {
  margin: 0;
}

.resumen-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}

.en-vivo {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 5px 11px 5px 9px;
  border-radius: 999px;
  background: rgba(255, 42, 133, 0.14);
  border: 1px solid rgba(255, 42, 133, 0.4);
  font-size: 0.75rem;
  font-weight: 700;
  color: var(--rosa-claro);
}

.en-vivo-punto {
  position: relative;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--rosa);
}

.en-vivo-punto::after {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: 50%;
  background: var(--rosa);
  animation: pulso 1.8s ease-out infinite;
}

@keyframes pulso {
  from { transform: scale(1); opacity: 0.7; }
  to { transform: scale(3.2); opacity: 0; }
}

.resumen-label {
  margin-top: 16px !important;
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--texto-suave);
}

.resumen-valor {
  margin-top: 2px !important;
  font-size: clamp(2.3rem, 12vw, 3.5rem);
  font-weight: 800;
  line-height: 1.05;
  letter-spacing: -0.03em;
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
  text-shadow: 0 0 40px rgba(255, 42, 133, 0.35);
}

.moneda {
  margin-right: 6px;
  font-size: 0.55em;
  font-weight: 700;
  color: var(--rosa-claro);
  vertical-align: 0.28em;
}

.resumen-fecha {
  font-size: 0.78rem;
  color: var(--texto-suave);
}

.resumen-consulta {
  margin-top: 14px !important;
  text-align: right;
}

/* Datos clave */
.chips {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  margin-top: 16px;
}

.chip {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  padding: 10px 12px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.06);
}

.chip-valor {
  font-size: 1.05rem;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
}

.chip-label {
  font-size: 0.72rem;
  color: var(--texto-suave);
}

.chip-gasto .chip-valor {
  color: var(--ambar);
}

.chip-neto {
  background: rgba(255, 42, 133, 0.1);
  border-color: rgba(255, 42, 133, 0.35);
}

.chip-neto .chip-valor {
  color: var(--rosa-claro);
}

/* Sin turno */
.sin-turno {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 14px 8px 10px;
  text-align: center;
}

.sin-turno-icono {
  display: grid;
  place-items: center;
  width: 56px;
  height: 56px;
  margin-bottom: 6px;
  border-radius: 18px;
  background: rgba(255, 42, 133, 0.12);
  border: 1px solid rgba(255, 42, 133, 0.35);
}

.sin-turno-icono svg {
  width: 28px;
  height: 28px;
  fill: none;
  stroke: var(--rosa-claro);
  stroke-width: 1.8;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.sin-turno-titulo {
  margin: 0;
  font-size: 1.15rem;
  font-weight: 800;
}

.sin-turno-texto {
  margin: 0;
  max-width: 280px;
  font-size: 0.85rem;
  line-height: 1.45;
  color: var(--texto-suave);
}

/* Esqueleto de carga */
.sk {
  border-radius: 12px;
  background: linear-gradient(90deg, var(--superficie-2) 25%, #2a262e 50%, var(--superficie-2) 75%);
  background-size: 200% 100%;
  animation: shimmer 1.3s linear infinite;
}

.sk-linea {
  height: 16px;
  margin-bottom: 12px;
}

.sk-corta { width: 40%; }
.sk-grande { width: 75%; height: 46px; margin-bottom: 18px; }

.sk-chips {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
}

.sk-chip { height: 54px; border-radius: 14px; }

@keyframes shimmer {
  to { background-position: -200% 0; }
}

/* ---------- Gastos del turno ---------- */
.gastos-actuales {
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px dashed var(--borde);
}

.gastos-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
  font-size: 0.9rem;
}

.gastos-cuenta {
  min-width: 22px;
  padding: 1px 8px;
  border-radius: 999px;
  background: rgba(255, 181, 71, 0.14);
  color: var(--ambar);
  font-size: 0.74rem;
  font-weight: 800;
  text-align: center;
}

.gastos-total {
  margin-left: auto;
  color: var(--ambar);
  font-weight: 800;
  font-variant-numeric: tabular-nums;
}

.punto {
  flex: none;
  width: 10px;
  height: 10px;
  border-radius: 50%;
}

.punto-gasto { background: var(--ambar); box-shadow: 0 0 10px rgba(255, 181, 71, 0.6); }

.gastos-lista {
  position: relative;
  margin: 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.gastos-lista li {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 9px 12px;
  border-left: 3px solid var(--ambar);
  border-radius: 10px;
  background: rgba(255, 181, 71, 0.06);
  font-size: 0.85rem;
  color: var(--texto-suave);
}

.gasto-concepto {
  min-width: 0;
  overflow-wrap: anywhere;
}

.gastos-lista strong {
  flex: none;
  color: var(--ambar);
  font-variant-numeric: tabular-nums;
}

/* Ver más / ver menos */
.ver-mas {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-top: 10px;
  padding: 8px 14px;
  background: transparent;
  border: 1px solid rgba(255, 181, 71, 0.4);
  border-radius: 999px;
  color: var(--ambar);
  font-size: 0.82rem;
  font-weight: 800;
  cursor: pointer;
  transition: background 0.15s, transform 0.1s;
  -webkit-tap-highlight-color: transparent;
}

.ver-mas:active {
  transform: scale(0.96);
  background: rgba(255, 181, 71, 0.12);
}

.ver-mas svg {
  width: 16px;
  height: 16px;
  fill: none;
  stroke: currentColor;
  stroke-width: 2.2;
  stroke-linecap: round;
  stroke-linejoin: round;
  transition: transform 0.3s var(--ease);
}

.ver-mas svg.abierto {
  transform: rotate(180deg);
}

.ver-mas-centro {
  display: flex;
  margin: 12px auto 0;
}

/* Animación al mostrar / ocultar gastos */
.gasto-enter-active,
.gasto-leave-active {
  transition: opacity 0.25s ease, transform 0.3s var(--ease);
}

.gasto-leave-active {
  position: absolute;
  left: 0;
  right: 0;
}

.gasto-enter-from,
.gasto-leave-to {
  opacity: 0;
  transform: translateY(-8px);
}

.gasto-move {
  transition: transform 0.3s var(--ease);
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
  transition: stroke 0.2s;
}

.buscador:focus-within .buscador-icono {
  stroke: var(--rosa-claro);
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
  transition: border-color 0.2s, box-shadow 0.2s;
}

.input-buscador::placeholder {
  color: var(--texto-suave);
}

.input-buscador:focus {
  outline: none;
  border-color: var(--rosa);
  box-shadow: 0 0 0 4px rgba(255, 42, 133, 0.16);
}

/* ---------- Panel de productos ---------- */
.panel {
  padding: 16px 12px 12px;
  background: var(--superficie);
  border: 1px solid var(--borde);
  border-radius: 26px;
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
  grid-template-columns: 28px 52px minmax(0, 1fr) auto;
  align-items: center;
  gap: 10px;
  padding: 10px;
  background: var(--superficie-2);
  border: 1px solid transparent;
  border-radius: 16px;
  animation: aparecer 0.45s var(--ease) both;
  animation-delay: calc(var(--i) * 45ms);
}

.fila-podio {
  border-color: rgba(255, 42, 133, 0.28);
  background:
    linear-gradient(90deg, rgba(255, 42, 133, 0.08), transparent 60%),
    var(--superficie-2);
}

.fila-rank {
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  border-radius: 50%;
  font-size: 0.78rem;
  font-weight: 800;
  color: var(--texto-suave);
  font-variant-numeric: tabular-nums;
}

.rank-1 { background: var(--oro); color: #3a2a00; box-shadow: 0 0 14px rgba(255, 201, 77, 0.5); }
.rank-2 { background: var(--plata); color: #2a2d34; }
.rank-3 { background: var(--bronce); color: #3a1b05; }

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
  line-clamp: 2;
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
  transform-origin: left center;
  animation: crecer 0.8s var(--ease) both;
  animation-delay: calc(var(--i) * 45ms + 150ms);
  transition: width 0.5s ease;
}

@keyframes crecer {
  from { transform: scaleX(0); }
  to { transform: scaleX(1); }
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
  -webkit-backdrop-filter: blur(5px);
  backdrop-filter: blur(5px);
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
  box-shadow: 0 -20px 60px rgba(0, 0, 0, 0.5), 0 -2px 30px rgba(255, 42, 133, 0.18);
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
  transition: transform 0.1s, border-color 0.15s;
  -webkit-tap-highlight-color: transparent;
}

.btn-cerrar:active {
  transform: scale(0.92);
  border-color: var(--rosa);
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

.factura-li {
  animation: aparecer 0.4s var(--ease) both;
  animation-delay: calc(var(--i) * 50ms);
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

@media (hover: hover) {
  .factura-item:hover {
    border-color: rgba(255, 42, 133, 0.6);
    background: #25212a;
  }
  .factura-item:hover .factura-flecha {
    transform: translateX(3px);
    stroke: var(--rosa-claro);
  }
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
  transition: transform 0.2s var(--ease), stroke 0.2s;
}

/* ---------- Detalle de factura ---------- */
.neto {
  position: relative;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 24px 16px;
  text-align: center;
  background:
    radial-gradient(300px 140px at 50% 0%, rgba(255, 255, 255, 0.2), transparent 70%),
    linear-gradient(135deg, #ff2a85 0%, #b80f5f 100%);
  border-radius: 22px;
  box-shadow: 0 10px 26px rgba(255, 42, 133, 0.3);
  animation: aparecer 0.5s var(--ease) both;
}

.neto::after {
  content: '';
  position: absolute;
  inset: 0;
  pointer-events: none;
  background: linear-gradient(115deg, transparent 40%, rgba(255, 255, 255, 0.16) 50%, transparent 60%);
  transform: translateX(-100%);
  animation: reflejo 6s ease-in-out infinite 0.8s;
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
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 4px 8px;
  margin-top: 6px;
  padding: 6px 12px;
  border-radius: 999px;
  background: rgba(0, 0, 0, 0.2);
  font-size: 0.78rem;
  color: rgba(255, 255, 255, 0.9);
  font-variant-numeric: tabular-nums;
}

.neto-menos {
  opacity: 0.7;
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
  position: relative;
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
  animation: aparecer 0.4s var(--ease) both;
  animation-delay: calc(var(--i) * 40ms + 150ms);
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
  line-clamp: 2;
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
  transition: transform 0.1s;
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
  transition: transform 0.35s var(--ease);
}

.hoja-enter-from,
.hoja-leave-to {
  opacity: 0;
}

.hoja-enter-from .hoja,
.hoja-leave-to .hoja {
  transform: translateY(80px);
}

/* ---------- Pantallas pequeñas ---------- */
@media (max-width: 420px) {
  .btn-facturas {
    padding: 0 12px;
  }
  .btn-facturas-texto {
    display: none;
  }
  .titulo-principal {
    font-size: 1rem;
  }
}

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
    grid-template-columns: 26px 44px minmax(0, 1fr) auto;
    gap: 8px;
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
  .chips {
    grid-template-columns: repeat(4, minmax(0, 1fr));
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

/* ---------- Accesibilidad: menos movimiento ---------- */
@media (prefers-reduced-motion: reduce) {
  .dueno *,
  .dueno *::before,
  .dueno *::after {
    animation: none !important;
    transition: none !important;
  }
}
</style>