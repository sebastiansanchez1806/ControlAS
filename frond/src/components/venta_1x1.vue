<template>
  <div class="ventas">
    <!-- Header -->
    <header class="header">
      <button class="btn-volver" @click="volver" aria-label="Volver">
        <span class="volver-icono" aria-hidden="true">
          <svg viewBox="0 0 24 24"><path d="M14.5 5.5L8 12l6.5 6.5" /></svg>
        </span>
        <span class="txt-volver">Volver</span>
      </button>

      <button class="btn-cerrar-turno" @click="abrirModalResumen">Finalizar</button>

      <div class="turno-info">
        <template v-if="primeraVenta">
          <span class="turno-fecha">{{ formatearFecha(primeraVenta) }}</span>
          <strong class="turno-hora">Inicio {{ formatearHora(primeraVenta) }}</strong>
        </template>
        <span v-else class="turno-fecha">Sin ventas aún</span>
      </div>

      <section class="resumen" aria-label="Resumen de ventas">
        <div class="resumen-total">
          <span class="resumen-label">Venta total</span>
          <strong class="resumen-valor">$ {{ formatearMoneda(ventaTotal) }}</strong>
        </div>
        <div class="resumen-metodos">
          <div class="metodo">
            <span>💵 Efectivo</span>
            <strong>$ {{ formatearMoneda(totalEfectivo) }}</strong>
          </div>
          <div class="metodo">
            <span>📱 Transferencia</span>
            <strong>$ {{ formatearMoneda(totalTransferencia) }}</strong>
          </div>
        </div>
      </section>
    </header>

    <!-- Buscador -->
    <div class="filtros">
      <input
        v-model="busqueda"
        type="search"
        class="input-buscador"
        placeholder="Buscar bebida o producto..."
        aria-label="Buscar producto"
      />
    </div>

    <!-- Grid de productos -->
    <main class="grid-productos">
      <button
        v-for="producto in productosFiltrados"
        :key="producto.id"
        type="button"
        class="card-producto"
        :class="{ 'sin-stock': producto.stock <= 0 }"
        :disabled="producto.stock <= 0"
        @click="abrirModalVenta(producto)"
      >
        <div class="card-img">
          <img :src="producto.imagen" :alt="producto.nombre" loading="lazy" decoding="async" />
          <span
            class="stock-badge"
            :class="{ bajo: producto.stock > 0 && producto.stock <= 5, agotado: producto.stock <= 0 }"
          >
            {{ producto.stock > 0 ? 'Quedan ' + producto.stock : 'Agotado' }}
          </span>
        </div>
        <div class="card-info">
          <h3 class="producto-nombre">{{ producto.nombre }}</h3>
          <div class="card-pie">
            <p class="producto-precio">$ {{ formatearMoneda(producto.precio) }}</p>
            <span v-if="producto.stock > 0" class="card-add" aria-hidden="true">+</span>
          </div>
        </div>
      </button>

      <p v-if="productosFiltrados.length === 0" class="sin-resultados">
        No hay productos que coincidan con la búsqueda.
      </p>
    </main>

    <!-- Modal de venta (solo cierra con ✕, Cancelar o Finalizar Venta) -->
    <div v-if="productoSeleccionado" class="overlay">
      <div class="modal" role="dialog" aria-modal="true" @click.stop>
        <div class="modal-handle" aria-hidden="true"></div>

        <div class="modal-header">
          <img
            :src="productoSeleccionado.imagen"
            :alt="productoSeleccionado.nombre"
            class="modal-img"
          />
          <div class="modal-header-texto">
            <h2 class="modal-titulo">{{ productoSeleccionado.nombre }}</h2>
            <p class="modal-sub">$ {{ formatearMoneda(productoSeleccionado.precio) }} c/u</p>
            <p class="modal-sub">Disponibles: <strong>{{ productoSeleccionado.stock }}</strong></p>
          </div>
          <button type="button" class="btn-x" @click="cerrarModal" aria-label="Cerrar">✕</button>
        </div>

        <form class="modal-body" @submit.prevent="finalizarVenta">
          <div class="campo">
            <label for="input-cantidad">Cantidad a vender *</label>
            <div class="control-cantidad">
              <button type="button" class="btn-cant" @click="cambiarCantidad(-1)" aria-label="Restar">−</button>
              <input
                id="input-cantidad"
                v-model.number="cantidad"
                type="number"
                inputmode="numeric"
                min="1"
                :max="productoSeleccionado.stock"
                step="1"
                required
                class="input-cantidad"
                :class="{ 'input-error': (intentoEnvio && (!cantidad || cantidad < 1)) || excedeStock }"
              />
              <button
                type="button"
                class="btn-cant"
                :disabled="cantidad >= productoSeleccionado.stock"
                @click="cambiarCantidad(1)"
                aria-label="Sumar"
              >
                +
              </button>
            </div>
            <span v-if="intentoEnvio && (!cantidad || cantidad < 1)" class="mensaje-error">
              La cantidad es obligatoria y debe ser mínimo 1.
            </span>
            <div v-if="excedeStock" :key="cantidad" class="alerta-roja" role="alert">
              <span aria-hidden="true">⚠️</span>
              <span>
                No hay tantos productos. Solo
                {{ productoSeleccionado.stock === 1 ? 'queda 1 disponible' : 'quedan ' + productoSeleccionado.stock + ' disponibles' }}.
              </span>
            </div>
          </div>

          <div class="campo">
            <label>Método de pago *</label>
            <div class="opciones-pago" :class="{ error: intentoEnvio && !metodoPago }">
              <button
                type="button"
                class="btn-pago"
                :class="{ seleccionado: metodoPago === 'efectivo' }"
                @click="metodoPago = 'efectivo'"
              >
                💵 Efectivo
              </button>
              <button
                type="button"
                class="btn-pago"
                :class="{ seleccionado: metodoPago === 'transferencia' }"
                @click="metodoPago = 'transferencia'"
              >
                📱 Transferencia
              </button>
            </div>
            <div v-if="intentoEnvio && !metodoPago" class="alerta-roja" role="alert">
              <span aria-hidden="true">⚠️</span>
              <span>Selecciona un método de pago: Efectivo o Transferencia.</span>
            </div>
          </div>

          <div class="total-recibir">
            <span>Debes recibir</span>
            <strong>$ {{ formatearMoneda(totalAPagar) }}</strong>
          </div>

          <div class="acciones">
            <button type="button" class="btn-sec" @click="cerrarModal">Cancelar</button>
            <button type="submit" class="btn-prim">Finalizar venta</button>
          </div>
        </form>
      </div>
    </div>

    <!-- Modal de resumen -->
    <!-- Solo cierra con ✕, Seguir vendiendo o Finalizar -->
    <div v-if="mostrarResumenFinal" class="overlay">
      <div class="modal modal-resumen" role="dialog" aria-modal="true" @click.stop>
        <div class="modal-handle" aria-hidden="true"></div>

        <div class="modal-header">
          <div class="modal-header-texto">
            <h2 class="modal-titulo">Resumen de ventas</h2>
          </div>
          <button type="button" class="btn-x" @click="cerrarModalResumen" aria-label="Cerrar">✕</button>
        </div>

        <div class="modal-body">
          <dl class="datos-turno">
            <div class="dato"><dt>Primera venta</dt><dd>{{ formatearFechaHora(primeraVenta) }}</dd></div>
            <div class="dato"><dt>Finalización</dt><dd>{{ formatearFechaHora(horaFin) }}</dd></div>
          </dl>

          <div class="total-hero">
            <span class="total-hero-label">Total vendido</span>
            <strong class="total-hero-valor">$ {{ formatearMoneda(ventaTotal) }}</strong>
            <span class="total-hero-sub">
              {{ ventasRealizadas.length }} {{ ventasRealizadas.length === 1 ? 'venta' : 'ventas' }}
              · {{ unidadesTotales }} {{ unidadesTotales === 1 ? 'unidad' : 'unidades' }}
            </span>
          </div>

          <div class="tarjetas-pagos">
            <div class="card-metodo efectivo">
              <span>💵 Efectivo</span>
              <strong>$ {{ formatearMoneda(totalEfectivo) }}</strong>
            </div>
            <div class="card-metodo transferencia">
              <span>📱 Transferencia</span>
              <strong>$ {{ formatearMoneda(totalTransferencia) }}</strong>
            </div>
          </div>

          <div class="seccion-productos">
            <span class="subtitulo">Cantidad vendida por producto</span>

            <div v-if="resumenPorProducto.length > 0" class="lista-scroll">
              <div v-for="item in resumenPorProducto" :key="item.nombre" class="fila-resumen">
                <img :src="item.imagen" :alt="item.nombre" class="fila-img" loading="lazy" decoding="async" />
                <span class="fila-nombre">{{ item.nombre }}</span>
                <span class="fila-cant">{{ item.cantidadTotal }} und</span>
                <span class="fila-subtotal">$ {{ formatearMoneda(item.subtotal) }}</span>
              </div>
            </div>

            <p v-else class="sin-ventas">Aún no hay ventas registradas en este turno.</p>
          </div>

          <div class="acciones">
            <button type="button" class="btn-sec" @click="cerrarModalResumen">Seguir vendiendo</button>
            <button type="button" class="btn-prim" @click="continuarAGastos">Continuar</button>
          </div>
        </div>
      </div>
    </div>

    <!-- Modal de gastos (solo se sale con Volver o Finalizar venta total) -->
    <div v-if="mostrarGastos" class="overlay">
      <div class="modal" role="dialog" aria-modal="true" @click.stop>
        <div class="modal-handle" aria-hidden="true"></div>

        <div class="modal-header">
          <div class="modal-header-texto">
            <h2 class="modal-titulo">Agrega gastos</h2>
            <p class="modal-sub">Anota lo que se gastó en el turno. Puedes agregar todos los que quieras.</p>
          </div>
        </div>

        <div class="modal-body">
          <form class="gasto-form" @submit.prevent="agregarGasto">
            <div class="gasto-campos">
              <div class="campo">
                <label for="gasto-concepto">Gasto</label>
                <input
                  id="gasto-concepto"
                  v-model="gastoConcepto"
                  type="text"
                  class="input-texto"
                  :class="{ 'input-error': intentoFinalizarGastos && gastoPendiente }"
                  placeholder="Ej: Hielo, gas, propina"
                  maxlength="40"
                  autocomplete="off"
                />
              </div>
              <div class="campo">
                <label for="gasto-precio">Precio</label>
                <input
                  id="gasto-precio"
                  :value="gastoPrecio"
                  type="text"
                  inputmode="numeric"
                  autocomplete="off"
                  class="input-texto"
                  :class="{ 'input-error': intentoFinalizarGastos && gastoPendiente }"
                  placeholder="0"
                  @input="formatearPrecioGasto"
                />
              </div>
            </div>
            <span v-if="errorGasto" class="mensaje-error">{{ errorGasto }}</span>
            <button type="submit" class="btn-agregar">+ Agregar gasto</button>
          </form>

          <div v-if="gastos.length > 0" ref="listaGastos" class="lista-scroll lista-gastos">
            <div v-for="g in gastos" :key="g.id" class="gasto-fila">
              <span class="gasto-nombre">{{ g.concepto }}</span>
              <span class="gasto-precio">$ {{ formatearMoneda(g.precio) }}</span>
              <button type="button" class="gasto-quitar" @click="quitarGasto(g.id)" aria-label="Quitar gasto">✕</button>
            </div>
          </div>
          <p v-else class="sin-ventas">Aún no hay gastos. Puedes continuar sin agregar.</p>

          <div class="total-recibir">
            <span>Total gastos</span>
            <strong>$ {{ formatearMoneda(totalGastos) }}</strong>
          </div>

          <div v-if="intentoFinalizarGastos && gastoPendiente" class="alerta-roja" role="alert">
            <span aria-hidden="true">⚠️</span>
            <span>Tienes un gasto escrito sin agregar. Pulsa «+ Agregar gasto» o borra lo escrito para poder finalizar.</span>
          </div>

          <div class="acciones">
            <button type="button" class="btn-sec" @click="volverAlResumen">Volver</button>
            <button type="button" class="btn-prim" @click="finalizarVentaTotal">Finalizar venta total</button>
          </div>
        </div>
      </div>
    </div>

    <!-- Factura final (solo se sale con Salir) -->
    <div v-if="mostrarFactura" class="overlay">
      <div class="modal modal-factura" role="dialog" aria-modal="true" @click.stop>
        <div class="factura">
          <div class="factura-cabecera">
            <div class="factura-sello">
              <svg viewBox="0 0 24 24" class="sello-check" aria-hidden="true">
                <path d="M5 12.5l4.5 4.5L19 7.5" />
              </svg>
            </div>
            <div>
              <h2 class="factura-titulo">Factura de turno</h2>
              <span class="factura-num">Turno finalizado</span>
            </div>
          </div>

          <div class="factura-cuerpo">
            <section class="fac-bloque bloque-resultado">
              <h3 class="fac-h">
                Resultado
                <span class="fac-h-sub">Lo que ganaste: venta menos gastos</span>
              </h3>
              <div class="total-hero">
                <span class="total-hero-label">Total final</span>
                <strong class="total-hero-valor">$ {{ formatearMoneda(gananciaNeta) }}</strong>
                <span class="total-hero-sub">Lo que queda después de pagar los gastos</span>
              </div>
              <div class="fac-cuenta">
                <div class="fac-cuenta-fila">
                  <span>Total de la venta</span>
                  <span>$ {{ formatearMoneda(ventaTotal) }}</span>
                </div>
                <div class="fac-cuenta-fila resta">
                  <span>− Total gastos</span>
                  <span>$ {{ formatearMoneda(totalGastos) }}</span>
                </div>
              </div>
            </section>

            <dl class="datos-turno">
              <div class="dato"><dt>Primera venta</dt><dd>{{ formatearFechaHora(primeraVenta) }}</dd></div>
              <div class="dato"><dt>Finalización</dt><dd>{{ formatearFechaHora(horaFin) }}</dd></div>
            </dl>

            <section class="fac-bloque bloque-gastos">
              <h3 class="fac-h">
                Gastos
                <span class="fac-h-sub">Lo que se gastó en el turno</span>
              </h3>
              <div v-if="gastos.length > 0" class="lista-scroll fac-lista fac-lista-gastos">
                <div v-for="g in gastos" :key="g.id" class="fac-gasto">
                  <span class="gasto-nombre">{{ g.concepto }}</span>
                  <span class="gasto-precio">− $ {{ formatearMoneda(g.precio) }}</span>
                </div>
              </div>
              <p v-else class="sin-ventas">Sin gastos registrados.</p>
              <div class="fac-suma">
                <span>Total gastos</span>
                <strong>$ {{ formatearMoneda(totalGastos) }}</strong>
              </div>
            </section>

            <section class="fac-bloque bloque-ventas">
              <h3 class="fac-h">
                Ventas
                <span class="fac-h-sub">Lo que se vendió y cómo se pagó</span>
              </h3>
              <div class="fac-totales">
                <div class="fac-venta">
                  <span>Total de la venta</span>
                  <strong>$ {{ formatearMoneda(ventaTotal) }}</strong>
                </div>
                <div class="tarjetas-pagos">
                  <div class="card-metodo efectivo">
                    <span>💵 En efectivo</span>
                    <strong>$ {{ formatearMoneda(totalEfectivo) }}</strong>
                  </div>
                  <div class="card-metodo transferencia">
                    <span>📱 En transferencia</span>
                    <strong>$ {{ formatearMoneda(totalTransferencia) }}</strong>
                  </div>
                </div>
              </div>
              <h4 class="fac-h2">Productos vendidos</h4>
              <div v-if="resumenPorProducto.length > 0" class="lista-scroll fac-lista">
                <div v-for="item in resumenPorProducto" :key="item.nombre" class="fila-resumen">
                  <img :src="item.imagen" :alt="item.nombre" class="fila-img" loading="lazy" decoding="async" />
                  <span class="fila-nombre">{{ item.nombre }}</span>
                  <span class="fila-cant">{{ item.cantidadTotal }} und</span>
                  <span class="fila-subtotal">$ {{ formatearMoneda(item.subtotal) }}</span>
                </div>
              </div>
              <p v-else class="sin-ventas">Sin ventas en este turno.</p>
            </section>
          </div>
        </div>

        <button type="button" class="btn-prim btn-salir" @click="salir">Salir</button>
      </div>
    </div>

    <!-- Aviso de venta exitosa -->
    <Transition name="toast" mode="out-in">
      <div v-if="toast" :key="toast.id" class="toast" role="status" aria-live="polite">
        <div class="toast-icono">
          <svg viewBox="0 0 24 24" class="toast-check" aria-hidden="true">
            <path d="M5 12.5l4.5 4.5L19 7.5" />
          </svg>
        </div>
        <div class="toast-texto">
          <strong>¡Venta exitosa!</strong>
          <span>{{ toast.cantidad }}× {{ toast.producto }}</span>
          <span class="toast-detalle">$ {{ formatearMoneda(toast.total) }} · {{ toast.metodo }}</span>
        </div>
        <span class="toast-barra" aria-hidden="true"></span>
      </div>
    </Transition>
  </div>
</template>

<script setup>
import { ref, computed, watch, nextTick, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { useAdminStore } from '@/stores/admin'
import axios from 'axios'
import { API_BASE_URL } from '@/config/api'
import Swal from 'sweetalert2'

const router = useRouter()
const adminStore = useAdminStore()

// -------------------------------------------------
// Estado
// -------------------------------------------------
const productos = ref([])
const cargandoProductos = ref(true)
const turnoId = ref(null)

const busqueda = ref('')
const productoSeleccionado = ref(null)
const cantidad = ref(1)
const metodoPago = ref('')
const intentoEnvio = ref(false)
const mostrarResumenFinal = ref(false)
const primeraVenta = ref(null)
const horaFin = ref(null)
const toast = ref(null)
const mostrarGastos = ref(false)
const mostrarFactura = ref(false)

const gastos = ref([])
const gastoConcepto = ref('')
const gastoPrecio = ref('')
const listaGastos = ref(null)
const errorGasto = ref('')
const intentoFinalizarGastos = ref(false)
let toastTimer = null

const ventasRealizadas = ref([])
const totalEfectivo = ref(0)
const totalTransferencia = ref(0)

// -------------------------------------------------
// Computed
// -------------------------------------------------
const ventaTotal = computed(() => totalEfectivo.value + totalTransferencia.value)
const gastoPendiente = computed(() => gastoConcepto.value.trim() !== '' || String(gastoPrecio.value) !== '')
const totalGastos = computed(() => gastos.value.reduce((suma, g) => suma + g.precio, 0))
const gananciaNeta = computed(() => ventaTotal.value - totalGastos.value)
const unidadesTotales = computed(() => ventasRealizadas.value.reduce((suma, v) => suma + v.cantidad, 0))

const resumenPorProducto = computed(() => {
  const mapa = {}
  for (const venta of ventasRealizadas.value) {
    if (!mapa[venta.producto]) {
      mapa[venta.producto] = {
        nombre: venta.producto,
        imagen: venta.imagen,
        cantidadTotal: 0,
        subtotal: 0
      }
    }
    mapa[venta.producto].cantidadTotal += venta.cantidad
    mapa[venta.producto].subtotal += venta.total
  }
  return Object.values(mapa)
})

const productosFiltrados = computed(() => {
  const texto = busqueda.value.toLowerCase().trim()
  const lista = texto
    ? productos.value.filter(p => p.nombre.toLowerCase().includes(texto))
    : [...productos.value]
  return lista.sort((a, b) => (a.stock <= 0) - (b.stock <= 0))
})

const totalAPagar = computed(() => {
  if (!productoSeleccionado.value || !cantidad.value || cantidad.value < 1) return 0
  return productoSeleccionado.value.precio * cantidad.value
})

const excedeStock = computed(() =>
  !!productoSeleccionado.value && Number(cantidad.value) > productoSeleccionado.value.stock
)

// -------------------------------------------------
// Formateadores
// -------------------------------------------------
const formatearMoneda = (valor) => new Intl.NumberFormat('es-CO').format(valor)
const formatearHora = (d) => d ? new Intl.DateTimeFormat('es-CO', { hour: 'numeric', minute: '2-digit', hour12: true }).format(d) : '—'
const formatearFecha = (d) => d ? new Intl.DateTimeFormat('es-CO', { weekday: 'short', day: 'numeric', month: 'short' }).format(d) : ''
const formatearFechaHora = (d) => d
  ? new Intl.DateTimeFormat('es-CO', { day: 'numeric', month: 'short', year: 'numeric', hour: 'numeric', minute: '2-digit', hour12: true }).format(d)
  : '—'

// -------------------------------------------------
// Carga de productos y turno
// -------------------------------------------------
const cargarProductos = async () => {
  try {
    cargandoProductos.value = true
    const res = await axios.get(`${API_BASE_URL}/productos_por_bar/${adminStore.bar_id}`)
    productos.value = (res.data || []).map(p => ({
      id: p.id,
      nombre: p.nombre,
      precio: p.precio,
      imagen: p.imagen || 'https://via.placeholder.com/150',
      stock: p.cantidad
    }))
  } catch (error) {
    console.error('Error cargando productos:', error)
  } finally {
    cargandoProductos.value = false
  }
}

const cargarTurnoAbierto = async () => {
  try {
    const res = await axios.get(
      `${API_BASE_URL}/venta_1x1/turno_abierto/${adminStore.bar_id}/${adminStore.id}`
    )
    if (res.data.existe) {
      turnoId.value = res.data.turno_id
      totalEfectivo.value = res.data.total_efectivo || 0
      totalTransferencia.value = res.data.total_transferencia || 0
      primeraVenta.value = res.data.fecha_inicio ? new Date(res.data.fecha_inicio) : null

      ventasRealizadas.value = (res.data.ventas || []).map(v => ({
        id: v.id,
        producto: v.nombre_producto,
        imagen: 'https://via.placeholder.com/150',
        cantidad: v.cantidad,
        total: v.subtotal,
        metodoPago: v.metodo_pago,
        producto_id: v.producto_id
      }))

      gastos.value = (res.data.gastos || []).map(g => ({
        id: g.id,
        concepto: g.concepto,
        precio: g.precio
      }))
    }
  } catch (e) {
    console.error('Error cargando turno abierto:', e)
  }
}

// -------------------------------------------------
// Lifecycle
// -------------------------------------------------
watch(
  [productoSeleccionado, mostrarResumenFinal, mostrarGastos, mostrarFactura],
  (abiertos) => {
    document.body.style.overflow = abiertos.some(Boolean) ? 'hidden' : ''
  }
)

onBeforeUnmount(() => {
  document.body.style.overflow = ''
  clearTimeout(toastTimer)
})

onMounted(async () => {
  await cargarProductos()
  await cargarTurnoAbierto()
})

// -------------------------------------------------
// Venta
// -------------------------------------------------
const mostrarToast = (datos) => {
  clearTimeout(toastTimer)
  toast.value = { id: Date.now(), ...datos }
  toastTimer = setTimeout(() => { toast.value = null }, 2800)
}

const abrirModalVenta = (producto) => {
  productoSeleccionado.value = producto
  cantidad.value = 1
  metodoPago.value = ''
  intentoEnvio.value = false
}

const cerrarModal = () => {
  productoSeleccionado.value = null
  cantidad.value = 1
  metodoPago.value = ''
  intentoEnvio.value = false
}

const cambiarCantidad = (delta) => {
  const nueva = (Number(cantidad.value) || 0) + delta
  const max = productoSeleccionado.value ? productoSeleccionado.value.stock : Infinity
  if (nueva >= 1 && nueva <= max) cantidad.value = nueva
}

const finalizarVenta = async () => {
  intentoEnvio.value = true
  const cantidadValida = cantidad.value && Number(cantidad.value) >= 1 && !excedeStock.value
  const metodoValido = metodoPago.value === 'efectivo' || metodoPago.value === 'transferencia'
  if (!cantidadValida || !metodoValido) return

  const montoVenta = totalAPagar.value

  // Crear turno si no existe
  if (!turnoId.value) {
    try {
      const resTurno = await axios.post(`${API_BASE_URL}/venta_1x1/iniciar_turno`, {
        bar_id: adminStore.bar_id,
        administrador_id: adminStore.id
      })
      turnoId.value = resTurno.data.turno_id
      if (!primeraVenta.value) primeraVenta.value = new Date()
    } catch (e) {
      Swal.fire({ icon: 'error', title: 'Error', text: 'No se pudo iniciar el turno' })
      return
    }
  }

  try {
    const res = await axios.post(`${API_BASE_URL}/venta_1x1/registrar_venta`, {
      turno_id: turnoId.value,
      producto_id: productoSeleccionado.value.id,
      nombre_producto: productoSeleccionado.value.nombre,
      precio_unitario: productoSeleccionado.value.precio,
      cantidad: Number(cantidad.value),
      subtotal: montoVenta,
      metodo_pago: metodoPago.value
    })

    // Actualizar stock local
    const prod = productos.value.find(p => p.id === productoSeleccionado.value.id)
    if (prod) prod.stock = res.data.stock_restante ?? Math.max(0, prod.stock - Number(cantidad.value))

    // Actualizar totales locales
    if (metodoPago.value === 'efectivo') totalEfectivo.value += montoVenta
    else totalTransferencia.value += montoVenta

    ventasRealizadas.value.push({
      id: Date.now(),
      hora: new Date(),
      producto: productoSeleccionado.value.nombre,
      imagen: productoSeleccionado.value.imagen,
      cantidad: Number(cantidad.value),
      total: montoVenta,
      metodoPago: metodoPago.value,
      producto_id: productoSeleccionado.value.id
    })

    mostrarToast({
      producto: productoSeleccionado.value.nombre,
      cantidad: Number(cantidad.value),
      total: montoVenta,
      metodo: metodoPago.value === 'efectivo' ? '💵 Efectivo' : '📱 Transferencia'
    })

    cerrarModal()
  } catch (error) {
    Swal.fire({
      icon: 'error',
      title: 'Error',
      text: error.response?.data?.detail || 'No se pudo registrar la venta'
    })
  }
}

// -------------------------------------------------
// Resumen y gastos
// -------------------------------------------------
const abrirModalResumen = () => {
  horaFin.value = new Date()
  mostrarResumenFinal.value = true
}

const cerrarModalResumen = () => { mostrarResumenFinal.value = false }

const continuarAGastos = () => {
  mostrarResumenFinal.value = false
  errorGasto.value = ''
  intentoFinalizarGastos.value = false
  mostrarGastos.value = true
}

const volverAlResumen = () => {
  mostrarGastos.value = false
  mostrarResumenFinal.value = true
}

const formatearPrecioGasto = (e) => {
  const digitos = e.target.value.replace(/\D/g, '').slice(0, 9)
  gastoPrecio.value = digitos ? new Intl.NumberFormat('es-CO').format(Number(digitos)) : ''
  e.target.value = gastoPrecio.value
}

const agregarGasto = async () => {
  const concepto = gastoConcepto.value.trim()
  const precio = Number(String(gastoPrecio.value).replace(/\D/g, ''))

  if (!concepto) { errorGasto.value = 'Escribe qué se gastó.'; return }
  if (!precio || precio < 1) { errorGasto.value = 'Escribe un precio mayor a 0.'; return }
  if (!turnoId.value) return

  try {
    await axios.post(`${API_BASE_URL}/venta_1x1/agregar_gasto`, {
      turno_id: turnoId.value,
      concepto,
      precio
    })

    gastos.value.push({ id: Date.now(), concepto, precio })
    gastoConcepto.value = ''
    gastoPrecio.value = ''
    errorGasto.value = ''
    intentoFinalizarGastos.value = false

    nextTick(() => {
      if (listaGastos.value) listaGastos.value.scrollTop = listaGastos.value.scrollHeight
    })
  } catch (e) {
    Swal.fire({ icon: 'error', title: 'Error', text: 'No se pudo guardar el gasto' })
  }
}

const quitarGasto = (id) => {
  gastos.value = gastos.value.filter(g => g.id !== id)
}

// -------------------------------------------------
// Cierre
// -------------------------------------------------
const finalizarVentaTotal = async () => {
  if (gastoPendiente.value) {
    intentoFinalizarGastos.value = true
    return
  }

  // Confirmación final
  const { isConfirmed } = await Swal.fire({
    icon: 'question',
    title: '¿Estás seguro?',
    html: `Se cerrará el turno con un total final de <strong>$ ${formatearMoneda(gananciaNeta.value)}</strong>.<br>Esta acción no se puede deshacer.`,
    showCancelButton: true,
    confirmButtonText: 'Sí, finalizar',
    cancelButtonText: 'Cancelar',
    reverseButtons: true,
    focusCancel: true,
    background: '#1c1c1c',
    color: '#ffffff',
    confirmButtonColor: '#ff2a85',
    cancelButtonColor: '#2e2e2e'
  })
  if (!isConfirmed) return

  if (!turnoId.value) {
    horaFin.value = new Date()
    mostrarGastos.value = false
    mostrarFactura.value = true
    return
  }

  try {
    await axios.post(`${API_BASE_URL}/venta_1x1/cerrar_turno`, {
      turno_id: turnoId.value,
      total_ingresos: ventaTotal.value,
      total_efectivo: totalEfectivo.value,
      total_transferencia: totalTransferencia.value,
      total_gastos: totalGastos.value,
      total_neto: gananciaNeta.value,
      gastos: gastos.value.map(g => ({ concepto: g.concepto, precio: g.precio }))
    })

    horaFin.value = new Date()
    mostrarGastos.value = false
    mostrarFactura.value = true
    turnoId.value = null
  } catch (e) {
    Swal.fire({
      icon: 'error',
      title: 'Error',
      text: 'No se pudo cerrar el turno',
      background: '#1c1c1c',
      color: '#ffffff',
      confirmButtonColor: '#ff2a85'
    })
  }
}

// -------------------------------------------------
// Navegación
// -------------------------------------------------
const salir = () => {
  mostrarFactura.value = false
  ventasRealizadas.value = []
  totalEfectivo.value = 0
  totalTransferencia.value = 0
  gastos.value = []
  gastoConcepto.value = ''
  gastoPrecio.value = ''
  primeraVenta.value = null
  horaFin.value = null
  busqueda.value = ''
  turnoId.value = null
  router.push({ name: 'administrador_parte' })
}

const volver = () => {
  router.push({ name: 'administrador_parte' })
}
</script>
<style scoped>
/* ───────── Tokens ───────── */
.ventas {
  --bg: #0a0a0a;
  --surface: #151515;
  --surface-2: #202020;
  --line: #2e2e2e;
  --text: #ffffff;
  --muted: #9b9b9b;
  --accent: #ff2a85;      /* rosado */
  --accent-ink: #ffffff;
  --cash: #ffffff;
  --transfer: #ff7ab5;
  --danger: #ff5fa2;
  --blue: #1570ef;

  min-height: 100vh;
  min-height: 100dvh;
  background:
    radial-gradient(900px 400px at 85% -10%, rgba(255, 42, 133, 0.10), transparent 60%),
    var(--bg);
  color: var(--text);
  font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
  padding-bottom: calc(32px + env(safe-area-inset-bottom));
  -webkit-tap-highlight-color: transparent;
}

.ventas *,
.ventas *::before,
.ventas *::after {
  box-sizing: border-box;
}

.ventas button {
  font-family: inherit;
  touch-action: manipulation;
}

.ventas :focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

/* ───────── Header ───────── */
.header {
  position: sticky;
  top: 0;
  z-index: 10;
  display: grid;
  grid-template-columns: auto 1fr auto;
  grid-template-areas:
    'volver turno cerrar'
    'resumen resumen resumen';
  gap: 10px;
  padding: calc(10px + env(safe-area-inset-top)) 14px 12px;
  background: #0a0a0a;
  border-bottom: 1px solid var(--line);
}

.btn-volver {
  grid-area: volver;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 44px;
  padding: 0 16px 0 5px;
  background: linear-gradient(135deg, #222222 0%, #151515 100%);
  color: var(--text);
  border: 1px solid #3a3a3a;
  border-radius: 999px;
  font-weight: 700;
  font-size: 0.95rem;
  cursor: pointer;
  transition: border-color 0.2s, transform 0.15s;
}

.btn-cerrar-turno {
  grid-area: cerrar;
  min-height: 42px;
  padding: 0 20px;
  background: linear-gradient(135deg, #ff2a85 0%, #ff5fa2 100%);
  color: #ffffff;
  border: none;
  border-radius: 12px;
  font-weight: 800;
  font-size: 0.95rem;
  cursor: pointer;
}

.btn-cerrar-turno:active,
.btn-volver:active {
  transform: scale(0.97);
}

.resumen {
  grid-area: resumen;
  display: grid;
  gap: 10px;
  padding: 14px 16px;
  background: linear-gradient(135deg, #1d1d1d 0%, #131313 100%);
  border: 1px solid #3a2330;
  border-radius: 18px;
  box-shadow: inset 3px 0 0 var(--accent);
}

.resumen-total {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 10px;
}

.resumen-label {
  color: var(--muted);
  font-size: 0.85rem;
  font-weight: 600;
}

.resumen-valor {
  font-size: 1.75rem;
  line-height: 1.1;
  color: var(--text);
  font-weight: 800;
  font-variant-numeric: tabular-nums;
}

.resumen-metodos {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  padding-top: 10px;
  border-top: 1px dashed var(--line);
}

.metodo {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  font-size: 0.78rem;
  color: var(--muted);
}

.metodo strong {
  font-size: 0.98rem;
  color: var(--text);
  font-variant-numeric: tabular-nums;
}

.metodo:last-child strong {
  color: var(--transfer);
}

/* ───────── Filtros ───────── */
.filtros {
  max-width: 1100px;
  margin: 0 auto;
  padding: 14px 14px 4px;
}

.input-buscador {
  width: 100%;
  height: 50px;
  padding: 0 16px 0 46px;
  background: var(--surface) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='20' height='20' fill='none' stroke='%239b9b9b' stroke-width='2' stroke-linecap='round'%3E%3Ccircle cx='9' cy='9' r='6.5'/%3E%3Cpath d='M14 14l4 4'/%3E%3C/svg%3E") no-repeat 16px center;
  border: 1px solid var(--line);
  border-radius: 16px;
  color: var(--text);
  font-size: 16px; /* evita el zoom automático en iOS */
  outline: none;
  transition: border-color 0.2s;
  -webkit-appearance: none;
  appearance: none;
}

.input-buscador::placeholder {
  color: var(--muted);
}

.input-buscador:focus {
  border-color: var(--accent);
}

/* ───────── Grid de productos ───────── */
.grid-productos {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  max-width: 1100px;
  margin: 0 auto;
  padding: 12px 14px;
}

.card-producto {
  display: flex;
  flex-direction: column;
  padding: 0;
  text-align: left;
  color: inherit;
  background: linear-gradient(180deg, #1c1c1c 0%, #131313 100%);
  border: 1px solid var(--line);
  border-radius: 18px;
  overflow: hidden;
  cursor: pointer;
  transition: border-color 0.2s, transform 0.15s;
  content-visibility: auto;           /* no pinta las cards fuera de pantalla */
  contain-intrinsic-size: auto 270px;
}

.card-producto:active {
  transform: scale(0.97);
}

.card-img {
  position: relative;
  width: 100%;
  aspect-ratio: 4 / 3;   /* mismo tamaño en todas las cards */
  flex-shrink: 0;
  overflow: hidden;
  background: #0d0d0d;
}

.card-img img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;     /* recorta para llenar sin deformar */
  object-position: center;
  display: block;
}

.card-info {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 8px;
  flex: 1;
  padding: 12px;
}

.producto-nombre {
  margin: 0;
  font-size: 0.95rem;
  line-height: 1.25;
  font-weight: 600;
  min-height: 2.5em;     /* reserva 2 líneas para que todas las cards midan igual */
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.producto-precio {
  margin: 0;
  font-size: 1.15rem;
  font-weight: 800;
  color: var(--accent);
  font-variant-numeric: tabular-nums;
}

.card-img::after {
  content: '';
  position: absolute;
  inset: auto 0 0 0;
  height: 40%;
  background: linear-gradient(to top, rgba(19, 19, 19, 0.9), transparent);
  pointer-events: none;
}

.card-pie {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.card-add {
  width: 32px;
  height: 32px;
  flex-shrink: 0;
  display: grid;
  place-items: center;
  background: var(--accent);
  color: #fff;
  border-radius: 50%;
  font-size: 1.3rem;
  font-weight: 700;
  line-height: 1;
}

.sin-resultados {
  grid-column: 1 / -1;
  text-align: center;
  color: var(--muted);
  padding: 40px 0;
}

/* ───────── Modales (bottom sheet en móvil) ───────── */
.overlay {
  position: fixed;
  inset: 0;
  z-index: 50;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  background: rgba(0, 0, 0, 0.8);
  animation: fade 0.18s ease-out;
}

.modal {
  width: 100%;
  max-width: 520px;
  max-height: 92vh;
  max-height: 92dvh;
  overflow-y: auto;
  overscroll-behavior: contain;
  background: linear-gradient(180deg, #1c1c1c 0%, #141414 100%);
  border: 1px solid var(--line);
  border-top: 2px solid var(--accent);
  border-bottom: none;
  border-radius: 24px 24px 0 0;
  padding: 8px 18px calc(18px + env(safe-area-inset-bottom));
  animation: subir 0.25s cubic-bezier(0.2, 0.8, 0.2, 1);
}

.modal-handle {
  width: 42px;
  height: 4px;
  margin: 4px auto 14px;
  background: var(--line);
  border-radius: 999px;
}

.modal-header {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--line);
}

.modal-img {
  width: 60px;
  height: 60px;
  flex-shrink: 0;
  object-fit: cover;
  border-radius: 12px;
  border: 1px solid var(--line);
}

.modal-header-texto {
  flex: 1;
  min-width: 0;
}

.modal-titulo {
  margin: 0;
  font-size: 1.15rem;
  line-height: 1.25;
}

.modal-sub {
  margin: 4px 0 0;
  color: var(--muted);
  font-size: 0.88rem;
}

.btn-x {
  flex-shrink: 0;
  width: 40px;
  height: 40px;
  display: grid;
  place-items: center;
  background: var(--surface-2);
  color: var(--muted);
  border: none;
  border-radius: 50%;
  font-size: 1rem;
  cursor: pointer;
}

.btn-x:hover {
  color: var(--text);
}

.modal-body {
  display: flex;
  flex-direction: column;
  gap: 18px;
  margin-top: 16px;
}

.campo label,
.subtitulo {
  display: block;
  margin-bottom: 8px;
  font-size: 0.88rem;
  font-weight: 600;
  color: var(--muted);
}

/* Cantidad */
.control-cantidad {
  display: grid;
  grid-template-columns: 52px 1fr 52px;
  gap: 10px;
}

.btn-cant {
  height: 52px;
  background: var(--surface-2);
  color: var(--text);
  border: 1px solid var(--line);
  border-radius: 14px;
  font-size: 1.6rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-cant:active {
  background: var(--line);
}

.input-cantidad {
  width: 100%;
  height: 52px;
  text-align: center;
  background: var(--bg);
  color: var(--text);
  border: 1px solid var(--line);
  border-radius: 14px;
  font-size: 1.4rem;
  font-weight: 800;
  outline: none;
  -moz-appearance: textfield;
  appearance: textfield;
}

.input-cantidad::-webkit-outer-spin-button,
.input-cantidad::-webkit-inner-spin-button {
  -webkit-appearance: none;
  margin: 0;
}

.input-cantidad:focus {
  border-color: var(--accent);
}

.input-error {
  border-color: var(--danger) !important;
}

.mensaje-error {
  display: block;
  margin-top: 6px;
  font-size: 0.82rem;
  color: var(--danger);
}

/* Método de pago */
.opciones-pago {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.btn-pago {
  min-height: 54px;
  padding: 8px;
  background: var(--surface-2);
  color: var(--text);
  border: 1.5px solid var(--line);
  border-radius: 14px;
  font-size: 0.95rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s, border-color 0.15s, color 0.15s;
}

.btn-pago.seleccionado::after {
  content: ' ✓';
}

.btn-pago.seleccionado {
  background: rgba(255, 42, 133, 0.16);
  border-color: var(--accent);
  color: var(--accent);
  font-weight: 800;
}

/* Totales */
.total-recibir {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  padding: 14px 16px;
  background: rgba(255, 42, 133, 0.07);
  border: 1px solid rgba(255, 42, 133, 0.35);
  border-radius: 16px;
  color: var(--muted);
}

.total-recibir strong {
  color: var(--text);
  font-size: 1.6rem;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
}

/* Acciones */
.acciones {
  display: grid;
  grid-template-columns: 1fr 1.4fr;
  gap: 10px;
}

.btn-sec,
.btn-prim {
  min-height: 52px;
  padding: 0 12px;
  border-radius: 14px;
  font-size: 1rem;
  font-weight: 800;
  cursor: pointer;
}

.btn-sec {
  background: var(--surface-2);
  color: var(--text);
  border: 1px solid var(--line);
}

.btn-prim {
  background: linear-gradient(135deg, #ff2a85 0%, #ff5fa2 100%);
  color: #ffffff;
  border: none;
  box-shadow: 0 6px 16px rgba(255, 42, 133, 0.28);
}

.btn-sec:active,
.btn-prim:active {
  transform: scale(0.97);
}

/* Resumen */
.lista-scroll {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 220px;
  overflow-y: auto;
  padding-right: 2px;
}

.lista-scroll::-webkit-scrollbar {
  width: 5px;
}

.lista-scroll::-webkit-scrollbar-thumb {
  background: var(--line);
  border-radius: 8px;
}

.fila-resumen {
  display: grid;
  grid-template-columns: 38px 1fr auto;
  grid-template-areas:
    'img nombre subtotal'
    'img cant subtotal';
  column-gap: 10px;
  align-items: center;
  padding: 8px 10px;
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 12px;
  flex-shrink: 0;
}

.fila-nombre {
  grid-area: nombre;
  font-size: 0.9rem;
  font-weight: 600;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.fila-cant {
  grid-area: cant;
  font-size: 0.8rem;
  color: var(--accent);
  font-weight: 700;
}

.fila-img {
  grid-area: img;
  width: 38px;
  height: 38px;
  object-fit: cover;
  border-radius: 8px;
}

.fila-subtotal {
  grid-area: subtotal;
  font-weight: 800;
  font-size: 0.95rem;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

.sin-ventas {
  margin: 0;
  padding: 18px 0;
  text-align: center;
  color: var(--muted);
  font-size: 0.9rem;
  border: 1px dashed var(--line);
  border-radius: 12px;
}

/* ───────── Turno, stock y horarios ───────── */
.turno-info {
  grid-area: turno;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-width: 0;
  line-height: 1.25;
  text-align: center;
}

.turno-fecha {
  font-size: 0.72rem;
  color: var(--muted);
  text-transform: capitalize;
}

.turno-hora {
  font-size: 0.85rem;
  color: var(--text);
  white-space: nowrap;
}

.stock-badge {
  position: absolute;
  top: 8px;
  left: 8px;
  z-index: 1;
  padding: 4px 10px;
  background: var(--blue);
  color: #ffffff;
  border-radius: 999px;
  font-size: 0.72rem;
  font-weight: 700;
  box-shadow: 0 2px 8px rgba(21, 112, 239, 0.45);
}

.stock-badge.bajo {
  box-shadow: 0 0 0 3px rgba(21, 112, 239, 0.35);
}

.stock-badge.agotado {
  background: #2e2e2e;
  color: var(--muted);
  box-shadow: none;
}

.card-producto.sin-stock {
  cursor: not-allowed;
  opacity: 0.55;
}

.card-producto.sin-stock img {
  filter: grayscale(1);
}

.card-producto.sin-stock:active {
  transform: none;
}

.btn-cant:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.modal-sub strong {
  color: var(--text);
}

/* ───────── Resumen de cierre ───────── */
.datos-turno {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin: 0;
  padding: 0 2px;
  font-size: 0.88rem;
}

.dato {
  display: flex;
  align-items: baseline;
}

.dato dt {
  flex: 1;
  display: flex;
  align-items: baseline;
  color: var(--muted);
}

.dato dt::after {
  content: '';
  flex: 1;
  margin: 0 8px;
  border-bottom: 1px dotted var(--line);
}

.dato dd {
  margin: 0;
  font-weight: 700;
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.total-hero {
  position: relative;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 20px 16px;
  text-align: center;
  background: linear-gradient(135deg, #ff2a85 0%, #b80f5f 100%);
  border-radius: 20px;
  box-shadow: 0 10px 26px rgba(255, 42, 133, 0.28);
}

.total-hero::after {
  content: '';
  position: absolute;
  top: -50px;
  right: -40px;
  width: 150px;
  height: 150px;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.22), transparent 70%);
  pointer-events: none;
}

.total-hero-label {
  font-size: 0.85rem;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.85);
}

.total-hero-valor {
  font-size: 2.3rem;
  line-height: 1.1;
  font-weight: 800;
  color: #ffffff;
  font-variant-numeric: tabular-nums;
  word-break: break-word;
}

.total-hero-sub {
  margin-top: 6px;
  padding: 4px 12px;
  background: rgba(0, 0, 0, 0.25);
  border-radius: 999px;
  font-size: 0.78rem;
  font-weight: 600;
  color: #ffffff;
}

.tarjetas-pagos {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.card-metodo {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
  padding: 12px;
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 14px;
  font-size: 0.82rem;
  color: var(--muted);
}

.card-metodo strong {
  font-size: 1.1rem;
  font-variant-numeric: tabular-nums;
}

.card-metodo.efectivo strong {
  color: var(--cash);
}

.card-metodo.transferencia strong {
  color: var(--transfer);
}

/* ───────── Alerta de método de pago ───────── */
.opciones-pago.error .btn-pago {
  border-color: #ff3b3b;
}

.alerta-roja {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 10px;
  padding: 12px 14px;
  background: rgba(255, 59, 59, 0.14);
  border: 1px solid #ff3b3b;
  border-radius: 12px;
  color: #ff6b6b;
  font-size: 0.9rem;
  font-weight: 700;
  animation: temblar 0.35s ease-out;
}

@keyframes temblar {
  0%, 100% { transform: translateX(0); }
  25% { transform: translateX(-6px); }
  75% { transform: translateX(6px); }
}

/* ───────── Aviso de venta exitosa ───────── */
.toast {
  position: fixed;
  top: calc(12px + env(safe-area-inset-top));
  right: 12px;
  left: 12px;
  z-index: 70;
  max-width: 360px;
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px 14px 12px;
  overflow: hidden;
  background: #151515;
  border: 1px solid rgba(255, 42, 133, 0.45);
  border-radius: 18px;
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.55), 0 0 0 1px rgba(255, 42, 133, 0.12);
  pointer-events: none;
}

.toast-icono {
  width: 44px;
  height: 44px;
  flex-shrink: 0;
  display: grid;
  place-items: center;
  background: linear-gradient(135deg, #ff2a85 0%, #ff5fa2 100%);
  border-radius: 50%;
  box-shadow: 0 0 0 5px rgba(255, 42, 133, 0.18);
}

.toast-check {
  width: 24px;
  height: 24px;
  fill: none;
  stroke: #ffffff;
  stroke-width: 3;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-dasharray: 24;
  stroke-dashoffset: 24;
  animation: dibujar 0.4s 0.12s ease-out forwards;
}

.toast-texto {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  font-size: 0.85rem;
  color: var(--muted);
}

.toast-texto strong {
  font-size: 1rem;
  color: var(--text);
}

.toast-texto span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.toast-detalle {
  color: var(--accent);
  font-weight: 700;
}

.toast-barra {
  position: absolute;
  left: 0;
  bottom: 0;
  width: 100%;
  height: 3px;
  background: var(--accent);
  transform-origin: left;
  animation: barra 2.8s linear forwards;
}

.toast-enter-active,
.toast-leave-active {
  transition: transform 0.28s cubic-bezier(0.2, 0.8, 0.2, 1), opacity 0.25s;
}

.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateY(-16px) scale(0.96);
}

@keyframes dibujar {
  to { stroke-dashoffset: 0; }
}

@keyframes barra {
  from { transform: scaleX(1); }
  to { transform: scaleX(0); }
}

.volver-icono {
  width: 34px;
  height: 34px;
  display: grid;
  place-items: center;
  background: linear-gradient(135deg, #ff2a85 0%, #ff5fa2 100%);
  border-radius: 50%;
  box-shadow: 0 3px 10px rgba(255, 42, 133, 0.35);
}

.volver-icono svg {
  width: 20px;
  height: 20px;
  fill: none;
  stroke: #ffffff;
  stroke-width: 3;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.btn-volver:hover {
  border-color: var(--accent);
}

/* ───────── Gastos ───────── */
.gasto-form {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.gasto-campos {
  display: grid;
  grid-template-columns: 1fr 120px;
  gap: 10px;
}

.input-texto {
  width: 100%;
  height: 50px;
  padding: 0 14px;
  background: var(--bg);
  color: var(--text);
  border: 1px solid var(--line);
  border-radius: 14px;
  font-size: 16px;
  outline: none;
  -webkit-appearance: none;
  appearance: none;
}

.input-texto:focus {
  border-color: var(--accent);
}

.btn-agregar {
  min-height: 48px;
  background: rgba(255, 42, 133, 0.1);
  color: var(--accent);
  border: 1.5px solid var(--accent);
  border-radius: 14px;
  font-size: 0.98rem;
  font-weight: 800;
  cursor: pointer;
}

.btn-agregar:active {
  transform: scale(0.98);
}

.gasto-fila {
  display: grid;
  grid-template-columns: 1fr auto auto;
  align-items: center;
  gap: 10px;
  padding: 8px 8px 8px 12px;
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 12px;
  flex-shrink: 0;
}

.gasto-nombre {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-weight: 600;
}

.gasto-precio {
  font-weight: 800;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

.gasto-quitar {
  width: 32px;
  height: 32px;
  display: grid;
  place-items: center;
  background: var(--surface-2);
  color: var(--muted);
  border: none;
  border-radius: 50%;
  font-size: 0.8rem;
  cursor: pointer;
}

/* ───────── Factura ───────── */
.modal-factura {
  max-width: 460px;
  padding: 10px 12px calc(14px + env(safe-area-inset-bottom));
}

.factura {
  overflow: hidden;
  background: #101010;
  border: 1px solid var(--line);
  border-radius: 20px;
}

.factura-cabecera {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  color: #ffffff;
  background: linear-gradient(135deg, #ff2a85 0%, #b80f5f 100%);
}

.factura-sello {
  width: 48px;
  height: 48px;
  flex-shrink: 0;
  display: grid;
  place-items: center;
  background: rgba(255, 255, 255, 0.2);
  border: 2px solid #ffffff;
  border-radius: 50%;
}

.sello-check {
  width: 26px;
  height: 26px;
  fill: none;
  stroke: #ffffff;
  stroke-width: 3;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-dasharray: 24;
  stroke-dashoffset: 24;
  animation: dibujar 0.5s 0.2s ease-out forwards;
}

.factura-titulo {
  margin: 0;
  font-size: 1.2rem;
}

.factura-num {
  font-size: 0.82rem;
  opacity: 0.85;
}

.factura-cuerpo {
  display: flex;
  flex-direction: column;
  gap: 18px;
  padding: 16px;
}

.fac-h {
  margin: 0 0 10px;
  font-size: 1rem;
  font-weight: 800;
  color: var(--text);
}

.fac-h-sub {
  display: block;
  margin-top: 2px;
  font-size: 0.78rem;
  font-weight: 500;
  color: var(--muted);
}

.fac-cuenta {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 10px;
  padding: 12px 14px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 14px;
  font-variant-numeric: tabular-nums;
}

.fac-cuenta-fila {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  font-weight: 700;
}

.fac-cuenta-fila.resta {
  color: var(--accent);
}

.fac-bloque {
  padding: 14px;
  border: 1px solid var(--bloque-borde);
  border-left: 5px solid var(--bloque);
  border-radius: 16px;
  background: var(--bloque-fondo);
}

.fac-bloque .fac-h {
  color: var(--bloque);
}

.bloque-resultado {
  --bloque: #ff5fa2;
  --bloque-borde: rgba(255, 42, 133, 0.4);
  --bloque-fondo: rgba(255, 42, 133, 0.06);
}

.bloque-ventas {
  --bloque: #5aa2ff;
  --bloque-borde: rgba(21, 112, 239, 0.45);
  --bloque-fondo: rgba(21, 112, 239, 0.07);
}

.bloque-gastos {
  --bloque: #ff6b6b;
  --bloque-borde: rgba(255, 59, 59, 0.45);
  --bloque-fondo: rgba(255, 59, 59, 0.07);
}

.fac-h2 {
  margin: 16px 0 8px;
  font-size: 0.9rem;
  font-weight: 700;
  color: var(--text);
}

.lista-gastos {
  max-height: 190px;
}

.fac-lista {
  max-height: 230px;
}

.fac-lista-gastos {
  max-height: 150px;
}

.fac-totales {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.fac-venta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  padding: 14px 16px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 14px;
  font-weight: 700;
  color: var(--muted);
}

.fac-venta strong {
  font-size: 1.4rem;
  color: var(--text);
  font-variant-numeric: tabular-nums;
}

.fac-gasto {
  display: grid;
  grid-template-columns: 1fr auto;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 12px;
  flex-shrink: 0;
}

.fac-suma {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-top: 10px;
  padding: 0 4px;
  font-weight: 700;
  color: var(--muted);
}

.fac-suma strong {
  color: var(--text);
  font-size: 1.1rem;
  font-variant-numeric: tabular-nums;
}

.btn-salir {
  width: 100%;
  margin-top: 12px;
}

/* ───────── Animaciones ───────── */
@keyframes fade {
  from { opacity: 0; }
  to { opacity: 1; }
}

@keyframes subir {
  from { transform: translateY(40px); opacity: 0; }
  to { transform: translateY(0); opacity: 1; }
}

@media (prefers-reduced-motion: reduce) {
  .overlay,
  .modal,
  .alerta-roja,
  .toast-barra {
    animation: none;
  }
  .toast-check,
  .sello-check {
    animation: none;
    stroke-dashoffset: 0;
  }
  .ventas * {
    transition: none !important;
  }
}

/* ───────── Pantallas muy pequeñas ───────── */
@media (max-width: 359px) {
  .grid-productos {
    gap: 8px;
    padding: 10px;
  }
  .card-info {
    padding: 9px;
  }
  .producto-nombre {
    font-size: 0.85rem;
  }
  .resumen-valor {
    font-size: 1.35rem;
  }
  .txt-volver {
    display: none;
  }
  .btn-volver {
    padding: 0 5px;
  }
  .turno-hora {
    font-size: 0.78rem;
  }
}

/* ───────── Tablet ───────── */
@media (min-width: 600px) {
  .grid-productos {
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 14px;
    padding: 14px 20px;
  }
  .filtros {
    padding: 16px 20px 4px;
  }
  .header {
    padding-left: 20px;
    padding-right: 20px;
  }
  .overlay {
    align-items: center;
    padding: 20px;
  }
  .modal {
    border-bottom: 1px solid var(--line);
    border-radius: 24px;
    padding: 22px;
    max-height: 90vh;
  }
  .modal-handle {
    display: none;
  }
}

/* ───────── Escritorio ───────── */
@media (min-width: 900px) {
  .header {
    grid-template-columns: auto auto 1fr auto;
    grid-template-areas: 'volver turno resumen cerrar';
    align-items: center;
    padding-top: 12px;
    padding-bottom: 12px;
  }
  .resumen {
    grid-template-columns: auto 1fr;
    align-items: center;
    gap: 24px;
    justify-self: center;
    padding: 10px 20px;
  }
  .resumen-total {
    gap: 14px;
  }
  .resumen-metodos {
    padding: 0 0 0 24px;
    border-top: none;
    border-left: 1px dashed var(--line);
    gap: 28px;
  }
  .grid-productos {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
  .card-producto:hover {
    border-color: var(--accent);
    transform: translateY(-3px);
  }
}
.swal2-popup {
  border: 1px solid #2e2e2e !important;
  border-top: 2px solid #ff2a85 !important;
  border-radius: 20px !important;
}
.swal2-confirm,
.swal2-cancel {
  border-radius: 12px !important;
  font-weight: 800 !important;
}
</style>