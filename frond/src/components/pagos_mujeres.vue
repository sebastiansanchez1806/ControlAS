<template>
  <div class="pm">
    <div class="wrap">
      <header class="top">
        <button type="button" class="btn volver" @click="volver"><span class="ic">←</span> Volver</button>
        <h1>Pagos Mujeres</h1>
        <button type="button" class="nuevo" @click="showAddStaffModal = true">
          <span class="ic">👩➕</span>
          <span><b>Registrar mujer nueva</b><em>Si todavía no está en la lista</em></span>
          <span class="flecha">›</span>
        </button>
      </header>

      <p v-if="!listo" class="vacio">Cargando turnos…</p>

      <div v-else-if="!turnoVentaId" class="vacio">
        <h2>Aún no hay turno iniciado</h2>
        <p>Dale turno a una mujer o espera a que vendan un producto.</p>
        <button type="button" class="btn pink" @click="abrirSelectorMujeres">Dar turno</button>
      </div>

      <template v-if="turnoVentaId">
        <div class="resumen">
          <div><span>En turno</span><strong>{{ turnosActivos.length }}</strong></div>
          <div><span>Ya pagadas</span><strong>{{ turnosPagadas.length }}</strong></div>
          <div class="destacado">
            <span>Falta por pagar</span>
            <strong>$ {{ turnosActivos.reduce((s, t) => s + totalDe(t), 0).toLocaleString('es-CO') }}</strong>
          </div>
        </div>

        <div class="barra">
          <h2>Fichas disponibles</h2>
          <button type="button" class="btn line" @click="obtenerTurnoAbierto"><span class="ic">↻</span> Actualizar</button>
        </div>
        <div class="fichas">
          <div class="ficha">
            <span>💃 Show</span><strong>{{ fichasDisponibles }}</strong>
            <small>Entregadas: {{ fichasEntregadas }}</small>
          </div>
          <div class="ficha">
            <span>🥃 Trago</span><strong>$ {{ Number(tragoDisponible).toLocaleString('es-CO') }}</strong>
            <small>{{ mediasVendidas }} media(s), {{ botellasVendidas }} botella(s)</small>
          </div>
          <div class="ficha">
            <span>🍺 Coronita</span><strong>{{ coronitasDisponibles }}</strong>
            <small>Entregadas: {{ coronitasEntregadas }}</small>
          </div>
        </div>
        <p v-if="errorCoronitas" class="error">{{ errorCoronitas }}</p>

        <div class="buscador">
          <span aria-hidden="true">🔍</span>
          <input v-model="busqueda" type="text" enterkeyhint="search" placeholder="Buscar mujer por nombre" aria-label="Buscar mujer por nombre" />
          <button v-if="busqueda" type="button" aria-label="Borrar búsqueda" @click="busqueda = ''">✕</button>
        </div>

        <template v-for="g in [{ id: 'a', titulo: 'Turnos activos', lista: turnosActivos }, { id: 'p', titulo: 'Pagadas', lista: turnosPagadas }]" :key="g.id">
          <section v-if="g.id === 'a' || g.lista.length">
            <div class="barra">
              <h2>{{ g.titulo }}</h2>
              <button v-if="g.id === 'a'" type="button" class="btn pink" @click="abrirSelectorMujeres">+ Dar turno</button>
            </div>
            <p v-if="!g.lista.length" class="vacio">No hay mujeres en turno. Toca “Dar turno”.</p>
            <p v-else-if="!filtrar(g.lista).length" class="vacio">Ningún nombre coincide con “{{ busqueda }}”.</p>

            <div class="lista">
              <article v-for="turno in filtrar(g.lista)" :key="turno.id" class="card" :class="{ pagada: g.id === 'p' }" @click="abrirTurno(turno)">
                <div class="cabeza">
                  <span class="avatar">{{ (turno.mujer?.nombre || '?').charAt(0).toUpperCase() }}</span>
                  <span class="quien">
                    <b>{{ turno.mujer?.nombre || 'Sin nombre' }}</b>
                    <small>Entrada {{ formatearEntrada(turno.hora_entrada) }}</small>
                  </span>
                  <span class="total">
                    <small>{{ g.id === 'p' ? '✓ Pagada' : 'A entregar' }}</small>
                    <b>{{ pesos(totalDe(turno)) }}</b>
                  </span>
                </div>
                <dl class="cuenta">
          <div><dt>Turno</dt><dd>{{ pesos(turno.valor_turno) }}</dd></div>
          <div><dt>Shows ({{ cantidadShow(turno) }})</dt><dd>{{ pesos(valorShow(turno)) }}</dd></div>
          <div><dt>Ratos ({{ ratosDe(turno).items.length }})</dt><dd>{{ pesos(valorRatos(turno)) }}</dd></div>
                </dl>
                <button type="button" class="ver">{{ g.id === 'a' ? 'Abrir opciones →' : 'Ver cuenta →' }}</button>
              </article>
            </div>
          </section>
        </template>
      </template>
    </div>

    <div v-if="turnoAbierto" class="modal" role="dialog" aria-modal="true" @click.self="cerrarTurno" @keydown.esc="cerrarTurno">
      <div class="hoja panel">
        <button type="button" class="btn line cerrar" @click="cerrarTurno">← Volver a la lista</button>
        <div class="perfil">
          <span class="avatar">{{ (turnoAbierto.mujer?.nombre || '?').charAt(0).toUpperCase() }}</span>
          <h3>{{ turnoAbierto.mujer?.nombre || 'Sin nombre' }}</h3>
          <small>Entrada {{ formatearEntrada(turnoAbierto.hora_entrada) }}</small>
          <strong>{{ pesos(totalDe(turnoAbierto)) }}</strong>
          <small>{{ estaPagada ? '✓ Ya está pagada' : 'Total a entregar' }}</small>
        </div>

        <div v-if="!estaPagada" class="acciones">
          <button type="button" class="accion pagar" @click="abrirPago(turnoAbierto)">
            <span class="ic">💵</span><span><b>Pagar</b><em>Ver la cuenta y pagarle</em></span>
          </button>
          <button type="button" class="accion show" :disabled="fichasDisponibles <= 0" @click="asignarFicha(turnoAbierto.mujer?.id)">
            <span class="ic">🎟️</span><span><b>Dar ficha de show</b><em>Quedan {{ fichasDisponibles }}</em></span>
          </button>
          <button type="button" class="accion rato" @click="abrirRato(turnoAbierto)">
            <span class="ic">⏱️</span><span><b>Agregar rato</b><em>Tiempo en la habitación</em></span>
          </button>
        </div>

        <h4>Su cuenta</h4>
        <dl class="cuenta">
          <div><dt>Turno</dt><dd>{{ pesos(turnoAbierto.valor_turno) }}</dd></div>
          <div><dt>Shows ({{ cantidadShow(turnoAbierto) }})</dt><dd>{{ pesos(valorShow(turnoAbierto)) }}</dd></div>
          <div><dt>Ratos ({{ ratosDe(turnoAbierto).items.length }})</dt><dd>{{ pesos(valorRatos(turnoAbierto)) }}</dd></div>
        </dl>

        <h4>Sus ratos</h4>
        <p v-if="!ratosDe(turnoAbierto).items.length" class="nota">Todavía no tiene ratos.</p>
        <div v-else>
          <article v-for="(rato, i) in ratosDe(turnoAbierto).items" :key="rato.id" class="rato-caja">
            <header><b>Rato {{ i + 1 }}</b><span>⏱️ {{ rato.minutos }} minutos</span></header>
            <dl class="cuenta">
              <div><dt>Se cobró</dt><dd>{{ pesos(rato.valor) }}</dd></div>
              <div><dt>Menos {{ Number(rato.piezas) === 1 ? '1 pieza' : rato.piezas + ' piezas' }}</dt><dd>− {{ pesos(Number(rato.valor || 0) - Number(rato.queda || 0)) }}</dd></div>
              <div class="queda"><dt>Queda</dt><dd>{{ pesos(rato.queda) }}</dd></div>
            </dl>
          </article>
          <div class="rato-total">
            <span>Total por ratos</span>
            <strong>{{ pesos(valorRatos(turnoAbierto)) }}</strong>
          </div>
        </div>

        <div v-if="!estaPagada" class="pie">
          <button type="button" class="accion borrar" @click="barrarTurno(turnoAbierto)">
            <span class="ic">🗑️</span><span><b>Eliminar turno</b><em>Quitarla de la lista</em></span>
          </button>
        </div>
      </div>
    </div>

    <div v-if="mostrarPago" class="modal" @click.self="cerrarPago">
      <div class="hoja">
        <h3>Pagar a {{ mujerPago?.nombre }}</h3>
        <div class="pasos"><i v-for="n in 3" :key="n" :class="{ on: n <= pasoPago }"></i></div>

        <template v-if="pasoPago === 1">
          <label>¿Cuántas fichas de coronita se le entregaron? Hay {{ coronitasDisponibles }}.</label>
          <div class="contador">
            <button type="button" class="btn line" aria-label="Quitar una" @click="cantidadCoronitas = Math.max(0, (Number(cantidadCoronitas) || 0) - 1)">−</button>
            <input v-model.number="cantidadCoronitas" type="number" inputmode="numeric" min="0" :max="coronitasDisponibles" />
            <button type="button" class="btn line" aria-label="Sumar una" @click="cantidadCoronitas = Math.min(coronitasDisponibles, (Number(cantidadCoronitas) || 0) + 1)">+</button>
          </div>
        </template>
        <template v-else-if="pasoPago === 2">
          <label>Fichas de trago. Hay $ {{ Number(tragoDisponible).toLocaleString('es-CO') }} disponibles.</label>
          <input :value="conPuntos(valorTrago)" @input="valorTrago = leerCifra($event)" type="text" inputmode="numeric" placeholder="Ejemplo: 40.000" />
          <button type="button" class="btn ghost" @click="valorTrago = Number(tragoDisponible)">Usar todo lo disponible</button>
          <button type="button" class="btn ghost" @click="sinTrago">No ficha trago</button>
        </template>
        <dl v-else class="cuenta grande">
          <div><dt>Turno</dt><dd>$ {{ Number(mujerPago?.valorTurno || 0).toLocaleString('es-CO') }}</dd></div>
          <div><dt>Fichas de show</dt><dd>$ {{ Number(previewShows).toLocaleString('es-CO') }}</dd></div>
          <div><dt>Fichas de trago</dt><dd>$ {{ Number(previewTragoYa + previewTragoNuevo).toLocaleString('es-CO') }}</dd></div>
          <div><dt>Coronitas</dt><dd>$ {{ Number(previewCoronitasYa + previewCoronitasNuevas).toLocaleString('es-CO') }}</dd></div>
          <div><dt>Ratos</dt><dd>$ {{ Number(previewRatos).toLocaleString('es-CO') }}</dd></div>
          <div class="suma"><dt>Total a entregarle</dt><dd>$ {{ Number(previewTotal).toLocaleString('es-CO') }}</dd></div>
        </dl>

        <p v-if="errorPago" class="error">{{ errorPago }}</p>
        <div class="pie">
          <button type="button" class="btn line" @click="pasoPago === 1 ? cerrarPago() : pasoPago--">{{ pasoPago === 1 ? 'Cancelar' : 'Atrás' }}</button>
          <button v-if="pasoPago < 3" type="button" class="btn pink" @click="pasoPago === 1 ? siguienteCoronitas() : siguienteTrago()">Siguiente →</button>
          <button v-else type="button" class="btn pink" :disabled="pagando" @click="confirmarPago">{{ pagando ? 'Guardando…' : '💵 Pagar total' }}</button>
        </div>
      </div>
    </div>

    <div v-if="mostrarRato" class="modal" @click.self="cerrarRato">
      <div class="hoja">
        <h3>Rato de {{ mujerRato?.nombre }}</h3>
        <p class="nota">Cada 20 minutos, o fracción, es una pieza de $10.000.</p>
        <label>Minutos en la habitación</label>
        <div class="chips">
          <button v-for="m in [20, 40, 60]" :key="m" type="button" class="btn line" :class="{ on: minutosRato === m }" @click="minutosRato = m">{{ m }} min</button>
        </div>
        <input v-model.number="minutosRato" type="number" inputmode="numeric" min="1" placeholder="Ejemplo: 25" />
        <label>Valor del rato</label>
        <input :value="conPuntos(valorRato)" @input="valorRato = leerCifra($event)" type="text" inputmode="numeric" placeholder="Ejemplo: 150.000" />
        <dl v-if="piezasPreview > 0" class="cuenta grande">
          <div><dt>Piezas</dt><dd>{{ piezasPreview }}</dd></div>
          <div><dt>Se descuenta</dt><dd>$ {{ descuentoPreview.toLocaleString('es-CO') }}</dd></div>
          <div class="suma"><dt>Quedan del rato</dt><dd>$ {{ quedaPreview.toLocaleString('es-CO') }}</dd></div>
        </dl>
        <p class="nota">La pieza se vende en Venta 1x1. No se agrega como gasto.</p>
        <p v-if="errorRato" class="error">{{ errorRato }}</p>
        <div class="pie">
          <button type="button" class="btn line" @click="cerrarRato">Cancelar</button>
          <button type="button" class="btn pink" :disabled="guardandoRato" @click="guardarRato">{{ guardandoRato ? 'Guardando…' : '✓ Guardar rato' }}</button>
        </div>
      </div>
    </div>

    <div v-if="mostrarSelector" class="modal" @click.self="mostrarSelector = false">
      <div class="hoja">
        <h3>¿A quién le das turno?</h3>
        <input v-model="busquedaSelector" type="text" placeholder="🔍 Buscar por nombre" aria-label="Buscar por nombre" />
        <p v-if="!filtrarMujeres.length" class="nota">No hay mujeres disponibles con ese nombre.</p>
        <button v-for="mujer in filtrarMujeres" :key="mujer.id" type="button" class="opcion" @click="darTurno(mujer)">
          <span class="avatar">{{ (mujer.nombre || '?').charAt(0).toUpperCase() }}</span>{{ mujer.nombre }}
        </button>
        <div class="pie"><button type="button" class="btn line" @click="mostrarSelector = false">Cancelar</button></div>
      </div>
    </div>

    <div v-if="showAddStaffModal" class="modal" @click.self="closeAddStaffModal">
      <form class="hoja" @submit.prevent="addStaff">
        <h3>Agregar personal</h3>
        <label>Foto de perfil (opcional)</label>
        <div class="subir" @click="triggerFileInput">
          <input ref="fileInput" type="file" accept="image/*" hidden @change="handleImageUpload" />
          <img v-if="newStaff.imagePreview" :src="newStaff.imagePreview" alt="Foto elegida" />
          <span v-else>📷 Seleccionar imagen</span>
        </div>
        <div class="campos">
          <label>Nombre completo *<input v-model="newStaff.nombre" type="text" required /></label>
          <label>Teléfono *<input v-model="newStaff.telefono" type="tel" required /></label>
          <label>Documento (opcional)<input v-model="newStaff.documento" type="text" inputmode="numeric" @input="filterDocumento" /></label>
          <label>Fecha del examen médico<input v-model="newStaff.fecha_examen" type="date" /></label>
        </div>
        <label>Foto del examen médico (opcional)</label>
        <div class="subir" @click="triggerFileInputExamen">
          <input ref="fileInputExamen" type="file" accept="image/*,application/pdf" hidden @change="handleExamenUpload" />
          <span v-if="!newStaff.examenPreview">📄 Subir examen</span>
          <img v-else-if="isImageExamen" :src="newStaff.examenPreview" alt="Examen elegido" />
          <span v-else>PDF cargado</span>
        </div>
        <div class="pie">
          <button type="button" class="btn line" @click="closeAddStaffModal">Cancelar</button>
          <button type="submit" class="btn pink" :disabled="isSubmitting">{{ isSubmitting ? 'Agregando…' : 'Agregar personal' }}</button>
        </div>
      </form>
    </div>

    <div v-if="confirmacion" class="modal encima" role="alertdialog" aria-modal="true" @click.self="responder(false)" @keydown.esc="responder(false)">
      <div class="hoja conf">
        <div class="icono">{{ confirmacion.icono }}</div>
        <h3>{{ confirmacion.titulo }}</h3>
        <p>{{ confirmacion.texto }}</p>
        <strong v-if="confirmacion.monto">{{ confirmacion.monto }}</strong>
        <div class="pie">
          <button ref="btnNo" type="button" class="btn line" @click="responder(false)">No, volver</button>
          <button type="button" class="btn pink" @click="responder(true)">{{ confirmacion.boton }}</button>
        </div>
      </div>
    </div>

    <div v-if="aviso" class="aviso" :class="{ mal: aviso.error }" role="status">{{ aviso.error ? '⚠️' : '✓' }} {{ aviso.texto }}</div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { useAdminStore } from '@/stores/admin'
import axios from 'axios'
import { API_BASE_URL } from '../config/api'

const router = useRouter()

const confirmacion = ref(null)
const aviso = ref(null)
const btnNo = ref(null)
let resolver = null
let reloj = null

const confirmar = (datos) => new Promise((resolve) => {
  resolver?.(false)
  resolver = resolve
  confirmacion.value = datos
  nextTick(() => btnNo.value?.focus())
})
const responder = (si) => {
  confirmacion.value = null
  resolver?.(si)
  resolver = null
}
const avisar = (texto, error = false) => {
  clearTimeout(reloj)
  aviso.value = { texto, error }
  reloj = setTimeout(() => { aviso.value = null }, error ? 6000 : 3000)
}
const pesos = (n) => '$ ' + Number(n || 0).toLocaleString('es-CO')
const adminStore = useAdminStore()

const showAddStaffModal = ref(false)
const mostrarSelector = ref(false)
const isSubmitting = ref(false)
const listo = ref(false)
const mujeres = ref([])
const turnosActivos = ref([])
const turnosPagadas = ref([])
const turnoSeleccionadoId = ref(null)
const fichasDisponibles = ref(0)
const fichasGeneradas = ref(0)
const fichasPorMujer = ref({})
const tragoDisponible = ref(0)
const mediasVendidas = ref(0)
const botellasVendidas = ref(0)
const tragoPorMujer = ref({})
const valorTrago = ref(0)
const pasoPago = ref(1)
const coronitasDisponibles = ref(0)
const coronitasGeneradas = ref(0)
const coronitasPorMujer = ref({})
const ratosPorMujer = ref({})
const errorCoronitas = ref('')
const turnoVentaId = ref(null)
const mostrarPago = ref(false)
const mujerPago = ref(null)
const cantidadCoronitas = ref(0)
const errorPago = ref('')
const pagando = ref(false)
const mostrarRato = ref(false)
const mujerRato = ref(null)
const minutosRato = ref(0)
const valorRato = ref(0)
const errorRato = ref('')
const guardandoRato = ref(false)
const fileInput = ref(null)
const fileInputExamen = ref(null)

const staffVacio = () => ({
  nombre: '', documento: '', telefono: '', foto: null, imagePreview: null,
  fecha_examen: '', foto_examen: null, examenPreview: null,
})
const newStaff = ref(staffVacio())

const isImageExamen = computed(() => newStaff.value.foto_examen && newStaff.value.foto_examen.startsWith('data:image'))
const fichasEntregadas = computed(() => Math.max(0, Number(fichasGeneradas.value || 0) - Number(fichasDisponibles.value || 0)))
const coronitasEntregadas = computed(() => Math.max(0, Number(coronitasGeneradas.value || 0) - Number(coronitasDisponibles.value || 0)))

const previewShows = computed(() => fichasDe(mujerPago.value?.id)?.total || 0)
const previewTragoYa = computed(() => tragoDe(mujerPago.value?.id)?.total || 0)
const previewTragoNuevo = computed(() => Number(valorTrago.value) || 0)
const previewCoronitasYa = computed(() => coronitasDe(mujerPago.value?.id)?.total || 0)
const previewCoronitasNuevas = computed(() => (Number(cantidadCoronitas.value) || 0) * 5000)
const previewRatos = computed(() => valorRatos({ mujer: { id: mujerPago.value?.id } }))
const previewTotal = computed(() =>
  Number(mujerPago.value?.valorTurno || 0) + previewShows.value + previewTragoYa.value +
  previewTragoNuevo.value + previewCoronitasYa.value + previewCoronitasNuevas.value + previewRatos.value
)

const piezasPreview = computed(() => {
  const minutos = Number(minutosRato.value) || 0
  if (minutos <= 0) return 0
  return Math.ceil(minutos / 20)
})
const descuentoPreview = computed(() => piezasPreview.value * 10000)
const quedaPreview = computed(() => (Number(valorRato.value) || 0) - descuentoPreview.value)

const mujeresDisponibles = computed(() => {
  const ocupadas = new Set([
    ...turnosActivos.value.map(t => t.mujer?.id),
    ...turnosPagadas.value.map(t => t.mujer?.id),
  ])
  return mujeres.value.filter(m => !ocupadas.has(m.id))
})

const volver = () => router.back()

const formatearEntrada = (fecha) => {
  if (!fecha) return 'sin hora'
  const d = new Date(fecha)
  if (Number.isNaN(d.getTime())) return 'sin hora'
  return new Intl.DateTimeFormat('es-CO', {
    day: '2-digit', month: '2-digit', hour: 'numeric', minute: '2-digit',
    hour12: true, timeZone: 'America/Bogota'
  }).format(d)
}

const fichasDe = (mujerId) => fichasPorMujer.value[mujerId] || null
const tragoDe = (mujerId) => tragoPorMujer.value[mujerId] || null
const coronitasDe = (mujerId) => coronitasPorMujer.value[mujerId] || null
const ratosDe = (turno) => ratosPorMujer.value[turno.mujer?.id] || { items: [], total: 0, piezas: 0, valor_piezas: 0 }

const cantidadShow = (turno) => fichasDe(turno.mujer?.id)?.cantidad || 0
const valorShow = (turno) => fichasDe(turno.mujer?.id)?.total || 0
const valorTragoDe = (turno) => tragoDe(turno.mujer?.id)?.total || 0
const cantidadCorona = (turno) => coronitasDe(turno.mujer?.id)?.cantidad || 0
const valorCorona = (turno) => coronitasDe(turno.mujer?.id)?.total || 0
const valorRatos = (turno) => Number(ratosDe(turno).total || 0)
const piezasRatos = (turno) => Number(ratosDe(turno).piezas || 0)
const valorPiezasRatos = (turno) => Number(ratosDe(turno).valor_piezas || 0)

const textoRato = (rato) => {
  const piezas = Number(rato.piezas) || 0
  const textoPieza = piezas === 1 ? 'una pieza' : `${piezas} piezas`
  return `Rato de ${rato.minutos} minutos, $ ${Number(rato.valor || 0).toLocaleString('es-CO')}. Se descuenta ${textoPieza}. Quedan $ ${Number(rato.queda || 0).toLocaleString('es-CO')}.`
}

const totalDe = (turno) =>
  Number(turno.valor_turno || 0) + Number(valorShow(turno)) + Number(valorTragoDe(turno)) + Number(valorCorona(turno)) + valorRatos(turno)

const conPuntos = (n) => {
  if (n === '' || n === null || n === undefined) return ''
  const numero = Number(n)
  if (!Number.isFinite(numero)) return ''
  return numero.toLocaleString('es-CO')
}
const leerCifra = (e) => {
  const numero = Number(e.target.value.replace(/\D/g, ''))
  e.target.value = conPuntos(numero)
  return numero
}

const busqueda = ref('')
const busquedaSelector = ref('')
const limpio = (t) => (t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim()
const filtrar = (lista) => lista.filter(t => limpio(t.mujer?.nombre).includes(limpio(busqueda.value)))
const filtrarMujeres = computed(() => mujeresDisponibles.value.filter(m => limpio(m.nombre).includes(limpio(busquedaSelector.value))))

const turnoAbierto = computed(() =>
  [...turnosActivos.value, ...turnosPagadas.value].find(t => t.id === turnoSeleccionadoId.value) || null
)
const estaPagada = computed(() => turnosPagadas.value.some(t => t.id === turnoSeleccionadoId.value))
const abrirTurno = (turno) => { turnoSeleccionadoId.value = turno.id }
const cerrarTurno = () => { turnoSeleccionadoId.value = null }

const cargarMujeres = async () => {
  try {
    const res = await axios.get(`${API_BASE_URL}/mujeres/dueno/${adminStore.dueno_id}`)
    mujeres.value = res.data
  } catch (e) {
    console.error(e)
  }
}

const cargarTurnos = async () => {
  try {
    const res = await axios.get(`${API_BASE_URL}/turnos_mujeres/activos/${adminStore.bar_id}`)
    turnosActivos.value = res.data || []
  } catch (e) {
    console.error(e)
  }
  try {
    const res = await axios.get(`${API_BASE_URL}/turnos_mujeres/pagadas/${adminStore.bar_id}`)
    turnosPagadas.value = res.data || []
  } catch (e) {
    console.error(e)
  }
}

const obtenerTurnoAbierto = async () => {
  try {
    const res = await axios.get(`${API_BASE_URL}/venta_1x1/turno_abierto/${adminStore.bar_id}/${adminStore.id}`)
    if (res.data.existe) {
      turnoVentaId.value = res.data.turno_id
      await cargarFichas()
      return
    }
  } catch (e) {
    console.error(e)
  }
  try {
    const res = await axios.get(`${API_BASE_URL}/venta_1x1/turno_abierto_bar/${adminStore.bar_id}`)
    if (res.data.existe) {
      turnoVentaId.value = res.data.turno_id
      await cargarFichas()
      return
    }
  } catch (e) {
    console.error(e)
  }
  turnoVentaId.value = null
}

const cargarFichas = async () => {
  if (!turnoVentaId.value) return
  try {
    const res = await axios.get(`${API_BASE_URL}/shows/disponibles/${turnoVentaId.value}`)
    fichasDisponibles.value = res.data.disponibles || 0
    fichasGeneradas.value = res.data.generadas || 0
    const mapa = {}
    for (const f of res.data.por_mujer || []) mapa[f.mujer_id] = { cantidad: f.cantidad, total: f.total }
    fichasPorMujer.value = mapa
  } catch (e) {
    console.error('Error cargando fichas', e)
  }
  try {
    const res = await axios.get(`${API_BASE_URL}/trago/disponibles/${turnoVentaId.value}`)
    tragoDisponible.value = res.data.disponibles || 0
    mediasVendidas.value = res.data.medias || 0
    botellasVendidas.value = res.data.botellas || 0
    const mapa = {}
    for (const f of res.data.por_mujer || []) mapa[f.mujer_id] = { total: f.total }
    tragoPorMujer.value = mapa
  } catch (e) {
    console.error('Error cargando fichas de trago', e)
  }
  try {
    const res = await axios.get(`${API_BASE_URL}/coronitas/disponibles/${turnoVentaId.value}`)
    errorCoronitas.value = ''
    coronitasDisponibles.value = res.data.disponibles || 0
    coronitasGeneradas.value = res.data.generadas || 0
    const mapa = {}
    for (const f of res.data.por_mujer || []) mapa[f.mujer_id] = { cantidad: f.cantidad, total: f.total }
    coronitasPorMujer.value = mapa
  } catch (e) {
    errorCoronitas.value = 'No se pudieron cargar las fichas de coronita. Reinicia el backend.'
    console.error('Error cargando coronitas', e)
  }
  try {
    const res = await axios.get(`${API_BASE_URL}/ratos/turno/${turnoVentaId.value}`)
    const mapa = {}
    for (const f of res.data.por_mujer || []) mapa[f.mujer_id] = f
    ratosPorMujer.value = mapa
  } catch (e) {
    console.error('Error cargando ratos', e)
  }
}

const abrirSelectorMujeres = () => {
  busquedaSelector.value = ''
  mostrarSelector.value = true
}

const darTurno = async (mujer) => {
  if (!await confirmar({ icono: '💃', titulo: '¿Dar turno?', texto: `${mujer.nombre} quedará en turno.`, boton: 'Sí, dar turno' })) return
  try {
    const res = await axios.post(`${API_BASE_URL}/turnos_mujeres/crear`, {
      mujer_id: mujer.id,
      bar_id: adminStore.bar_id,
      administrador_id: adminStore.id
    })
    mostrarSelector.value = false
    turnoVentaId.value = res.data.turno_venta_id
    await cargarTurnos()
    await cargarFichas()
    avisar(`Turno dado a ${mujer.nombre}`)
  } catch (e) {
    console.error(e)
    avisar(e.response?.data?.detail || 'Error al dar turno', true)
  }
}

const barrarTurno = async (turno) => {
  if (!await confirmar({ icono: '🗑️', titulo: '¿Eliminar turno?', texto: `Se eliminará el turno de ${turno.mujer?.nombre}.`, boton: 'Sí, eliminar' })) return
  try {
    await axios.post(`${API_BASE_URL}/turnos_mujeres/barrar/${turno.id}`)
    if (turnoSeleccionadoId.value === turno.id) turnoSeleccionadoId.value = null
    await cargarTurnos()
    await cargarFichas()
  } catch (e) {
    console.error(e)
    avisar(e.response?.data?.detail || 'No se pudo eliminar el turno', true)
  }
}

const asignarFicha = async (mujerId) => {
  if (!mujerId) return
  if (fichasDisponibles.value <= 0) {
    avisar('No hay fichas de show disponibles', true)
    return
  }
  const nombre = turnosActivos.value.find(t => t.mujer?.id === mujerId)?.mujer?.nombre || 'esta mujer'
  if (!await confirmar({ icono: '🎟️', titulo: '¿Entregar ficha de show?', texto: `1 ficha de show para ${nombre}.`, boton: 'Sí, entregar' })) return
  try {
    const res = await axios.post(`${API_BASE_URL}/shows/asignar`, {
      turno_venta_id: turnoVentaId.value,
      mujer_id: mujerId,
      bar_id: adminStore.bar_id
    })
    fichasPorMujer.value = {
      ...fichasPorMujer.value,
      [mujerId]: { cantidad: res.data.fichas_mujer, total: res.data.total_mujer }
    }
    fichasDisponibles.value = res.data.disponibles
    avisar(`Ficha de show entregada a ${nombre}`)
  } catch (e) {
    avisar(e.response?.data?.detail || 'No se pudo asignar la ficha', true)
  }
}

const abrirRato = (turno) => {
  mujerRato.value = { turnoId: turno.id, id: turno.mujer?.id, nombre: turno.mujer?.nombre || 'Sin nombre' }
  minutosRato.value = 0
  valorRato.value = 0
  errorRato.value = ''
  mostrarRato.value = true
}

const cerrarRato = () => {
  mostrarRato.value = false
  mujerRato.value = null
  errorRato.value = ''
}

const guardarRato = async () => {
  const minutos = Number(minutosRato.value) || 0
  const valor = Number(valorRato.value) || 0
  if (minutos <= 0) {
    errorRato.value = 'Escribe los minutos del rato.'
    return
  }
  if (valor < 0) {
    errorRato.value = 'El valor no puede ser negativo.'
    return
  }
  if (!await confirmar({ icono: '⏱️', titulo: '¿Guardar rato?', texto: `${mujerRato.value.nombre}: ${minutos} minutos por ${pesos(valor)}. Quedan ${pesos(quedaPreview.value)}.`, boton: 'Sí, guardar' })) return
  guardandoRato.value = true
  errorRato.value = ''
  try {
    await axios.post(`${API_BASE_URL}/ratos/crear`, {
      turno_venta_id: turnoVentaId.value,
      turno_mujer_id: mujerRato.value.turnoId,
      mujer_id: mujerRato.value.id,
      bar_id: adminStore.bar_id,
      minutos,
      valor
    })
    cerrarRato()
    avisar('Rato guardado')
    await cargarFichas()
  } catch (e) {
    errorRato.value = e.response?.data?.detail || 'No se pudo guardar el rato'
  } finally {
    guardandoRato.value = false
  }
}

const abrirPago = (turno) => {
  mujerPago.value = {
    turnoId: turno.id,
    id: turno.mujer?.id,
    nombre: turno.mujer?.nombre || 'Sin nombre',
    valorTurno: Number(turno.valor_turno || 0)
  }
  cantidadCoronitas.value = 0
  valorTrago.value = 0
  pasoPago.value = 1
  errorPago.value = ''
  mostrarPago.value = true
}

const cerrarPago = () => {
  mostrarPago.value = false
  mujerPago.value = null
  valorTrago.value = 0
  pasoPago.value = 1
  errorPago.value = ''
}

const siguienteCoronitas = async () => {
  const cantidad = Number(cantidadCoronitas.value) || 0
  if (cantidad < 0) {
    errorPago.value = 'El número no puede ser negativo.'
    return
  }
  if (cantidad > coronitasDisponibles.value) {
    errorPago.value = `Solo hay ${coronitasDisponibles.value} fichas de coronita disponibles.`
    return
  }
  errorPago.value = ''
  if (cantidad > 0 && !await confirmar({ icono: '🍺', titulo: '¿Confirmas las coronitas?', texto: `${cantidad} coronita(s) para ${mujerPago.value.nombre}: ${pesos(cantidad * 5000)}. Se guardan al pagar.`, boton: 'Sí, son correctas' })) return
  if (Number(tragoDisponible.value || 0) <= 0) {
    valorTrago.value = 0
    pasoPago.value = 3
    return
  }
  pasoPago.value = 2
}

const sinTrago = () => {
  valorTrago.value = 0
  errorPago.value = ''
  pasoPago.value = 3
}

const siguienteTrago = async () => {
  const disponible = Number(tragoDisponible.value || 0)
  let valor = Number(valorTrago.value) || 0
  if (disponible <= 0) {
    valorTrago.value = 0
    errorPago.value = ''
    pasoPago.value = 3
    return
  }
  if (valor < 0) {
    errorPago.value = 'El valor no puede ser negativo.'
    return
  }
  if (valor > disponible) {
    errorPago.value = `Solo hay $ ${disponible.toLocaleString('es-CO')} disponibles.`
    return
  }
  errorPago.value = ''
  if (valor > 0 && !await confirmar({ icono: '🥃', titulo: '¿Confirmas el trago?', texto: `${pesos(valor)} en fichas de trago para ${mujerPago.value.nombre}. Se guardan al pagar.`, boton: 'Sí, es correcto' })) return
  pasoPago.value = 3
}

const confirmarPago = async () => {
  const cantidad = Number(cantidadCoronitas.value) || 0
  const valor = Number(valorTrago.value) || 0
  if (!await confirmar({ icono: '💵', titulo: '¿Seguro que quieres pagar?', texto: `Pago a ${mujerPago.value.nombre}`, monto: pesos(previewTotal.value), boton: 'Sí, pagar' })) return
  pagando.value = true
  errorPago.value = ''
  try {
    await axios.post(`${API_BASE_URL}/coronitas/pagar`, {
      turno_venta_id: turnoVentaId.value,
      turno_mujer_id: mujerPago.value.turnoId,
      mujer_id: mujerPago.value.id,
      bar_id: adminStore.bar_id,
      cantidad,
      valor_trago: valor
    })
    turnoSeleccionadoId.value = null
    cerrarPago()
    avisar('Pago guardado')
    await cargarTurnos()
    await cargarFichas()
  } catch (e) {
    errorPago.value = e.response?.data?.detail || 'No se pudo pagar'
  } finally {
    pagando.value = false
  }
}

const triggerFileInput = () => fileInput.value.click()
const triggerFileInputExamen = () => fileInputExamen.value.click()

const handleImageUpload = (e) => {
  const file = e.target.files[0]
  if (!file) return
  const reader = new FileReader()
  reader.onload = (ev) => {
    newStaff.value.imagePreview = ev.target.result
    newStaff.value.foto = ev.target.result
  }
  reader.readAsDataURL(file)
}

const handleExamenUpload = (e) => {
  const file = e.target.files[0]
  if (!file) return
  const reader = new FileReader()
  reader.onload = (ev) => {
    newStaff.value.examenPreview = ev.target.result
    newStaff.value.foto_examen = ev.target.result
  }
  reader.readAsDataURL(file)
}

const filterDocumento = (e) => {
  const value = e.target.value.replace(/\D/g, '')
  newStaff.value.documento = value
  e.target.value = value
}

const addStaff = async () => {
  if (!newStaff.value.nombre?.trim()) return avisar('El nombre es obligatorio', true)
  if (!newStaff.value.telefono?.trim()) return avisar('El teléfono es obligatorio', true)
  if (!await confirmar({ icono: '👤', titulo: '¿Agregar personal?', texto: `${newStaff.value.nombre} · ${newStaff.value.telefono}`, boton: 'Sí, agregar' })) return
  isSubmitting.value = true
  const payload = {
    nombre: newStaff.value.nombre.trim(),
    telefono: newStaff.value.telefono.trim(),
    documento: newStaff.value.documento?.trim() || null,
    foto: newStaff.value.foto || null,
    agregado_por: adminStore.id || null,
    dueno_id: adminStore.dueno_id,
  }
  if (newStaff.value.fecha_examen && newStaff.value.fecha_examen.trim()) payload.fecha_examen = newStaff.value.fecha_examen
  if (newStaff.value.foto_examen) payload.foto_examen = newStaff.value.foto_examen
  try {
    await axios.post(`${API_BASE_URL}/mujeres`, payload)
    avisar('Personal agregado correctamente')
    closeAddStaffModal()
    await cargarMujeres()
  } catch (error) {
    console.error('Error completo del servidor:', error.response?.data)
    const mensaje = error.response?.data?.detail || 'Error al crear'
    avisar(typeof mensaje === 'string' ? mensaje : JSON.stringify(mensaje), true)
  } finally {
    isSubmitting.value = false
  }
}

const closeAddStaffModal = () => {
  showAddStaffModal.value = false
  newStaff.value = staffVacio()
}

onMounted(async () => {
  await cargarMujeres()
  await cargarTurnos()
  await obtenerTurnoAbierto()
  listo.value = true
})
</script>
<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;600;800&display=swap');
.pm { --negro: #000; --panel: #17171a; --borde: #303036; --gris: #a8a8b0; --rosa: #ff4f9a; --blanco: #fff;
  min-height: 100vh; background: var(--negro); color: var(--blanco); padding: 16px; font-family: system-ui, sans-serif; }
.pm *, .pm *::before { box-sizing: border-box; }
.wrap { max-width: 1100px; margin: 0 auto; }
h1, h2, h3, p, dl, dd { margin: 0; }
h1 { font-size: clamp(1.5rem, 5vw, 2.2rem); flex: 1; }
h2 { font-size: 1.15rem; }
.top, .barra { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px; }
.barra { margin: 28px 0 12px; }
.btn { min-height: 46px; padding: 10px 16px; border-radius: 12px; border: 1px solid transparent; font: inherit; font-weight: 700; color: var(--blanco); background: transparent; cursor: pointer; }
.pink { background: var(--rosa); color: var(--negro); }
.line { border-color: var(--borde); background: var(--panel); }
.ghost { color: var(--gris); }
.line.on { border-color: var(--rosa); color: var(--rosa); }
.btn:disabled { opacity: .4; cursor: not-allowed; }
button:focus-visible, input:focus-visible { outline: 2px solid var(--blanco); outline-offset: 2px; }
.resumen { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 20px; }
.resumen div, .ficha { background: var(--panel); border-radius: 16px; padding: 14px 16px; display: flex; flex-direction: column; gap: 4px; }
.resumen strong { font-size: 1.6rem; }
.resumen .destacado { grid-column: 1 / -1; background: var(--rosa); color: var(--negro); }
.destacado strong { font-size: clamp(1.8rem, 8vw, 2.6rem); }
.resumen span, small, .nota, .pista { color: var(--gris); font-size: .85rem; }
.resumen .destacado span { color: var(--negro); font-weight: 700; }
.fichas, .lista { display: grid; gap: 10px; grid-template-columns: repeat(auto-fit, minmax(min(100%, 200px), 1fr)); }
.ficha { border: 1px solid var(--borde); }
.ficha strong { font-size: 1.5rem; color: var(--rosa); }
.lista { grid-template-columns: repeat(auto-fill, minmax(min(100%, 340px), 1fr)); align-items: start; }
.card { background: var(--panel); border: 1px solid var(--borde); border-radius: 18px; padding: 14px; }
.card.abierta { border-color: var(--rosa); }
.card.pagada { border-style: dashed; }
.cabeza { width: 100%; display: flex; align-items: center; flex-wrap: wrap; gap: 12px; padding: 0; border: 0; background: none; color: inherit; font: inherit; text-align: left; cursor: pointer; }
.avatar { flex: none; width: 44px; height: 44px; border-radius: 50%; display: grid; place-items: center; background: var(--blanco); color: var(--negro); font-weight: 800; }
.quien, .total { display: flex; flex-direction: column; min-width: 0; overflow-wrap: anywhere; }
.quien { flex: 1; font-size: 1.1rem; }
.total { margin-left: auto; text-align: right; font-size: 1.2rem; }
.total b { color: var(--rosa); }
.cuenta { margin-top: 12px; }
.cuenta div { display: flex; justify-content: space-between; gap: 12px; padding: 6px 0; border-top: 1px solid var(--borde); }
.cuenta dt { color: var(--gris); }
.cuenta dd { font-weight: 700; }
.cuenta .suma { flex-wrap: wrap; font-size: 1.25rem; border-top: 2px solid var(--rosa); }
.suma dt, .suma dd { color: var(--blanco); }
.ratos { margin-top: 10px; padding: 12px; border-radius: 12px; background: var(--negro); font-size: .9rem; line-height: 1.5; }
.acciones, .pie, .chips { display: flex; flex-wrap: wrap; gap: 8px; }
.acciones { margin-top: 12px; }
.acciones .btn, .pie .btn, .chips .btn { flex: 1 1 130px; }
.pista { text-align: center; margin-top: 8px; }
.vacio { text-align: center; color: var(--gris); border: 1px dashed var(--borde); border-radius: 16px; padding: 24px 16px; margin-top: 20px; }
.vacio h2 { color: var(--blanco); }
.vacio .btn { margin-top: 14px; }
.error { color: var(--rosa); font-weight: 700; margin-top: 10px; }
.modal { position: fixed; inset: 0; z-index: 100; display: flex; align-items: flex-end; justify-content: center; background: rgba(0,0,0,.8); }
.hoja { width: 100%; max-width: 520px; max-height: 92dvh; overflow-y: auto; background: var(--panel); border: 1px solid var(--borde); border-radius: 22px 22px 0 0; padding: 20px 20px calc(20px + env(safe-area-inset-bottom)); }
label { display: block; margin: 14px 0 6px; font-weight: 600; }
input { width: 100%; min-height: 48px; padding: 10px 12px; margin-top: 6px; border-radius: 12px; border: 1px solid var(--borde); background: var(--negro); color: var(--blanco); font-size: 16px; color-scheme: dark; }
.contador { display: flex; gap: 8px; align-items: center; }
.contador input { margin: 0; text-align: center; min-width: 0; }
.contador .btn { min-width: 56px; font-size: 1.4rem; }
.chips { margin-bottom: 4px; }
.chips .btn { flex-basis: 70px; }
.pasos { display: flex; gap: 6px; margin-top: 12px; }
.pasos i { flex: 1; height: 5px; border-radius: 3px; background: var(--borde); }
.pasos i.on { background: var(--rosa); }
.opcion { width: 100%; display: flex; align-items: center; gap: 12px; padding: 10px 0; border: 0; border-bottom: 1px solid var(--borde); background: none; color: var(--blanco); font: inherit; text-align: left; cursor: pointer; }
.pie { margin-top: 20px; }
.campos { display: grid; gap: 0 12px; grid-template-columns: repeat(auto-fit, minmax(min(100%, 210px), 1fr)); }
.subir { border: 2px dashed var(--borde); border-radius: 14px; padding: 18px; text-align: center; cursor: pointer; }
.subir img { max-width: 100%; max-height: 150px; border-radius: 10px; }
.pm { min-height: 100dvh; overflow-x: hidden; -webkit-tap-highlight-color: transparent; }
.btn, .cabeza, .opcion, .subir { touch-action: manipulation; }
@media (max-width: 599px) {
  .pm { padding: 12px 12px calc(24px + env(safe-area-inset-bottom)); }
  .top > .line { width: 100%; }
  h1 { text-align: right; }
  .fichas { grid-template-columns: 1fr; }
  .ficha { display: grid; grid-template-columns: 1fr auto; align-items: center; }
  .ficha small { grid-column: 1 / -1; }
  .barra .pink { min-height: 50px; }
  .acciones { display: grid; grid-template-columns: 1fr 1fr; }
  .acciones .btn { min-height: 52px; }
  .acciones .pink { grid-column: 1 / -1; order: -1; font-size: 1.1rem; }
  .acciones .ghost { grid-column: 1 / -1; }
  .pie .btn { min-height: 52px; }
}
@media (max-width: 359px) {
  .total { width: 100%; text-align: left; }
}
@media (min-width: 700px) {
  .pm { padding: 32px; }
  .resumen { grid-template-columns: 1fr 1fr 2fr; }
  .resumen .destacado { grid-column: auto; }
  .modal { align-items: center; padding: 20px; }
  .hoja { border-radius: 22px; }
}

/* Acabado visual */
.pm { font-family: 'Outfit', system-ui, sans-serif; background: radial-gradient(ellipse 90% 380px at 50% 0, rgba(255,79,154,.28), transparent), var(--negro); }
h1 { font-weight: 800; letter-spacing: -.02em; }
.btn { border-radius: 999px; transition: transform .12s; }
.btn:active:not(:disabled) { transform: scale(.96); }
.pink { background: linear-gradient(135deg, #ff85bb, #ff2e88); box-shadow: 0 6px 20px rgba(255,46,136,.35); }
.resumen .destacado { background: linear-gradient(135deg, #fff, #ffc2dc 45%, #ff4f9a); box-shadow: 0 10px 30px rgba(255,79,154,.3); }
.ficha { background: linear-gradient(160deg, #26161f, var(--panel) 65%); border-color: #4a2838; }
.card { border-radius: 24px; transition: border-color .2s, box-shadow .2s; }
.card.abierta { box-shadow: 0 0 0 1px var(--rosa), 0 12px 32px rgba(255,79,154,.2); }
.avatar { width: 50px; height: 50px; background: linear-gradient(135deg, #fff, #ff7db6); border: 2px solid var(--rosa); }
.hoja { box-shadow: 0 -8px 40px rgba(255,79,154,.18); }
.encima { z-index: 200; }
.conf { max-width: 420px; text-align: center; border-color: var(--rosa); }
.conf h3 { font-size: 1.5rem; }
.conf p { margin-top: 8px; color: var(--gris); overflow-wrap: anywhere; }
.conf strong { display: block; margin-top: 12px; font-size: 2.4rem; color: var(--rosa); }
.icono { width: 76px; height: 76px; margin: 0 auto 12px; display: grid; place-items: center; font-size: 2.2rem; border-radius: 50%; background: rgba(255,79,154,.18); }
.aviso { position: fixed; z-index: 300; left: 12px; right: 12px; top: calc(12px + env(safe-area-inset-top)); max-width: 440px; margin: auto; padding: 14px 18px; border-radius: 16px; background: var(--blanco); color: var(--negro); font-weight: 700; box-shadow: 0 8px 30px rgba(0,0,0,.5); }
.aviso.mal { background: var(--rosa); }

/* Botones */
.btn { display: inline-flex; align-items: center; justify-content: center; gap: 8px; min-height: 52px; padding: 10px 20px; }
.line { background: linear-gradient(180deg, #2a2a30, #19191d); border: 1px solid #45454f; box-shadow: 0 4px 0 #09090b; }
.pink { box-shadow: 0 4px 0 #a80f55, 0 8px 22px rgba(255,46,136,.35); }
.btn:active:not(:disabled), .accion:active:not(:disabled) { transform: translateY(3px); box-shadow: none; }
.volver { background: var(--blanco); color: var(--negro); padding-left: 8px; box-shadow: 0 4px 0 #8b8b93; }
.volver .ic { width: 36px; height: 36px; border-radius: 50%; display: grid; place-items: center; background: var(--negro); color: var(--blanco); font-size: 1.2rem; }
.acciones { display: grid; grid-template-columns: 1fr; gap: 10px; }
.accion { width: 100%; display: flex; align-items: center; gap: 14px; min-height: 68px; padding: 10px 14px; border-radius: 20px; border: 1px solid #45454f; background: linear-gradient(180deg, #2a2a30, #1c1c21); box-shadow: 0 4px 0 #09090b; color: var(--blanco); font: inherit; text-align: left; cursor: pointer; }
.accion > .ic { flex: none; width: 46px; height: 46px; display: grid; place-items: center; border-radius: 14px; background: rgba(255,79,154,.2); font-size: 1.4rem; }
.accion b { display: block; font-size: 1.1rem; }
.accion em { display: block; font-style: normal; font-size: .85rem; color: #c4c4cc; }
.accion.pagar { border-color: transparent; background: linear-gradient(135deg, #ff85bb, #ff2e88); color: var(--negro); box-shadow: 0 4px 0 #a80f55; }
.pagar em { color: var(--negro); }
.pagar > .ic { background: var(--blanco); }
.accion.borrar { background: transparent; border: 1px dashed #77777f; box-shadow: none; }
.accion:disabled { opacity: .4; cursor: not-allowed; }
.ver { width: 100%; min-height: 48px; margin-top: 12px; border-radius: 999px; border: 1px solid var(--rosa); background: rgba(255,79,154,.12); color: var(--blanco); font: inherit; font-weight: 700; cursor: pointer; }
.opcion { padding: 12px; margin-top: 8px; border: 1px solid #45454f; border-radius: 18px; }
.subir { border-color: var(--rosa); background: rgba(255,79,154,.08); font-weight: 700; }
.accion:focus-visible, .ver:focus-visible { outline: 2px solid var(--blanco); outline-offset: 2px; }

/* Buscador y pantalla de cada mujer */
.card { cursor: pointer; }
.buscador { display: flex; align-items: center; gap: 10px; margin-top: 24px; padding: 4px 8px 4px 18px; border-radius: 999px; background: var(--panel); border: 2px solid var(--rosa); }
.buscador input { flex: 1; min-width: 0; margin: 0; border: 0; background: transparent; }
.buscador button { width: 44px; height: 44px; border: 0; border-radius: 50%; background: var(--blanco); color: var(--negro); cursor: pointer; }
.panel { max-height: 100dvh; }
.cerrar { width: 100%; }
.perfil { display: flex; flex-direction: column; align-items: center; text-align: center; gap: 4px; margin: 20px 0; overflow-wrap: anywhere; }
.perfil h3 { font-size: 1.6rem; }
.perfil strong { font-size: 2.6rem; color: var(--rosa); margin-top: 8px; }
.panel h4 { margin: 24px 0 0; font-size: 1.15rem; }
.panel .pie .accion { width: 100%; }
@media (max-width: 699px) { .panel { height: 100dvh; border-radius: 0; padding-top: calc(16px + env(safe-area-inset-top)); } }

/* Un color para cada acción */
.accion.pagar { background: #22c55e; color: #000; box-shadow: 0 4px 0 #126b33; }
.accion.show { background: #ff4f9a; border-color: transparent; color: #000; box-shadow: 0 4px 0 #a80f55; }
.accion.rato { background: #38bdf8; border-color: transparent; color: #000; box-shadow: 0 4px 0 #0b6c99; }
.show em, .rato em { color: #000; }
.show > .ic, .rato > .ic { background: #fff; }
.accion.borrar { border-color: #ef4444; color: #ff8a8a; }
.accion.borrar em { color: #ff8a8a; }

/* Detalle de ratos */
.rato-caja { margin-top: 10px; padding: 14px; border-radius: 16px; background: var(--negro); border: 1px solid #38bdf8; }
.rato-caja header { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; font-size: 1.1rem; }
.rato-caja header span { color: #38bdf8; font-weight: 700; }
.rato-caja .queda dt, .rato-caja .queda dd { color: #38bdf8; font-weight: 800; font-size: 1.15rem; }
.rato-total { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; margin-top: 12px; padding: 16px; border-radius: 16px; background: #38bdf8; color: #000; font-weight: 800; }
.rato-total strong { font-size: 1.6rem; }

/* Registrar mujer nueva */
.nuevo { width: 100%; display: flex; align-items: center; gap: 14px; padding: 12px 16px; border-radius: 18px; border: 2px dashed #c4b5fd; background: #7c3aed; color: #fff; font: inherit; text-align: left; cursor: pointer; }
.nuevo .ic { flex: none; min-width: 56px; height: 50px; display: grid; place-items: center; border-radius: 14px; background: #fff; font-size: 1.2rem; }
.nuevo b { display: block; font-size: 1.1rem; }
.nuevo em { display: block; font-style: normal; font-size: .85rem; }
.nuevo .flecha { margin-left: auto; font-size: 2rem; }
.nuevo:active { transform: scale(.98); }
.nuevo:focus-visible { outline: 2px solid #fff; outline-offset: 2px; }
</style>