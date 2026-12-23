<template>
  <div class="invoices-container">
    <!-- ENCABEZADO -->
    <header class="header">
      <div class="header-icon">📋</div>
      <h1>Historial de movimientos</h1>
      <p class="subtitle">
        <span class="subtitle-dot"></span>
        Se elimina el primer día de cada mes a las 3:00 a.m.
      </p>
    </header>

    <!-- BUSCADOR -->
    <div class="search-section">
      <div class="search-container">
        <span class="search-icon">🔍</span>
        <input
          v-model="searchQuery"
          type="text"
          inputmode="search"
          placeholder="Buscar por ID o fecha (YYYY-MM-DD)"
          class="search-input"
          aria-label="Buscar facturas por ID o fecha"
        />
        <button
          v-if="searchQuery"
          class="search-clear"
          aria-label="Limpiar búsqueda"
          @click="searchQuery = ''"
        >
          ×
        </button>
      </div>
      <div v-if="searchQuery" class="search-results-info">
        {{ facturasFiltradas.length }} de {{ facturas.length }} facturas
      </div>
    </div>

    <!-- CARGANDO -->
    <div v-if="loading" class="loader-container">
      <div class="spinner"></div>
      <p>Cargando facturas...</p>
    </div>

    <!-- VACÍO -->
    <div v-else-if="listaVisible.length === 0" class="empty-state">
      <div class="empty-icon">{{ searchQuery ? '🔎' : '📭' }}</div>
      <h3>{{ searchQuery ? 'Sin resultados' : 'No hay facturas registradas' }}</h3>
      <p>
        {{ searchQuery
          ? 'Prueba con otro ID o con otra fecha.'
          : 'Cuando registres movimientos de inventario, aparecerán aquí.' }}
      </p>
    </div>

    <!-- LISTA -->
    <div v-else class="facturas-list">
      <article
        v-for="factura in listaVisible"
        :key="factura.id"
        :class="['factura-card', getTipoBadgeClass(factura.tipo_operacion)]"
        tabindex="0"
        role="button"
        :aria-label="`Ver detalle de la factura ${factura.id}`"
        @click="verDetalle(factura)"
        @keydown.enter="verDetalle(factura)"
      >
        <div class="factura-header">
          <div class="factura-info">
            <h3 class="factura-id">#{{ factura.id }}</h3>
            <span :class="['tipo-badge', getTipoBadgeClass(factura.tipo_operacion)]">
              {{ getTipoLabel(factura.tipo_operacion) }}
            </span>
          </div>
          <div class="factura-fecha">
  <span class="fecha">📅 {{ formatSoloFecha(factura.fecha) }}</span>
  <span v-if="factura.hora" class="hora">
    🕒 {{ factura.hora }}
  </span>
</div>
        </div>

        <div class="factura-body">
          <div class="usuario-info">
            <span class="avatar">{{ inicial(factura.usuario_nombre) }}</span>
            <span class="usuario-nombre">
              {{ factura.usuario_nombre || 'Usuario desconocido' }}
            </span>
          </div>

          <div class="resumen-movimientos">
            <div v-if="factura.total_aumentos > 0" class="movimiento-item aumentos">
              <span class="icon">📈</span>
              <span><strong>{{ factura.total_aumentos }}</strong> productos con aumento</span>
            </div>
            <div v-if="factura.total_nuevos > 0" class="movimiento-item nuevos">
              <span class="icon">📦</span>
              <span><strong>{{ factura.total_nuevos }}</strong> productos nuevos</span>
            </div>
          </div>

          <div class="factura-footer">
            <span v-if="factura.tiene_factura" class="factura-adjunta">📎 Factura adjunta</span>
            <span v-else class="factura-adjunta sin">Sin adjunto</span>
            <span class="btn-ver-detalle">Ver detalle</span>
          </div>
        </div>
      </article>
    </div>

    <div v-if="loadingMore && facturas.length > 0" class="loader-more">
      <div class="spinner small"></div>
      <p>Cargando más facturas...</p>
    </div>

    <div v-if="!hasMore && facturas.length > 0" class="end-message">
      <p>¡Eso es todo! No hay más movimientos.</p>
    </div>

    <!-- MODAL DETALLE -->
    <div
      v-if="facturaSeleccionada"
      class="modal-overlay"
      @click.self="cerrarDetalle"
    >
      <div class="modal-detalle" role="dialog" aria-modal="true">
        <div class="modal-top">
          <div class="detalle-header">
            <h2>Factura #{{ facturaSeleccionada.id }}</h2>
            <span :class="['tipo-badge', getTipoBadgeClass(facturaSeleccionada.tipo_operacion)]">
              {{ getTipoLabel(facturaSeleccionada.tipo_operacion) }}
            </span>
          </div>
          <button class="btn-close" aria-label="Cerrar" @click="cerrarDetalle">×</button>
        </div>

        <div class="modal-content">
          <div class="detalle-info">
<div class="info-row">
  <span class="label">📅 Fecha</span>
  <span class="value">{{ formatSoloFecha(facturaSeleccionada.fecha) }}</span>
</div>
<div v-if="facturaSeleccionada.hora" class="info-row">
  <span class="label">🕒 Hora</span>
  <span class="value">{{ facturaSeleccionada.hora }}</span>
</div>
            <div v-if="formatHora(facturaSeleccionada.fecha)" class="info-row">
              <span class="label">🕒 Hora</span>
              <span class="value">{{ formatHora(facturaSeleccionada.fecha) }}</span>
            </div>
            <div class="info-row">
              <span class="label">👤 Registrado por</span>
              <span class="value">
                {{ facturaSeleccionada.usuario_nombre || 'Usuario desconocido' }}
              </span>
            </div>
          </div>

          <div v-if="loadingDetalles" class="loader-detalles">
            <div class="spinner small"></div>
            <p>Cargando productos...</p>
          </div>

          <template v-else>
            <section v-if="detallesAumentos.length > 0" class="seccion-detalle">
              <h3 class="seccion-title">
                📈 Aumentos
                <span class="count">{{ detallesAumentos.length }}</span>
              </h3>
              <div class="productos-detalle-scroll">
                <div
                  v-for="detalle in detallesAumentos"
                  :key="detalle.id"
                  class="producto-detalle-item"
                >
                  <div class="producto-imagen-container">
                    <img
                      :src="detalle.imagen_producto || PLACEHOLDER"
                      :alt="detalle.nombre_producto"
                      class="producto-imagen"
                      loading="lazy"
                      @error="handleImageError"
                      @click.stop="verPreviewImagen(detalle.imagen_producto)"
                    />
                  </div>
                  <div class="producto-info-detalle">
                    <h4>{{ detalle.nombre_producto }}</h4>
                    <div class="cantidad-info">
                      <span class="cantidad-badge aumento">+{{ detalle.cantidad }}</span>
                      <span class="cantidad-text">unidades agregadas</span>
                    </div>
                  </div>
                </div>
              </div>
            </section>

            <section v-if="detallesNuevos.length > 0" class="seccion-detalle">
              <h3 class="seccion-title">
                📦 Productos nuevos
                <span class="count">{{ detallesNuevos.length }}</span>
              </h3>
              <div class="productos-detalle-scroll">
                <div
                  v-for="detalle in detallesNuevos"
                  :key="detalle.id"
                  class="producto-detalle-item nuevo"
                >
                  <div class="producto-imagen-container">
                    <img
                      :src="detalle.imagen_producto || PLACEHOLDER"
                      :alt="detalle.nombre_producto"
                      class="producto-imagen"
                      loading="lazy"
                      @error="handleImageError"
                      @click.stop="verPreviewImagen(detalle.imagen_producto)"
                    />
                  </div>
                  <div class="producto-info-detalle">
                    <h4>{{ detalle.nombre_producto }}</h4>
                    <div class="producto-specs">
                      <span class="spec">💰 {{ formatPrice(detalle.precio_unitario) }}</span>
                      <span class="spec">📊 Inicial: {{ detalle.cantidad }}</span>
                    </div>
                  </div>
                </div>
              </div>
            </section>
          </template>

          <section v-if="facturaSeleccionada.tiene_factura" class="seccion-factura">
            <h3 class="seccion-title">📎 Factura adjunta</h3>
            <div class="factura-adjunta-container">
              <div class="archivo-info">
                <span class="archivo-icon">📄</span>
                <div class="archivo-datos">
                  <span class="archivo-nombre">{{ facturaSeleccionada.nombre_archivo }}</span>
                  <span class="archivo-tipo">{{ facturaSeleccionada.mime_type }}</span>
                </div>
              </div>
              <button class="btn-descargar" @click="descargarFactura">⬇️ Descargar</button>
            </div>
          </section>

          <section v-if="facturaSeleccionada.observaciones" class="seccion-observaciones">
            <h3 class="seccion-title">📝 Observaciones</h3>
            <p>{{ facturaSeleccionada.observaciones }}</p>
          </section>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, nextTick, computed, watch } from 'vue'
import { useActiveBarStore } from '@/stores/activeBar'
import { API_BASE_URL } from '../config/api'
import { format, parseISO } from 'date-fns'
import { es } from 'date-fns/locale'

const emit = defineEmits(['navigate-out'])
const activeBarStore = useActiveBarStore()

const TZ = 'America/Bogota'
const PLACEHOLDER =
  'data:image/svg+xml;utf8,' +
  encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="120" height="120" viewBox="0 0 120 120"><rect width="120" height="120" fill="#242428"/><text x="60" y="68" font-size="40" text-anchor="middle">📦</text></svg>`
  )

// Estado
const loading = ref(true)
const loadingMore = ref(false)
const loadingDetalles = ref(false)
const facturas = ref([])
const facturaSeleccionada = ref(null)
const detallesAumentos = ref([])
const detallesNuevos = ref([])
const hasMore = ref(true)
const lastId = ref(null)

// Búsqueda
const searchQuery = ref('')
const facturasFiltradas = computed(() => {
  const query = searchQuery.value.trim().toLowerCase()
  if (!query) return facturas.value

  return facturas.value.filter(f => {
    const idMatch = String(f.id).includes(query)
    const fechaMatch = String(f.fecha || '').toLowerCase().includes(query)
    return idMatch || fechaMatch
  })
})
const listaVisible = computed(() =>
  searchQuery.value.trim() ? facturasFiltradas.value : facturas.value
)

/* ===================== FECHAS ===================== */

// ¿El string trae hora? (ej: 2026-01-06T23:32:00 o 2026-01-06 23:32:00)
function tieneHora(fechaISO) {
  return typeof fechaISO === 'string' && /[T ]\d{2}:\d{2}/.test(fechaISO)
}

// ¿El string trae zona horaria? (Z o +00:00)
function tieneZona(fechaISO) {
  return typeof fechaISO === 'string' && /(Z|[+-]\d{2}:?\d{2})$/.test(fechaISO)
}

function formatSoloFecha(fechaISO) {
  if (!fechaISO) return 'Fecha no disponible'

  try {
    const date = parseISO(fechaISO)
    if (isNaN(date.getTime())) return 'Fecha inválida'

    if (tieneZona(fechaISO)) {
      return new Intl.DateTimeFormat('es-CO', {
        day: 'numeric',
        month: 'long',
        year: 'numeric',
        timeZone: TZ
      }).format(date)
    }
    return format(date, "d 'de' MMMM yyyy", { locale: es })
  } catch (error) {
    console.error('Error formateando fecha:', error, { fechaISO })
    return 'Fecha inválida'
  }
}

// Devuelve la hora (ej: "11:32 PM") solo si el backend la envía en `fecha`
function formatHora(fechaISO) {
  if (!tieneHora(fechaISO)) return ''

  try {
    const date = parseISO(fechaISO)
    if (isNaN(date.getTime())) return ''

    if (tieneZona(fechaISO)) {
      return new Intl.DateTimeFormat('es-CO', {
        hour: '2-digit',
        minute: '2-digit',
        hour12: true,
        timeZone: TZ
      }).format(date)
    }
    return format(date, 'hh:mm a')
  } catch {
    return ''
  }
}

function formatPrice(price) {
  return `$${Number(price || 0).toLocaleString('es-CO')} COP`
}

/* ===================== HELPERS UI ===================== */

function inicial(nombre) {
  return (nombre || '?').trim().charAt(0).toUpperCase()
}

function getTipoLabel(tipo) {
  const labels = {
    aumento_stock: 'Aumento',
    nuevos_productos: 'Productos nuevos',
    ambos: 'Aumento + Nuevos'
  }
  return labels[tipo] || tipo
}

function getTipoBadgeClass(tipo) {
  const classes = {
    aumento_stock: 'badge-aumento',
    nuevos_productos: 'badge-nuevos',
    ambos: 'badge-ambos'
  }
  return classes[tipo] || ''
}

function handleImageError(e) {
  e.target.onerror = null
  e.target.src = PLACEHOLDER
}

function verPreviewImagen(url) {
  if (url) window.open(url, '_blank')
}

/* ===================== CICLO DE VIDA ===================== */

onMounted(async () => {
  window.addEventListener('keydown', handleKeydown)

  if (!activeBarStore.id) {
    console.error('No hay bar seleccionado en el store')
    alert('Error: No se detectó el bar. Por favor selecciona un bar primero.')
    loading.value = false
    return
  }

  await cargarFacturas()
  window.addEventListener('scroll', handleScroll, { passive: true })
})

onUnmounted(() => {
  window.removeEventListener('scroll', handleScroll)
  window.removeEventListener('keydown', handleKeydown)
  document.body.style.overflow = ''
})

// Evita que el fondo se mueva cuando el modal está abierto
watch(facturaSeleccionada, val => {
  document.body.style.overflow = val ? 'hidden' : ''
})

function handleKeydown(e) {
  if (e.key === 'Escape' && facturaSeleccionada.value) cerrarDetalle()
}

const handleScroll = () => {
  if (loadingMore.value || !hasMore.value || loading.value) return

  const cercaDelFinal =
    window.innerHeight + window.scrollY >= document.body.offsetHeight - 1200

  if (cercaDelFinal) cargarFacturas()
}

/* ===================== API ===================== */

async function cargarFacturas() {
  if (!hasMore.value || loadingMore.value) return

  if (facturas.value.length === 0) {
    loading.value = true
  } else {
    loadingMore.value = true
  }

  try {
    let url = `${API_BASE_URL}/inventario/facturas/${activeBarStore.id}?limit=20`
    if (lastId.value !== null) {
      url += `&last_id=${lastId.value}`
    }

    const res = await fetch(url)

    if (!res.ok) {
      const errorText = await res.text()
      console.error('Error del servidor:', errorText)
      throw new Error('Error al cargar facturas')
    }

    const data = await res.json()

    if (data.length === 0) {
      hasMore.value = false
      return
    }

    facturas.value.push(...data)
    lastId.value = data[data.length - 1].id

    if (data.length < 20) {
      hasMore.value = false
    }
  } catch (error) {
    console.error('Error cargando facturas:', error)
    alert('No se pudieron cargar más facturas')
  } finally {
    loading.value = false
    loadingMore.value = false
    await nextTick()
  }
}

async function verDetalle(factura) {
  facturaSeleccionada.value = factura
  await cargarDetalles(factura.id)
}

async function cargarDetalles(facturaId) {
  loadingDetalles.value = true
  detallesAumentos.value = []
  detallesNuevos.value = []

  try {
    const res = await fetch(`${API_BASE_URL}/inventario/factura/${facturaId}/detalles`)

    if (!res.ok) {
      const errorText = await res.text()
      console.error('Error cargando detalles:', errorText)
      throw new Error('Error al cargar detalles')
    }

    const data = await res.json()
    detallesAumentos.value = data.filter(d => !d.es_nuevo_producto)
    detallesNuevos.value = data.filter(d => d.es_nuevo_producto)
  } catch (error) {
    console.error('Error cargando detalles:', error)
    alert('No se pudieron cargar los detalles de la factura')
  } finally {
    loadingDetalles.value = false
  }
}

function cerrarDetalle() {
  facturaSeleccionada.value = null
  detallesAumentos.value = []
  detallesNuevos.value = []
}

async function descargarFactura() {
  try {
    const res = await fetch(
      `${API_BASE_URL}/inventario/factura/${facturaSeleccionada.value.id}/descargar`
    )

    if (!res.ok) {
      const errorText = await res.text()
      console.error('Error descargando:', errorText)
      throw new Error('Error al descargar')
    }

    const blob = await res.blob()
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = facturaSeleccionada.value.nombre_archivo || 'factura.pdf'
    document.body.appendChild(a)
    a.click()
    window.URL.revokeObjectURL(url)
    document.body.removeChild(a)
  } catch (error) {
    console.error('Error descargando factura:', error)
    alert('No se pudo descargar la factura')
  }
}
</script>

<style scoped>
.invoices-container {
  --bg: #0a0a0a;
  --surface: #151517;
  --surface-2: #1d1d20;
  --surface-3: #26262a;
  --border: #2c2c31;
  --pink: #ff006e;
  --pink-2: #ff1493;
  --pink-soft: rgba(255, 0, 110, 0.14);
  --text: #ffffff;
  --text-2: rgba(255, 255, 255, 0.72);
  --text-3: rgba(255, 255, 255, 0.5);

  min-height: 100vh;
  min-height: 100dvh;
  background:
    radial-gradient(ellipse 80% 40% at 50% -10%, rgba(255, 0, 110, 0.16), transparent 70%),
    var(--bg);
  color: var(--text);
  padding: clamp(1rem, 4vw, 2rem);
  padding-bottom: calc(clamp(1rem, 4vw, 2rem) + env(safe-area-inset-bottom, 0px));
  font-family: 'Segoe UI', system-ui, -apple-system, Roboto, sans-serif;
  box-sizing: border-box;
}

.invoices-container *,
.invoices-container *::before,
.invoices-container *::after {
  box-sizing: border-box;
}

/* ============ ENCABEZADO ============ */
.header {
  text-align: center;
  margin: 0.5rem auto 1.75rem;
  max-width: 700px;
}

.header-icon {
  width: 56px;
  height: 56px;
  margin: 0 auto 0.9rem;
  display: grid;
  place-items: center;
  font-size: 1.6rem;
  background: var(--pink-soft);
  border: 1px solid rgba(255, 0, 110, 0.4);
  border-radius: 16px;
  box-shadow: 0 0 30px rgba(255, 0, 110, 0.25);
}

.header h1 {
  margin: 0 0 0.75rem;
  font-size: clamp(1.6rem, 5vw, 2.4rem);
  line-height: 1.15;
  font-weight: 800;
  letter-spacing: -0.02em;
}

.subtitle {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  margin: 0;
  padding: 0.4rem 0.9rem;
  font-size: clamp(0.78rem, 2.6vw, 0.9rem);
  color: var(--text-2);
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 999px;
}

.subtitle-dot {
  width: 8px;
  height: 8px;
  flex-shrink: 0;
  border-radius: 50%;
  background: var(--pink);
  box-shadow: 0 0 8px var(--pink);
}

/* ============ BUSCADOR ============ */
.search-section {
  max-width: 1200px;
  margin: 0 auto 1.75rem;
}

.search-container {
  position: relative;
  display: flex;
  align-items: center;
}

.search-input {
  width: 100%;
  padding: 0.95rem 3rem 0.95rem 2.9rem;
  background: var(--surface);
  border: 1.5px solid var(--border);
  border-radius: 14px;
  color: var(--text);
  font-size: 1rem; /* 16px evita el zoom en iPhone */
  font-family: inherit;
  transition: border-color 0.2s, box-shadow 0.2s, background 0.2s;
}

.search-input::placeholder {
  color: var(--text-3);
}

.search-input:focus {
  outline: none;
  border-color: var(--pink);
  box-shadow: 0 0 0 4px rgba(255, 0, 110, 0.18);
  background: var(--surface-2);
}

.search-icon {
  position: absolute;
  left: 1rem;
  font-size: 1.1rem;
  pointer-events: none;
}

.search-clear {
  position: absolute;
  right: 0.6rem;
  width: 32px;
  height: 32px;
  border: none;
  border-radius: 50%;
  background: var(--surface-3);
  color: var(--text);
  font-size: 1.2rem;
  line-height: 1;
  cursor: pointer;
  transition: background 0.2s;
}

.search-clear:hover {
  background: var(--pink);
}

.search-results-info {
  margin-top: 0.6rem;
  font-size: 0.85rem;
  color: var(--text-3);
  text-align: center;
}

/* ============ LOADERS ============ */
.loader-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  min-height: 300px;
  color: var(--text-2);
}

.loader-more,
.loader-detalles {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  padding: 1.5rem;
  color: var(--text-2);
  font-size: 0.9rem;
}

.loader-container p,
.loader-more p,
.loader-detalles p {
  margin: 0;
}

.spinner {
  width: 46px;
  height: 46px;
  border: 4px solid rgba(255, 0, 110, 0.18);
  border-top-color: var(--pink);
  border-radius: 50%;
  animation: spin 0.9s linear infinite;
}

.spinner.small {
  width: 26px;
  height: 26px;
  border-width: 3px;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* ============ VACÍO ============ */
.empty-state {
  max-width: 460px;
  margin: 2rem auto;
  padding: clamp(1.75rem, 6vw, 3rem);
  text-align: center;
  background: var(--surface);
  border: 1px dashed rgba(255, 0, 110, 0.5);
  border-radius: 20px;
}

.empty-icon {
  font-size: 3.5rem;
  margin-bottom: 0.75rem;
}

.empty-state h3 {
  margin: 0 0 0.5rem;
  font-size: 1.3rem;
}

.empty-state p {
  margin: 0;
  color: var(--text-2);
  line-height: 1.5;
}

.end-message {
  text-align: center;
  margin: 2rem 0 1rem;
  color: var(--text-3);
  font-size: 0.9rem;
}

.end-message p {
  margin: 0;
}

/* ============ LISTA ============ */
.facturas-list {
  max-width: 1200px;
  margin: 0 auto;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 340px), 1fr));
  gap: 1rem;
}

.factura-card {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 1rem;
  padding: 1.15rem 1.15rem 1.15rem 1.4rem;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 16px;
  cursor: pointer;
  overflow: hidden;
  transition: border-color 0.2s, box-shadow 0.2s, transform 0.2s;
}

/* Barra lateral que indica el tipo de movimiento */
.factura-card::before {
  content: '';
  position: absolute;
  inset: 0 auto 0 0;
  width: 5px;
  background: var(--text-3);
}

.factura-card.badge-nuevos::before {
  background: var(--pink);
}

.factura-card.badge-ambos::before {
  background: linear-gradient(180deg, var(--pink), #ffffff);
}

.factura-card:focus-visible {
  outline: 2px solid var(--pink);
  outline-offset: 2px;
}

@media (hover: hover) {
  .factura-card:hover {
    border-color: rgba(255, 0, 110, 0.6);
    box-shadow: 0 8px 28px rgba(255, 0, 110, 0.15);
    transform: translateY(-2px);
  }
}

.factura-card:active {
  transform: scale(0.99);
}

.factura-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.factura-info {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  flex-wrap: wrap;
  min-width: 0;
}

.factura-id {
  margin: 0;
  font-size: 1.35rem;
  font-weight: 800;
  letter-spacing: -0.01em;
}

.tipo-badge {
  display: inline-block;
  padding: 0.3rem 0.7rem;
  border-radius: 999px;
  font-size: 0.72rem;
  font-weight: 700;
  white-space: nowrap;
}

.badge-aumento {
  background: var(--surface-3);
  color: var(--text);
  border: 1px solid rgba(255, 255, 255, 0.25);
}

.badge-nuevos {
  background: var(--pink-soft);
  color: #ff5fa2;
  border: 1px solid rgba(255, 0, 110, 0.55);
}

.badge-ambos {
  background: linear-gradient(135deg, var(--pink), var(--pink-2));
  color: #fff;
  border: 1px solid transparent;
}

.factura-fecha {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 0.2rem;
  text-align: right;
}

.fecha {
  font-weight: 600;
  font-size: 0.88rem;
  color: var(--text);
}

.hora {
  font-size: 0.8rem;
  color: var(--text-3);
}

.factura-body {
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
  padding-top: 0.9rem;
  border-top: 1px solid var(--border);
}

.usuario-info {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  min-width: 0;
}

.avatar {
  width: 34px;
  height: 34px;
  flex-shrink: 0;
  display: grid;
  place-items: center;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--pink), var(--pink-2));
  font-weight: 700;
  font-size: 0.9rem;
}

.usuario-nombre {
  color: var(--text-2);
  font-size: 0.95rem;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.resumen-movimientos {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.movimiento-item {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.45rem 0.75rem;
  border-radius: 10px;
  font-size: 0.85rem;
  background: var(--surface-2);
  border: 1px solid var(--border);
  color: var(--text-2);
}

.movimiento-item strong {
  color: var(--text);
}

.movimiento-item.nuevos {
  background: var(--pink-soft);
  border-color: rgba(255, 0, 110, 0.35);
}

.factura-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.factura-adjunta {
  color: var(--pink);
  font-weight: 600;
  font-size: 0.85rem;
}

.factura-adjunta.sin {
  color: var(--text-3);
  font-weight: 500;
}

.btn-ver-detalle {
  padding: 0.5rem 1rem;
  border-radius: 10px;
  background: linear-gradient(135deg, var(--pink), var(--pink-2));
  color: #fff;
  font-weight: 700;
  font-size: 0.85rem;
  transition: box-shadow 0.2s;
}

@media (hover: hover) {
  .factura-card:hover .btn-ver-detalle {
    box-shadow: 0 4px 16px rgba(255, 0, 110, 0.45);
  }
}

/* ============ MODAL ============ */
.modal-overlay {
  position: fixed;
  inset: 0;
  z-index: 1000;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1rem;
  background: rgba(0, 0, 0, 0.8);
  backdrop-filter: blur(6px);
  -webkit-backdrop-filter: blur(6px);
  animation: fade-in 0.2s ease;
}

.modal-detalle {
  position: relative;
  width: 100%;
  max-width: 760px;
  max-height: 90vh;
  max-height: 90dvh;
  overflow-y: auto;
  overscroll-behavior: contain;
  background: var(--surface);
  border: 1px solid rgba(255, 0, 110, 0.5);
  border-radius: 20px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.6), 0 0 40px rgba(255, 0, 110, 0.12);
  animation: pop-in 0.22s ease;
}

@keyframes fade-in {
  from { opacity: 0; }
  to { opacity: 1; }
}

@keyframes pop-in {
  from { opacity: 0; transform: translateY(12px) scale(0.98); }
  to { opacity: 1; transform: none; }
}

.modal-top {
  position: sticky;
  top: 0;
  z-index: 5;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 1.1rem 1.25rem;
  background: var(--surface);
  border-bottom: 1px solid var(--border);
}

.detalle-header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex-wrap: wrap;
  min-width: 0;
}

.detalle-header h2 {
  margin: 0;
  font-size: clamp(1.15rem, 4vw, 1.5rem);
  font-weight: 800;
}

.btn-close {
  flex-shrink: 0;
  width: 40px;
  height: 40px;
  border: 1px solid var(--border);
  border-radius: 50%;
  background: var(--surface-3);
  color: var(--text);
  font-size: 1.5rem;
  line-height: 1;
  cursor: pointer;
  transition: background 0.2s, transform 0.2s;
}

.btn-close:hover {
  background: var(--pink);
  transform: rotate(90deg);
}

.modal-content {
  padding: 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.detalle-info {
  display: flex;
  flex-direction: column;
  gap: 0.7rem;
  padding: 1rem 1.1rem;
  background: var(--bg);
  border: 1px solid var(--border);
  border-left: 4px solid var(--pink);
  border-radius: 12px;
}

.info-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.info-row .label {
  font-size: 0.9rem;
  color: var(--text-3);
}

.info-row .value {
  font-weight: 600;
  color: var(--text);
  text-align: right;
  word-break: break-word;
}

.seccion-title {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin: 0 0 0.9rem;
  font-size: 1.1rem;
  font-weight: 700;
}

.count {
  min-width: 26px;
  padding: 0.1rem 0.5rem;
  border-radius: 999px;
  background: var(--pink);
  color: #fff;
  font-size: 0.78rem;
  text-align: center;
}

.productos-detalle-scroll {
  max-height: 380px;
  overflow-y: auto;
  display: grid;
  gap: 0.75rem;
  padding-right: 0.35rem;
}

.productos-detalle-scroll::-webkit-scrollbar {
  width: 6px;
}

.productos-detalle-scroll::-webkit-scrollbar-track {
  background: transparent;
}

.productos-detalle-scroll::-webkit-scrollbar-thumb {
  background: var(--surface-3);
  border-radius: 10px;
}

.productos-detalle-scroll::-webkit-scrollbar-thumb:hover {
  background: var(--pink);
}

.producto-detalle-item {
  display: flex;
  align-items: center;
  gap: 0.9rem;
  padding: 0.8rem;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 12px;
  transition: border-color 0.2s;
}

.producto-detalle-item:hover {
  border-color: rgba(255, 0, 110, 0.5);
}

.producto-detalle-item.nuevo {
  border-left: 4px solid var(--pink);
}

.producto-imagen-container {
  flex-shrink: 0;
}

.producto-imagen {
  display: block;
  width: 60px;
  height: 60px;
  object-fit: cover;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--surface-3);
  cursor: zoom-in;
  transition: border-color 0.2s;
}

.producto-imagen:hover {
  border-color: var(--pink);
}

.producto-info-detalle {
  flex: 1;
  min-width: 0;
}

.producto-info-detalle h4 {
  margin: 0 0 0.45rem;
  font-size: 0.98rem;
  font-weight: 600;
  color: var(--text);
  overflow-wrap: anywhere;
}

.cantidad-info {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.cantidad-badge {
  padding: 0.2rem 0.65rem;
  border-radius: 999px;
  font-weight: 800;
  font-size: 0.85rem;
}

.cantidad-badge.aumento {
  background: #fff;
  color: #0a0a0a;
}

.cantidad-text {
  color: var(--text-3);
  font-size: 0.85rem;
}

.producto-specs {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
}

.spec {
  padding: 0.25rem 0.7rem;
  border-radius: 999px;
  background: var(--surface-3);
  border: 1px solid var(--border);
  font-size: 0.8rem;
  color: var(--text-2);
}

.factura-adjunta-container {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
  padding: 1rem;
  background: var(--surface-2);
  border: 1.5px dashed rgba(255, 0, 110, 0.6);
  border-radius: 12px;
}

.archivo-info {
  display: flex;
  align-items: center;
  gap: 0.85rem;
  flex: 1;
  min-width: 0;
}

.archivo-icon {
  font-size: 2rem;
  flex-shrink: 0;
}

.archivo-datos {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  min-width: 0;
}

.archivo-nombre {
  font-weight: 600;
  color: var(--text);
  overflow-wrap: anywhere;
}

.archivo-tipo {
  font-size: 0.8rem;
  color: var(--text-3);
}

.btn-descargar {
  padding: 0.65rem 1.2rem;
  border: none;
  border-radius: 10px;
  background: linear-gradient(135deg, var(--pink), var(--pink-2));
  color: #fff;
  font-weight: 700;
  font-size: 0.9rem;
  font-family: inherit;
  white-space: nowrap;
  cursor: pointer;
  transition: box-shadow 0.2s, transform 0.2s;
}

.btn-descargar:hover {
  box-shadow: 0 4px 16px rgba(255, 0, 110, 0.45);
  transform: translateY(-1px);
}

.seccion-observaciones {
  padding: 1rem 1.1rem;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-left: 4px solid #fff;
  border-radius: 12px;
}

.seccion-observaciones .seccion-title {
  margin-bottom: 0.5rem;
}

.seccion-observaciones p {
  margin: 0;
  color: var(--text-2);
  line-height: 1.6;
  overflow-wrap: anywhere;
}

/* ============ RESPONSIVE ============ */
@media (max-width: 640px) {
  /* Modal tipo "hoja inferior" en celular */
  .modal-overlay {
    align-items: flex-end;
    padding: 0;
  }

  .modal-detalle {
    max-width: 100%;
    max-height: 92vh;
    max-height: 92dvh;
    border-radius: 22px 22px 0 0;
    border-bottom: none;
    animation: slide-up 0.25s ease;
  }

  .modal-content {
    padding: 1rem;
    padding-bottom: calc(1rem + env(safe-area-inset-bottom, 0px));
  }

  .modal-top {
    padding: 0.9rem 1rem;
  }

  .productos-detalle-scroll {
    max-height: 300px;
  }

  .factura-adjunta-container {
    flex-direction: column;
    align-items: stretch;
  }

  .btn-descargar {
    width: 100%;
  }

  .info-row {
    flex-direction: column;
    gap: 0.15rem;
  }

  .info-row .value {
    text-align: left;
  }
}

@keyframes slide-up {
  from { transform: translateY(100%); }
  to { transform: none; }
}

@media (max-width: 480px) {
  .factura-fecha {
    align-items: flex-start;
    text-align: left;
    flex-direction: row;
    flex-wrap: wrap;
    gap: 0.25rem 0.9rem;
    width: 100%;
  }

  .factura-footer {
    flex-direction: row;
  }

  .btn-ver-detalle {
    flex-shrink: 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .invoices-container *,
  .invoices-container *::before,
  .invoices-container *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
</style>
