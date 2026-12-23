<template>
  <div class="inv-overlay">
    <div class="inv-modal">
      <!-- Luces de fondo decorativas -->
      <span class="glow glow-a" aria-hidden="true"></span>
      <span class="glow glow-b" aria-hidden="true"></span>

      <!-- BARRA SUPERIOR -->
      <header class="topbar">
        <div class="brand">
          <span class="brand-dot"></span>
          <span class="brand-text">Inventario</span>
        </div>
        <button @click="cancelAndExit" class="btn-cancel-exit" title="Cancelar y Salir">
          <span class="x">✕</span>
          <span class="btn-cancel-text">Salir</span>
        </button>
      </header>

      <!-- LOADER GLOBAL -->
      <Transition name="fade">
        <div v-if="cargando" class="global-loader">
          <div class="spinner"></div>
          <p>Cargando productos del bar...</p>
        </div>
      </Transition>

      <Transition name="view" mode="out-in">
        <!-- ==================== VISTA: OPCIONES ==================== -->
        <div v-if="currentView === 'options'" key="options" class="view options-view">
          <h2 class="title-question">¿Qué deseas hacer hoy?</h2>
          <p class="subtitle">Gestiona el stock de tu bar en pocos pasos</p>

          <!-- Estadísticas rápidas -->
          <div class="stats-row">
            <div class="stat">
              <span class="stat-num">{{ products.length }}</span>
              <span class="stat-label">Productos</span>
            </div>
            <div class="stat">
              <span class="stat-num pink">{{ Object.keys(stockMovements).length }}</span>
              <span class="stat-label">Aumentos</span>
            </div>
            <div class="stat">
              <span class="stat-num">{{ newProducts.length }}</span>
              <span class="stat-label">Nuevos</span>
            </div>
          </div>

          <div class="options-buttons">
            <button
              @click="viewStockManagement"
              class="btn-option pink-option"
              :disabled="cargando || products.length === 0"
            >
              <span class="icon">📈</span>
              <span class="opt-title">Aumentar Stock Existente</span>
              <span class="opt-desc">Recorre todos los productos</span>
            </button>

            <button
              @click="currentView = 'single'"
              class="btn-option white-option"
              :disabled="cargando || products.length === 0"
            >
              <span class="icon">➕</span>
              <span class="opt-title">Aumentar un producto</span>
              <span class="opt-desc">Busca y agrega rápido</span>
            </button>

            <button @click="currentView = 'adding'" class="btn-option gray-option">
              <span class="icon">📦</span>
              <span class="opt-title">Agregar Productos Nuevos</span>
              <span class="opt-desc">Crea productos con foto</span>
            </button>

            <button @click="currentView = 'summary'" class="btn-option black-option">
              <span class="icon">📝</span>
              <span class="opt-title">Finalizar</span>
              <span class="opt-desc">Revisa y confirma factura</span>
            </button>
          </div>

          <!-- Mensaje si no hay productos -->
          <div v-if="!cargando && products.length === 0" class="empty-state">
            <p>⚠️ No hay productos registrados en este bar</p>
            <button @click="cargarProductos" class="btn-primary">Recargar productos</button>
          </div>

          <!-- Resumen de movimientos pendientes -->
          <div
            v-if="Object.keys(stockMovements).length > 0 || newProducts.length > 0"
            class="stock-history-summary"
          >
            <h3>Movimientos pendientes</h3>
            <div class="history-scroll-area">
              <div v-if="Object.keys(stockMovements).length > 0">
                <h4>Aumentos de stock</h4>
                <div v-for="(movement, id) in stockMovements" :key="id" class="history-item">
                  <div class="item-visuals">
                    <img :src="movement.productImage" :alt="movement.productName" class="product-thumb-sm" />
                    <span class="history-name">{{ movement.productName }}</span>
                  </div>
                  <span class="history-qty-added">+{{ movement.addedQuantity }}</span>
                  <span class="history-details">Antes: {{ movement.initialQuantity }}</span>
                </div>
              </div>

              <div v-if="newProducts.length > 0" class="mt-15">
                <h4>Productos nuevos</h4>
                <div v-for="product in newProducts" :key="product.id" class="history-item new-item">
                  <div class="item-visuals">
                    <img :src="product.image || 'https://via.placeholder.com/36'" :alt="product.name" class="product-thumb-sm" />
                    <span class="history-name">{{ product.name }}</span>
                  </div>
                  <span class="history-qty-added">Stock: {{ product.quantity }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- ==================== VISTA: AUMENTAR UN PRODUCTO ==================== -->
        <div v-else-if="currentView === 'single'" key="single" class="view single-view">
          <button @click="goBackToOptions" class="btn-back">← Volver a opciones</button>
          <h2 class="title-question small">Selecciona un producto</h2>

          <!-- Lista de productos -->
          <template v-if="!selectedSingleProduct">
            <div class="search-box">
              <span class="search-icon">🔍</span>
              <input v-model="searchTerm" type="text" placeholder="Buscar producto..." class="search-input" />
              <button v-if="searchTerm" @click="searchTerm = ''" class="search-clear" aria-label="Limpiar búsqueda">✕</button>
            </div>

            <div class="products-list-single">
              <div
                v-for="product in filteredProducts"
                :key="product.id"
                class="product-item-single"
                @click="selectSingleProduct(product)"
              >
                <img :src="product.image || 'https://via.placeholder.com/50'" class="product-thumb" :alt="product.name" />
                <div class="product-info-single">
                  <strong>{{ product.name }}</strong>
                  <span>Stock actual: {{ product.quantity }}</span>
                </div>
                <span class="chev">›</span>
              </div>
              <div v-if="filteredProducts.length === 0" class="empty-state">
                <p>No encontramos productos con ese nombre</p>
              </div>
            </div>
          </template>

          <!-- Pedir cantidad -->
          <div v-else class="single-quantity-form">
            <div class="selected-product">
              <img :src="selectedSingleProduct.image || 'https://via.placeholder.com/100'" :alt="selectedSingleProduct.name" />
              <h3>{{ selectedSingleProduct.name }}</h3>
              <p>Stock actual: <strong>{{ selectedSingleProduct.quantity }}</strong></p>
            </div>

            <div class="input-group">
              <label>Cantidad a agregar</label>
              <div class="stepper">
                <button class="step-btn" @click="adjustSingle(-1)" :disabled="!singleQuantity">−</button>
                <input
                  type="number"
                  v-model.number="singleQuantity"
                  min="1"
                  class="quantity-input"
                  placeholder="0"
                />
                <button class="step-btn" @click="adjustSingle(1)">+</button>
              </div>
              <div class="quick-chips">
                <button v-for="n in [5, 10, 24, 50]" :key="n" class="chip" @click="adjustSingle(n)">+{{ n }}</button>
              </div>
              <p v-if="singleQuantity > 0" class="total-stock">
                Total después:
                <strong class="highlight">{{ selectedSingleProduct.quantity + singleQuantity }}</strong>
              </p>
            </div>

            <div class="single-actions">
              <button @click="selectedSingleProduct = null" class="btn-secondary">← Elegir otro</button>
              <button
                @click="finalizarEntradaUnProducto"
                class="btn-primary"
                :disabled="!singleQuantity || singleQuantity <= 0"
              >
                Finalizar entrada
              </button>
            </div>
          </div>
        </div>

        <!-- ==================== VISTA: AUMENTAR STOCK ==================== -->
        <div v-else-if="currentView === 'managing'" key="managing" class="view managing-view">
          <button @click="goBackToOptions" class="btn-back">← Volver a opciones</button>

          <!-- Sin productos -->
          <div v-if="products.length === 0 && !cargando" class="empty-state full-center">
            <p>⚠️ No hay productos para aumentar stock</p>
            <button @click="cargarProductos" class="btn-primary">Recargar productos</button>
          </div>

          <!-- Con productos -->
          <div v-else class="product-card">
            <!-- Barra de progreso -->
            <div class="progress-track">
              <div class="progress-fill" :style="{ width: progressPercent + '%' }"></div>
            </div>
            <div class="progress-indicator">
              Producto {{ currentProductIndex + 1 }} de {{ products.length }}
            </div>

            <Transition name="swap" mode="out-in">
              <div :key="currentProduct?.id" class="product-body">
                <div class="product-image">
                  <img
                    :src="currentProduct?.image || 'https://via.placeholder.com/300'"
                    :alt="currentProduct?.name || 'Sin nombre'"
                  />
                  <span class="price-badge">
                    {{ currentProduct ? formatPrice(currentProduct.price) : '$0 COP' }}
                  </span>
                </div>
                <h2 class="product-name">{{ currentProduct?.name || 'Cargando...' }}</h2>
              </div>
            </Transition>

            <div class="quantity-section">
              <p class="current-stock">
                Stock antes del aumento:
                <strong>{{ getInitialQuantity(currentProduct?.id) }}</strong>
              </p>
              <div class="input-group">
                <label>Cantidad a agregar</label>
                <div class="stepper">
                  <button class="step-btn" @click="adjustCurrent(-1)" :disabled="currentQty <= 0">−</button>
                  <input
                    type="number"
                    v-model.number="currentQty"
                    min="0"
                    class="quantity-input"
                    placeholder="0"
                  />
                  <button class="step-btn" @click="adjustCurrent(1)">+</button>
                </div>
                <div class="quick-chips">
                  <button v-for="n in [5, 10, 24, 50]" :key="n" class="chip" @click="adjustCurrent(n)">+{{ n }}</button>
                  <button class="chip chip-zero" @click="setZeroCurrent">Sin cambios</button>
                </div>
              </div>

              <p v-if="!productTouched[currentProduct?.id]" class="validation-warning">
                ⚠️ Ingresa una cantidad (incluso 0) para continuar
              </p>
              <p v-if="currentQty > 0" class="total-stock">
                Total después:
                <strong class="highlight">{{ getInitialQuantity(currentProduct?.id) + currentQty }}</strong>
              </p>
            </div>

            <div class="navigation-buttons">
              <button @click="goToPrevious" class="btn-secondary" :disabled="currentProductIndex === 0">
                ← Anterior
              </button>
              <button @click="goToNext" class="btn-primary pink-btn" :disabled="!canProceedToNext">
                {{ isLastProduct ? 'Guardar y volver' : 'Siguiente →' }}
              </button>
            </div>
          </div>
        </div>

        <!-- ==================== VISTA: AGREGAR NUEVOS ==================== -->
        <div v-else-if="currentView === 'adding'" key="adding" class="view adding-view">
          <button @click="goBackToOptions" class="btn-back">← Volver a opciones</button>
          <h2 class="title-question small">Nuevos productos</h2>

          <div v-if="newProducts.length === 0" class="empty-state">
            <p>Aún no has agregado productos nuevos.</p>
          </div>

          <div v-else class="products-list">
            <div v-for="product in newProducts" :key="product.id" class="product-item">
              <img :src="product.image || 'https://via.placeholder.com/60'" :alt="product.name" class="product-thumb" />
              <div class="product-info">
                <span class="product-item-name">{{ product.name }}</span>
                <span class="product-item-price">{{ formatPrice(product.price) }}</span>
                <span class="product-item-qty">Stock: <strong>{{ product.quantity }}</strong></span>
              </div>
              <div class="product-actions">
                <button @click="editProduct(product)" class="btn-icon" title="Editar">✏️</button>
                <button @click="confirmDelete(product)" class="btn-icon" title="Eliminar">🗑️</button>
              </div>
            </div>
          </div>

          <button @click="showAddForm = true" class="btn-add-main pink-btn">
            + Agregar nuevo producto
          </button>

          <!-- Formulario agregar/editar -->
          <Transition name="pop">
            <div v-if="showAddForm" class="modal-overlay-inner" @click.self="closeAddForm">
              <div class="modal-content">
                <button @click="closeAddForm" class="btn-close" aria-label="Cerrar">×</button>
                <h3>{{ editingProduct ? 'Editar producto' : 'Agregar nuevo producto' }}</h3>

                <div class="form-group">
                  <label class="file-upload-label">
                    <input type="file" @change="handleProductImageUpload" accept="image/*" hidden />
                    <span class="upload-icon">📷</span>
                    <span v-if="!newProduct.imageFile && !newProduct.image" class="file-name-display">Adjuntar imagen del producto</span>
                    <span v-else-if="newProduct.imageFile" class="file-name-display">
                      Imagen cargada: <strong>{{ newProduct.imageFile.name }}</strong>
                    </span>
                    <span v-else class="file-name-display">Imagen actual: vista previa</span>
                  </label>
                  <div v-if="newProduct.image" class="image-preview">
                    <img :src="newProduct.image" alt="Previsualización" class="product-thumb-preview" />
                  </div>
                </div>

                <div class="form-group">
                  <label class="letras">Nombre del producto</label>
                  <input v-model="newProduct.name" type="text" placeholder="Ej: aguardiente" class="form-input" />
                </div>
                <div class="form-group">
                  <label class="letras">Precio (COP)</label>
                  <input v-model="formattedPrice" type="text" inputmode="numeric" placeholder="50.000" class="form-input" @input="handlePriceInput" />
                </div>
                <div class="form-group">
                  <label class="letras">Cantidad inicial</label>
                  <input v-model.number="newProduct.quantity" type="number" min="1" placeholder="10" class="form-input" />
                </div>
                <button @click="saveProduct" class="btn-primary-full pink-btn">
                  {{ editingProduct ? 'Guardar cambios' : 'Agregar producto' }}
                </button>
              </div>
            </div>
          </Transition>

          <!-- Confirmar eliminación -->
          <Transition name="pop">
            <div v-if="showDeleteConfirm" class="modal-overlay-inner" @click.self="showDeleteConfirm = false">
              <div class="modal-content confirm-modal">
                <h3>¿Estás seguro?</h3>
                <p>¿Deseas eliminar <strong>{{ productToDelete?.name }}</strong>?</p>
                <div class="confirm-buttons">
                  <button @click="showDeleteConfirm = false" class="btn-secondary">Cancelar</button>
                  <button @click="deleteProduct" class="btn-delete">Eliminar</button>
                </div>
              </div>
            </div>
          </Transition>
        </div>

        <!-- ==================== VISTA: RESUMEN ==================== -->
        <div v-else-if="currentView === 'summary'" key="summary" class="view summary-view">
          <button @click="goBackToOptions" class="btn-back">← Volver a opciones</button>
          <h2 class="title-question small">Resumen del movimiento</h2>
          <p class="subtitle">Confirma los cambios de stock y adjunta la factura si es necesario.</p>

          <div class="stats-row compact">
            <div class="stat">
              <span class="stat-num pink">+{{ totalUnitsAdded }}</span>
              <span class="stat-label">Unidades</span>
            </div>
            <div class="stat">
              <span class="stat-num">{{ Object.keys(stockMovements).length }}</span>
              <span class="stat-label">Aumentos</span>
            </div>
            <div class="stat">
              <span class="stat-num">{{ newProducts.length }}</span>
              <span class="stat-label">Nuevos</span>
            </div>
          </div>

          <div class="summary-content">
            <div v-if="Object.keys(stockMovements).length > 0" class="movement-section">
              <h3>Aumento de stock existente</h3>
              <div class="movement-list">
                <div v-for="(move, id) in stockMovements" :key="id" class="movement-item">
                  <div class="item-visuals">
                    <img :src="move.productImage" :alt="move.productName" class="product-thumb-sm" />
                    <span class="item-name">{{ move.productName }}</span>
                  </div>
                  <span class="item-detail">
                    Antes: <strong>{{ move.initialQuantity }}</strong> |
                    Aumento: <strong class="added-qty">+{{ move.addedQuantity }}</strong> |
                    Nuevo total: <strong>{{ move.finalQuantity }}</strong>
                  </span>
                </div>
              </div>
            </div>
            <div v-else class="empty-state">
              <p>No se registraron aumentos de stock existente.</p>
            </div>

            <div v-if="newProducts.length > 0" class="movement-section">
              <h3>Productos nuevos agregados</h3>
              <div class="movement-list">
                <div v-for="product in newProducts" :key="product.id" class="movement-item new-product-item">
                  <div class="item-visuals">
                    <img :src="product.image || 'https://via.placeholder.com/36'" :alt="product.name" class="product-thumb-sm" />
                    <span class="item-name">{{ product.name }}</span>
                  </div>
                  <span class="item-detail">
                    Precio: {{ formatPrice(product.price) }} | Cantidad inicial: <strong>{{ product.quantity }}</strong>
                  </span>
                </div>
              </div>
            </div>
            <div v-else class="empty-state">
              <p>No se agregaron productos nuevos.</p>
            </div>
          </div>

          <div class="invoice-section">
            <label class="file-upload">
              <input type="file" @change="handleFileUpload" accept="image/*,application/pdf" hidden />
              <span class="upload-icon">📎</span>
              <span v-if="!invoiceFile">Adjuntar factura (opcional)</span>
              <span v-else class="file-name">Factura cargada: {{ invoiceFile.name }}</span>
            </label>
          </div>

          <button @click="finishInventory" class="btn-primary-full pink-btn" :disabled="!hasMovements">
            Confirmar y finalizar operación
          </button>
          <p v-if="!hasMovements" class="warning-text">No hay movimientos registrados para finalizar.</p>
        </div>
      </Transition>

      <!-- MODALES DE CONFIRMACIÓN Y ÉXITO -->
      <Transition name="pop">
        <div v-if="showExitConfirm" class="modal-overlay-inner exit-confirm-overlay" @click.self="showExitConfirm = false">
          <div class="modal-content confirm-modal">
            <h3>🚨 ¿Seguro que quieres salir?</h3>
            <p>Hay <strong>movimientos de inventario sin finalizar</strong>. Si sales ahora, <strong>perderás todos los cambios</strong>.</p>
            <div class="confirm-buttons">
              <button @click="showExitConfirm = false" class="btn-secondary">Cancelar y permanecer</button>
              <button @click="confirmExit" class="btn-delete">Sí, descartar y salir</button>
            </div>
          </div>
        </div>
      </Transition>

      <Transition name="pop">
        <div v-if="showFinishConfirm" class="modal-overlay-inner finish-confirm-overlay" @click.self="showFinishConfirm = false">
          <div class="modal-content confirm-modal">
            <h3>✅ ¿Seguro que quieres finalizar?</h3>
            <p>Los cambios se aplicarán <strong>permanentemente</strong>.</p>
            <div class="confirm-buttons">
              <button @click="showFinishConfirm = false" class="btn-secondary">Revisar de nuevo</button>
              <button @click="confirmFinish" class="btn-success-finish">Confirmar y aplicar</button>
            </div>
          </div>
        </div>
      </Transition>

      <Transition name="pop">
        <div v-if="showSuccessMessage" class="success-overlay" @click="handleSuccessClick">
          <div class="success-modal" @click.stop>
            <div class="success-icon-wrap">
              <span class="ring ring-1"></span>
              <span class="ring ring-2"></span>
              <div class="success-icon">✓</div>
            </div>
            <h2>{{ successTitle }}</h2>
            <p>El inventario se ha actualizado correctamente.</p>
            <button @click.stop="handleSuccessClick" class="btn-success">Aceptar y volver</button>
          </div>
        </div>
      </Transition>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useAdminStore } from '@/stores/admin'
import { API_BASE_URL } from '../config/api'

const emit = defineEmits(['navigate-out'])
const adminStore = useAdminStore()
const productTouched = ref({}) // Rastrea productos tocados
const cargando = ref(true)
const currentView = ref('options')
const currentProductIndex = ref(0)
const productQuantities = ref({})
const stockMovements = ref({})
const initialProductsState = ref([])
const showAddForm = ref(false)
const invoiceFile = ref(null)
const showSuccessMessage = ref(false)
const successTitle = ref('')
const editingProduct = ref(null)
const showDeleteConfirm = ref(false)
const productToDelete = ref(null)
const formattedPrice = ref('')
const showExitConfirm = ref(false)
const showFinishConfirm = ref(false)
const searchTerm = ref('')

const products = ref([])
const newProducts = ref([])

const newProduct = ref({
  image: '',
  imageFile: null,
  name: '',
  price: '',
  quantity: 0
})

// ==================== ESTADO "AUMENTAR UN PRODUCTO" ====================
const selectedSingleProduct = ref(null)
const singleQuantity = ref(null)

// ==================== COMPUTADAS ====================
const currentProduct = computed(() => products.value[currentProductIndex.value] || null)
const isLastProduct = computed(() => currentProductIndex.value >= products.value.length - 1)
const hasMovements = computed(
  () => Object.keys(stockMovements.value).length > 0 || newProducts.value.length > 0
)

const canProceedToNext = computed(() => {
  const product = currentProduct.value
  if (!product) return false
  return productTouched.value[product.id] === true
})

const progressPercent = computed(() => {
  if (products.value.length === 0) return 0
  return Math.round(((currentProductIndex.value + 1) / products.value.length) * 100)
})

const totalUnitsAdded = computed(() => {
  const fromStock = Object.values(stockMovements.value).reduce((acc, m) => acc + m.addedQuantity, 0)
  const fromNew = newProducts.value.reduce((acc, p) => acc + (Number(p.quantity) || 0), 0)
  return fromStock + fromNew
})

const filteredProducts = computed(() => {
  const term = searchTerm.value.trim().toLowerCase()
  if (!term) return products.value
  return products.value.filter(p => (p.name || '').toLowerCase().includes(term))
})

// Cantidad del producto actual (lectura/escritura segura para v-model)
const currentQty = computed({
  get() {
    const id = currentProduct.value?.id
    return id === undefined ? 0 : productQuantities.value[id] ?? 0
  },
  set(val) {
    const id = currentProduct.value?.id
    if (id === undefined) return
    const num = Math.max(0, Number(val) || 0)
    productQuantities.value[id] = num
    markProductTouched(id)
  }
})

// ==================== HELPERS DE UI ====================
function markProductTouched(productId) {
  productTouched.value[productId] = true
}

function adjustCurrent(delta) {
  currentQty.value = currentQty.value + delta
}

function setZeroCurrent() {
  currentQty.value = 0
}

function adjustSingle(delta) {
  singleQuantity.value = Math.max(0, (Number(singleQuantity.value) || 0) + delta)
}

// ==================== CARGA DE PRODUCTOS ====================
async function cargarProductos() {
  console.log('🔄 Cargando productos para bar_id:', adminStore.bar_id)
  cargando.value = true

  if (!adminStore.bar_id) {
    console.error('❌ No hay bar_id en el store')
    alert('Error: No se detectó el bar. Por favor inicia sesión de nuevo.')
    cargando.value = false
    return
  }

  try {
    const res = await fetch(`${API_BASE_URL}/productos_por_bar/${adminStore.bar_id}`)
    console.log('📡 Respuesta del servidor → status:', res.status)

    if (!res.ok) throw new Error(`Error ${res.status}`)

    const data = await res.json()
    console.log('✅ Productos recibidos:', data.length, 'productos')

    // Mapear los campos del servidor a los que espera el componente
    products.value = data.map(p => ({
      id: p.id,
      name: p.nombre,
      image: p.imagen,
      quantity: p.cantidad,
      price: p.precio,
      bar_id: p.bar_id
    }))
  } catch (err) {
    console.error('💥 Falló la carga de productos:', err)
    alert('No se pudieron cargar los productos')
    products.value = []
  } finally {
    cargando.value = false
    console.log('🏁 Carga finalizada → products.length:', products.value.length)
  }
}

onMounted(async () => {
  console.log('🚀 Componente montado - iniciando carga de productos')
  await cargarProductos()
  startInventory()
})

// ==================== LÓGICA DE INVENTARIO ====================
function getInitialQuantity(productId) {
  const original = initialProductsState.value.find(p => p.id === productId)
  return original ? original.quantity : 0
}

function startInventory() {
  initialProductsState.value = products.value.map(p => ({ ...p }))
  products.value.forEach(p => {
    productQuantities.value[p.id] = stockMovements.value[p.id]?.addedQuantity || 0
    productTouched.value[p.id] = false
  })
}

function viewStockManagement() {
  if (products.value.length === 0) {
    alert('No hay productos registrados en este bar')
    return
  }
  startInventory()
  currentView.value = 'managing'
  currentProductIndex.value = 0
}

function goToNext() {
  const product = currentProduct.value
  if (!product) return

  const qty = Math.max(0, productQuantities.value[product.id] || 0)

  if (qty > 0) {
    stockMovements.value[product.id] = {
      id: product.id,
      productName: product.name,
      productImage: product.image,
      initialQuantity: getInitialQuantity(product.id),
      addedQuantity: qty,
      finalQuantity: getInitialQuantity(product.id) + qty
    }
  } else {
    delete stockMovements.value[product.id]
  }

  if (isLastProduct.value) {
    currentView.value = 'options'
  } else {
    currentProductIndex.value++
  }
}

function goToPrevious() {
  if (currentProductIndex.value > 0) currentProductIndex.value--
}

function goBackToOptions() {
  selectedSingleProduct.value = null
  singleQuantity.value = null
  searchTerm.value = ''
  currentView.value = 'options'
}

function finishInventory() {
  if (!hasMovements.value) return
  showFinishConfirm.value = true
}

async function confirmFinish() {
  showFinishConfirm.value = false
  const formData = new FormData()
  formData.append('bar_id', adminStore.bar_id)
  formData.append('tipo_usuario', 'administrador')
  formData.append('usuario_id', adminStore.id)

  // Aumentos de stock
  if (Object.keys(stockMovements.value).length > 0) {
    formData.append(
      'aumentos',
      JSON.stringify(
        Object.values(stockMovements.value).map(m => ({
          producto_id: m.id,
          cantidad: m.addedQuantity
        }))
      )
    )
  }

  // Productos nuevos (sin la imagen base64 en el JSON)
  if (newProducts.value.length > 0) {
    const productosData = newProducts.value.map((p, index) => ({
      nombre: p.name,
      precio: p.price,
      cantidad: p.quantity,
      index: index
    }))
    formData.append('nuevos', JSON.stringify(productosData))

    // Cada imagen como archivo separado
    newProducts.value.forEach((p, i) => {
      if (p.imageFile) {
        formData.append(`imagen_${i}`, p.imageFile)
      } else if (p.image && p.image.startsWith('data:image')) {
        const blob = dataURLtoBlob(p.image)
        formData.append(`imagen_${i}`, blob, `producto_${i}.jpg`)
      }
    })
  }

  // Factura
  if (invoiceFile.value) formData.append('factura', invoiceFile.value)

  try {
    const res = await fetch(`${API_BASE_URL}/inventario/guardar-con-factura`, {
      method: 'POST',
      body: formData
    })
    if (!res.ok) throw new Error(await res.text())

    successTitle.value = '¡Inventario actualizado con éxito!'
    showSuccessMessage.value = true

    // Actualizar stock local
    Object.values(stockMovements.value).forEach(m => {
      const p = products.value.find(x => x.id === m.id)
      if (p) p.quantity = m.finalQuantity
    })
    newProducts.value.forEach(np => {
      products.value.push({ ...np, id: Date.now() + Math.random() })
    })
  } catch (err) {
    console.error('Error guardando inventario:', err)
    alert('Error al guardar: ' + err.message)
  }
}

// Convertir data URL a Blob
function dataURLtoBlob(dataURL) {
  const arr = dataURL.split(',')
  const mime = arr[0].match(/:(.*?);/)[1]
  const bstr = atob(arr[1])
  let n = bstr.length
  const u8arr = new Uint8Array(n)
  while (n--) {
    u8arr[n] = bstr.charCodeAt(n)
  }
  return new Blob([u8arr], { type: mime })
}

// ==================== FUNCIONES RESTANTES ====================
function handleSuccessClick() {
  showSuccessMessage.value = false
  resetInventory()
  emit('navigate-out', 'go-back')
}

function cancelAndExit() {
  hasMovements.value ? (showExitConfirm.value = true) : emit('navigate-out', 'go-back')
}

function confirmExit() {
  showExitConfirm.value = false
  resetInventory()
  emit('navigate-out', 'go-back')
}

function resetInventory() {
  currentView.value = 'options'
  currentProductIndex.value = 0
  productQuantities.value = {}
  stockMovements.value = {}
  initialProductsState.value = []
  showAddForm.value = false
  invoiceFile.value = null
  showSuccessMessage.value = false
  newProducts.value = []
  editingProduct.value = null
  showDeleteConfirm.value = false
  productToDelete.value = null
  formattedPrice.value = ''
  showExitConfirm.value = false
  showFinishConfirm.value = false
  selectedSingleProduct.value = null
  singleQuantity.value = null
  searchTerm.value = ''
}

function formatPrice(price) {
  return `$${Number(price || 0).toString().replace(/\B(?=(\d{3})+(?!\d))/g, '.')} COP`
}

function handlePriceInput(e) {
  let value = e.target.value.replace(/\D/g, '')
  formattedPrice.value = value ? value.replace(/\B(?=(\d{3})+(?!\d))/g, '.') : ''
  newProduct.value.price = value ? parseInt(value) : ''
}

function handleProductImageUpload(e) {
  const file = e.target.files[0]
  if (file) {
    newProduct.value.imageFile = file
    const reader = new FileReader()
    reader.onload = ev => (newProduct.value.image = ev.target.result)
    reader.readAsDataURL(file)
  }
}

function handleFileUpload(e) {
  const file = e.target.files[0]
  if (file) invoiceFile.value = file
}

function closeAddForm() {
  showAddForm.value = false
  editingProduct.value = null
  formattedPrice.value = ''
  newProduct.value = { image: '', imageFile: null, name: '', price: '', quantity: 0 }
}

function saveProduct() {
  if (!newProduct.value.name || !newProduct.value.price || newProduct.value.quantity < 1) {
    alert('Completa todos los campos')
    return
  }
  const img = newProduct.value.image || 'https://via.placeholder.com/60'

  if (editingProduct.value) {
    const idx = newProducts.value.findIndex(p => p.id === editingProduct.value.id)
    if (idx > -1) {
      newProducts.value[idx] = {
        ...editingProduct.value,
        name: newProduct.value.name,
        price: newProduct.value.price,
        quantity: newProduct.value.quantity,
        image: img,
        imageFile: newProduct.value.imageFile
      }
    }
  } else {
    newProducts.value.push({
      id: Date.now(),
      name: newProduct.value.name,
      price: newProduct.value.price,
      quantity: newProduct.value.quantity,
      image: img,
      imageFile: newProduct.value.imageFile
    })
  }
  closeAddForm()
}

function editProduct(product) {
  editingProduct.value = product
  newProduct.value = {
    image: product.image,
    imageFile: null,
    name: product.name,
    price: product.price,
    quantity: product.quantity
  }
  formattedPrice.value = product.price.toString().replace(/\B(?=(\d{3})+(?!\d))/g, '.')
  showAddForm.value = true
}

function confirmDelete(product) {
  productToDelete.value = product
  showDeleteConfirm.value = true
}

function deleteProduct() {
  newProducts.value = newProducts.value.filter(p => p.id !== productToDelete.value.id)
  showDeleteConfirm.value = false
  productToDelete.value = null
}

// ==================== AUMENTAR UN PRODUCTO ====================
function selectSingleProduct(product) {
  selectedSingleProduct.value = product
  singleQuantity.value = null
}

function finalizarEntradaUnProducto() {
  if (!selectedSingleProduct.value || !singleQuantity.value || singleQuantity.value <= 0) return

  const product = selectedSingleProduct.value
  const qty = singleQuantity.value

  // Agregar al movimiento (igual que el flujo normal)
  stockMovements.value[product.id] = {
    id: product.id,
    productName: product.name,
    productImage: product.image,
    initialQuantity: getInitialQuantity(product.id),
    addedQuantity: qty,
    finalQuantity: getInitialQuantity(product.id) + qty
  }

  // Limpiar y ir al resumen
  selectedSingleProduct.value = null
  singleQuantity.value = null
  searchTerm.value = ''
  currentView.value = 'summary'
}
</script>

<style scoped>
/* ============================================
   TOKENS DE COLOR: negro · rosado · blanco · gris
   ============================================ */
.inv-overlay {
  --black: #070707;
  --gray-950: #0f0f10;
  --gray-900: #161618;
  --gray-800: #1f1f22;
  --gray-700: #2b2b30;
  --gray-600: #3a3a41;
  --gray-400: #8e8e98;
  --gray-300: #b4b4bd;
  --white: #ffffff;
  --pink: #ff3d9a;
  --pink-light: #ff7ac0;
  --pink-deep: #d1167a;
  --pink-glow: rgba(255, 61, 154, 0.45);
  --danger: #ff4d5e;
  --ok: #3ddc97;

  --radius-lg: 24px;
  --radius-md: 16px;
  --radius-sm: 12px;
  --ease: cubic-bezier(0.22, 1, 0.36, 1);

  position: fixed;
  inset: 0;
  z-index: 1000;
  display: flex;
  justify-content: center;
  align-items: center;
  padding: clamp(8px, 2vw, 20px);
  background:
    radial-gradient(900px 500px at 15% 10%, rgba(255, 61, 154, 0.18), transparent 60%),
    radial-gradient(800px 500px at 90% 95%, rgba(255, 255, 255, 0.06), transparent 60%),
    rgba(0, 0, 0, 0.88);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  font-family: 'Segoe UI', system-ui, -apple-system, 'Helvetica Neue', sans-serif;
  color: var(--white);
}

.inv-overlay *,
.inv-overlay *::before,
.inv-overlay *::after {
  box-sizing: border-box;
}

.inv-overlay button {
  font-family: inherit;
}

/* ============================================
   MODAL PRINCIPAL
   ============================================ */
.inv-modal {
  position: relative;
  width: 100%;
  max-width: 860px;
  max-height: 100%;
  max-height: calc(100dvh - clamp(16px, 4vw, 40px));
  overflow-y: auto;
  overflow-x: hidden;
  padding: clamp(18px, 4vw, 36px);
  border-radius: var(--radius-lg);
  background: linear-gradient(160deg, var(--gray-900) 0%, var(--black) 100%);
  border: 1px solid var(--gray-700);
  box-shadow:
    0 30px 80px rgba(0, 0, 0, 0.8),
    0 0 0 1px rgba(255, 61, 154, 0.08),
    inset 0 1px 0 rgba(255, 255, 255, 0.05);
  animation: modalIn 0.55s var(--ease);
  scrollbar-width: thin;
  scrollbar-color: var(--pink) transparent;
}

@keyframes modalIn {
  from { opacity: 0; transform: translateY(24px) scale(0.96); }
  to { opacity: 1; transform: translateY(0) scale(1); }
}

.inv-modal::-webkit-scrollbar { width: 8px; }
.inv-modal::-webkit-scrollbar-track { background: transparent; }
.inv-modal::-webkit-scrollbar-thumb { background: var(--pink); border-radius: 10px; }

/* Luces flotantes de fondo */
.glow {
  position: absolute;
  border-radius: 50%;
  filter: blur(70px);
  pointer-events: none;
  opacity: 0.5;
  z-index: 0;
}
.glow-a {
  width: 260px; height: 260px;
  top: -90px; left: -80px;
  background: var(--pink);
  animation: float 9s ease-in-out infinite;
}
.glow-b {
  width: 220px; height: 220px;
  bottom: -90px; right: -70px;
  background: var(--gray-400);
  opacity: 0.18;
  animation: float 11s ease-in-out infinite reverse;
}
@keyframes float {
  0%, 100% { transform: translate(0, 0); }
  50% { transform: translate(24px, 18px); }
}

/* ============================================
   BARRA SUPERIOR
   ============================================ */
.topbar {
  position: relative;
  z-index: 5;
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: clamp(14px, 3vw, 24px);
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  font-weight: 800;
  font-size: clamp(15px, 3.5vw, 18px);
  letter-spacing: 0.3px;
}

.brand-dot {
  width: 12px; height: 12px;
  border-radius: 50%;
  background: var(--pink);
  box-shadow: 0 0 0 0 var(--pink-glow);
  animation: pulseDot 2s infinite;
}
@keyframes pulseDot {
  0% { box-shadow: 0 0 0 0 var(--pink-glow); }
  70% { box-shadow: 0 0 0 12px rgba(255, 61, 154, 0); }
  100% { box-shadow: 0 0 0 0 rgba(255, 61, 154, 0); }
}

.btn-cancel-exit {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 9px 16px;
  border-radius: 50px;
  border: 1px solid var(--gray-600);
  background: var(--gray-800);
  color: var(--white);
  font-weight: 700;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.3s var(--ease);
}
.btn-cancel-exit .x { transition: transform 0.35s var(--ease); display: inline-block; }
.btn-cancel-exit:hover {
  background: var(--danger);
  border-color: var(--danger);
  box-shadow: 0 8px 24px rgba(255, 77, 94, 0.4);
  transform: translateY(-2px);
}
.btn-cancel-exit:hover .x { transform: rotate(90deg); }
.btn-cancel-exit:active { transform: scale(0.96); }

/* ============================================
   LOADER
   ============================================ */
.global-loader {
  position: absolute;
  inset: 0;
  z-index: 50;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  background: rgba(7, 7, 7, 0.92);
  backdrop-filter: blur(4px);
  font-weight: 600;
  color: var(--gray-300);
  text-align: center;
  padding: 20px;
}
.spinner {
  width: 54px; height: 54px;
  border-radius: 50%;
  border: 4px solid var(--gray-700);
  border-top-color: var(--pink);
  border-right-color: var(--pink-light);
  animation: spin 0.9s linear infinite;
  box-shadow: 0 0 24px var(--pink-glow);
}
@keyframes spin { to { transform: rotate(360deg); } }

/* ============================================
   VISTAS (base) + transiciones
   ============================================ */
.view {
  position: relative;
  z-index: 2;
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 100%;
  text-align: center;
  gap: clamp(12px, 2.5vw, 18px);
}

.view-enter-active,
.view-leave-active { transition: all 0.28s var(--ease); }
.view-enter-from { opacity: 0; transform: translateX(24px); }
.view-leave-to { opacity: 0; transform: translateX(-24px); }

.fade-enter-active, .fade-leave-active { transition: opacity 0.3s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

.title-question {
  font-size: clamp(22px, 5.5vw, 36px);
  font-weight: 800;
  line-height: 1.15;
  letter-spacing: -0.5px;
  margin: 0;
  background: linear-gradient(90deg, var(--white) 30%, var(--pink-light) 100%);
  -webkit-background-clip: text;
  background-clip: text;
  -webkit-text-fill-color: transparent;
}
.title-question.small { font-size: clamp(20px, 4.5vw, 28px); }

.subtitle {
  margin: 0;
  color: var(--gray-400);
  font-size: clamp(13px, 3vw, 15px);
  font-weight: 500;
  max-width: 46ch;
}

.mt-15 { margin-top: 16px; }
.full-center { text-align: center; margin-top: 30px; }

/* ============================================
   ESTADÍSTICAS
   ============================================ */
.stats-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: clamp(8px, 2vw, 14px);
  width: 100%;
  max-width: 560px;
}
.stat {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: clamp(10px, 2.5vw, 16px) 8px;
  background: var(--gray-800);
  border: 1px solid var(--gray-700);
  border-radius: var(--radius-md);
  transition: transform 0.3s var(--ease), border-color 0.3s ease;
}
.stat:hover { transform: translateY(-3px); border-color: var(--pink); }
.stat-num {
  font-size: clamp(20px, 5vw, 28px);
  font-weight: 900;
  line-height: 1.1;
  font-variant-numeric: tabular-nums;
}
.stat-num.pink { color: var(--pink); }
.stat-label {
  font-size: clamp(11px, 2.6vw, 13px);
  color: var(--gray-400);
  font-weight: 600;
}
.stats-row.compact .stat { padding: 10px 8px; }

/* ============================================
   BOTONES DE OPCIÓN (tarjetas)
   ============================================ */
.options-buttons {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(210px, 100%), 1fr));
  gap: clamp(10px, 2vw, 16px);
  width: 100%;
  max-width: 720px;
}

.btn-option {
  position: relative;
  overflow: hidden;
  isolation: isolate;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  min-height: clamp(110px, 20vw, 150px);
  padding: clamp(16px, 3vw, 26px) 16px;
  border-radius: var(--radius-md);
  border: 1.5px solid var(--gray-600);
  background: var(--gray-800);
  color: var(--white);
  cursor: pointer;
  text-align: center;
  transition: transform 0.35s var(--ease), box-shadow 0.35s var(--ease), border-color 0.3s ease, background 0.3s ease;
}

/* Brillo que cruza la tarjeta */
.btn-option::before {
  content: '';
  position: absolute;
  top: 0; left: -80%;
  width: 60%; height: 100%;
  background: linear-gradient(110deg, transparent, rgba(255, 255, 255, 0.18), transparent);
  transform: skewX(-20deg);
  transition: left 0.7s var(--ease);
  z-index: -1;
}
.btn-option:hover::before { left: 130%; }

.btn-option .icon {
  font-size: clamp(28px, 7vw, 38px);
  transition: transform 0.4s var(--ease);
  filter: drop-shadow(0 4px 10px rgba(0, 0, 0, 0.5));
}
.btn-option:hover .icon { transform: scale(1.18) rotate(-6deg); }

.opt-title { font-weight: 800; font-size: clamp(14px, 3.2vw, 16px); }
.opt-desc { font-size: clamp(11px, 2.6vw, 13px); color: var(--gray-300); font-weight: 500; }

.btn-option:hover { transform: translateY(-6px); }
.btn-option:active { transform: translateY(-2px) scale(0.98); }

.pink-option {
  background: linear-gradient(145deg, var(--pink-deep), var(--pink));
  border-color: var(--pink-light);
}
.pink-option .opt-desc { color: rgba(255, 255, 255, 0.85); }
.pink-option:hover { box-shadow: 0 16px 40px var(--pink-glow); }

.white-option {
  background: var(--white);
  border-color: var(--white);
  color: var(--black);
}
.white-option .opt-desc { color: #555; }
.white-option:hover { box-shadow: 0 16px 40px rgba(255, 255, 255, 0.25); }

.gray-option {
  background: linear-gradient(145deg, var(--gray-700), var(--gray-800));
}
.gray-option:hover { border-color: var(--pink); box-shadow: 0 16px 40px rgba(255, 61, 154, 0.25); }

.black-option {
  background: var(--black);
  border-color: var(--pink);
}
.black-option:hover { background: var(--gray-950); box-shadow: 0 0 0 3px rgba(255, 61, 154, 0.25), 0 16px 40px var(--pink-glow); }

/* ============================================
   RESUMEN DE PENDIENTES (opciones)
   ============================================ */
.stock-history-summary {
  width: 100%;
  max-width: 720px;
  padding: clamp(14px, 3vw, 22px);
  text-align: left;
  background: var(--gray-900);
  border: 1px solid var(--gray-700);
  border-radius: var(--radius-md);
}
.stock-history-summary h3 {
  margin: 0 0 14px;
  padding-bottom: 10px;
  font-size: clamp(16px, 3.8vw, 19px);
  font-weight: 800;
  border-bottom: 2px solid var(--pink);
}
.stock-history-summary h4 {
  margin: 12px 0 8px;
  font-size: clamp(13px, 3vw, 15px);
  color: var(--pink-light);
  font-weight: 700;
}

.history-scroll-area {
  max-height: 220px;
  overflow-y: auto;
  padding-right: 6px;
  scrollbar-width: thin;
  scrollbar-color: var(--pink) transparent;
}

.history-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  padding: 10px 8px;
  border-bottom: 1px solid var(--gray-700);
  font-size: clamp(13px, 2.8vw, 15px);
  border-radius: 8px;
  transition: background 0.2s ease;
}
.history-item:hover { background: rgba(255, 61, 154, 0.08); }
.history-item:last-child { border-bottom: none; }

.item-visuals {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 2;
  min-width: 0;
}
.product-thumb-sm {
  width: 36px; height: 36px;
  border-radius: 10px;
  object-fit: cover;
  flex-shrink: 0;
  border: 2px solid var(--gray-600);
  background: var(--gray-700);
}
.history-name {
  font-weight: 700;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.history-qty-added {
  color: var(--pink);
  font-weight: 800;
  padding: 0 6px;
}
.history-details { color: var(--gray-400); font-size: clamp(11px, 2.6vw, 13px); }
.new-item .history-qty-added { color: var(--ok); }

/* ============================================
   BOTONES GENERALES
   ============================================ */
.btn-back {
  align-self: flex-start;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 9px 18px;
  border-radius: 50px;
  border: 1px solid var(--gray-600);
  background: var(--gray-800);
  color: var(--white);
  font-size: clamp(13px, 3vw, 14px);
  font-weight: 700;
  cursor: pointer;
  transition: all 0.3s var(--ease);
}
.btn-back:hover {
  color: var(--pink-light);
  border-color: var(--pink);
  transform: translateX(-4px);
}

.btn-primary,
.btn-secondary {
  position: relative;
  overflow: hidden;
  flex: 1;
  min-width: 130px;
  max-width: 240px;
  padding: clamp(12px, 3vw, 15px) clamp(20px, 4vw, 30px);
  font-size: clamp(14px, 3.2vw, 16px);
  font-weight: 800;
  border-radius: 50px;
  cursor: pointer;
  transition: all 0.3s var(--ease);
}

.btn-primary {
  background: var(--white);
  color: var(--black);
  border: none;
  box-shadow: 0 6px 20px rgba(255, 255, 255, 0.12);
}
.btn-primary:hover { transform: translateY(-3px); box-shadow: 0 10px 28px rgba(255, 255, 255, 0.25); }

.btn-secondary {
  background: transparent;
  color: var(--white);
  border: 1.5px solid var(--gray-600);
}
.btn-secondary:hover {
  border-color: var(--pink);
  color: var(--pink-light);
  transform: translateY(-2px);
}

/* Botón rosado con brillo animado */
.pink-btn {
  background: linear-gradient(135deg, var(--pink-deep), var(--pink)) !important;
  color: var(--white) !important;
  border: none !important;
  box-shadow: 0 8px 26px var(--pink-glow);
}
.pink-btn::after {
  content: '';
  position: absolute;
  top: 0; left: -75%;
  width: 50%; height: 100%;
  background: linear-gradient(110deg, transparent, rgba(255, 255, 255, 0.4), transparent);
  transform: skewX(-20deg);
  animation: shimmer 3.2s ease-in-out infinite;
  pointer-events: none;
}
@keyframes shimmer {
  0%, 55% { left: -75%; }
  100% { left: 140%; }
}
.pink-btn:hover { transform: translateY(-3px); box-shadow: 0 14px 34px var(--pink-glow); }
.pink-btn:active { transform: scale(0.97); }

.btn-primary-full,
.btn-add-main {
  position: relative;
  overflow: hidden;
  width: 100%;
  padding: clamp(14px, 3.5vw, 17px);
  border: none;
  border-radius: 50px;
  font-size: clamp(15px, 3.5vw, 17px);
  font-weight: 800;
  cursor: pointer;
  transition: all 0.3s var(--ease);
}
.btn-add-main { max-width: 520px; }

button:disabled {
  opacity: 0.35;
  cursor: not-allowed;
  pointer-events: none;
  filter: grayscale(0.6);
}
.pink-btn:disabled::after { display: none; }

/* ============================================
   STEPPER / CANTIDAD
   ============================================ */
.input-group { width: 100%; margin-bottom: 6px; }
.input-group label {
  display: block;
  margin-bottom: 10px;
  font-weight: 700;
  font-size: clamp(13px, 3vw, 15px);
  color: var(--gray-300);
}

.stepper {
  display: flex;
  align-items: stretch;
  gap: 8px;
  width: 100%;
}
.step-btn {
  flex: 0 0 clamp(46px, 12vw, 56px);
  border-radius: var(--radius-sm);
  border: 1.5px solid var(--gray-600);
  background: var(--gray-800);
  color: var(--white);
  font-size: 26px;
  font-weight: 800;
  line-height: 1;
  cursor: pointer;
  transition: all 0.25s var(--ease);
}
.step-btn:hover { background: var(--pink); border-color: var(--pink); transform: scale(1.06); }
.step-btn:active { transform: scale(0.92); }

.quantity-input {
  flex: 1;
  min-width: 0;
  padding: 14px 12px;
  text-align: center;
  font-size: clamp(20px, 5vw, 26px);
  font-weight: 800;
  font-variant-numeric: tabular-nums;
  color: var(--white);
  background: var(--black);
  border: 1.5px solid var(--gray-600);
  border-radius: var(--radius-sm);
  transition: all 0.3s ease;
}
.quantity-input:focus {
  outline: none;
  border-color: var(--pink);
  box-shadow: 0 0 0 4px rgba(255, 61, 154, 0.2);
}
.quantity-input::-webkit-outer-spin-button,
.quantity-input::-webkit-inner-spin-button { -webkit-appearance: none; margin: 0; }
.quantity-input { -moz-appearance: textfield; appearance: textfield; }

.quick-chips {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
  margin-top: 12px;
}
.chip {
  padding: 7px 16px;
  border-radius: 50px;
  border: 1px solid var(--gray-600);
  background: var(--gray-900);
  color: var(--gray-300);
  font-size: 13px;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.25s var(--ease);
}
.chip:hover {
  color: var(--white);
  background: var(--pink);
  border-color: var(--pink);
  transform: translateY(-2px);
}
.chip:active { transform: scale(0.94); }
.chip-zero { border-style: dashed; }

.total-stock {
  margin: 14px 0 0;
  color: var(--gray-300);
  font-size: clamp(14px, 3.4vw, 16px);
}
.highlight {
  color: var(--pink);
  font-size: clamp(20px, 5vw, 26px);
  font-weight: 900;
}

/* ============================================
   VISTA: UN PRODUCTO
   ============================================ */
.search-box {
  position: relative;
  width: 100%;
  max-width: 560px;
}
.search-icon {
  position: absolute;
  left: 16px; top: 50%;
  transform: translateY(-50%);
  font-size: 15px;
  pointer-events: none;
}
.search-input {
  width: 100%;
  padding: 13px 44px 13px 44px;
  font-size: 16px;
  color: var(--white);
  background: var(--gray-800);
  border: 1.5px solid var(--gray-600);
  border-radius: 50px;
  transition: all 0.3s ease;
}
.search-input:focus {
  outline: none;
  border-color: var(--pink);
  box-shadow: 0 0 0 4px rgba(255, 61, 154, 0.18);
}
.search-clear {
  position: absolute;
  right: 10px; top: 50%;
  transform: translateY(-50%);
  width: 28px; height: 28px;
  border-radius: 50%;
  border: none;
  background: var(--gray-600);
  color: var(--white);
  cursor: pointer;
  font-size: 12px;
}
.search-clear:hover { background: var(--pink); }

.products-list-single {
  display: flex;
  flex-direction: column;
  gap: 10px;
  width: 100%;
  max-width: 560px;
  max-height: min(420px, 52dvh);
  overflow-y: auto;
  padding: 2px 6px 2px 2px;
  scrollbar-width: thin;
  scrollbar-color: var(--pink) transparent;
}
.product-item-single {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 10px 14px 10px 10px;
  text-align: left;
  background: var(--gray-800);
  border: 1.5px solid var(--gray-700);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: all 0.3s var(--ease);
}
.product-item-single:hover {
  border-color: var(--pink);
  background: var(--gray-700);
  transform: translateX(6px);
  box-shadow: -4px 0 0 var(--pink);
}
.product-item-single:active { transform: scale(0.98); }
.product-info-single {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.product-info-single strong {
  font-size: clamp(14px, 3.2vw, 16px);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.product-info-single span { font-size: 13px; color: var(--gray-400); }
.chev { font-size: 26px; color: var(--pink); transition: transform 0.3s var(--ease); }
.product-item-single:hover .chev { transform: translateX(4px); }

.product-thumb {
  width: clamp(50px, 12vw, 64px);
  height: clamp(50px, 12vw, 64px);
  border-radius: 12px;
  object-fit: cover;
  flex-shrink: 0;
  border: 2px solid var(--gray-600);
  background: var(--gray-700);
}

.single-quantity-form {
  width: 100%;
  max-width: 460px;
  padding: clamp(16px, 4vw, 26px);
  background: var(--gray-900);
  border: 1px solid var(--gray-700);
  border-radius: var(--radius-lg);
  animation: popIn 0.4s var(--ease);
}
@keyframes popIn {
  from { opacity: 0; transform: scale(0.94); }
  to { opacity: 1; transform: scale(1); }
}
.selected-product { margin-bottom: 18px; }
.selected-product img {
  width: clamp(84px, 22vw, 110px);
  height: clamp(84px, 22vw, 110px);
  object-fit: cover;
  border-radius: 20px;
  border: 3px solid var(--pink);
  box-shadow: 0 8px 28px var(--pink-glow);
  margin-bottom: 12px;
}
.selected-product h3 { margin: 0 0 4px; font-size: clamp(18px, 4.5vw, 22px); }
.selected-product p { margin: 0; color: var(--gray-300); }
.selected-product strong { color: var(--white); }

.single-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  justify-content: center;
  margin-top: 18px;
}

/* ============================================
   VISTA: AUMENTAR STOCK (carrusel de productos)
   ============================================ */
.managing-view { gap: 14px; }

.product-card {
  width: 100%;
  max-width: 500px;
  padding: clamp(16px, 4vw, 28px);
  background: var(--gray-900);
  border: 1px solid var(--gray-700);
  border-radius: var(--radius-lg);
  box-shadow: 0 16px 50px rgba(0, 0, 0, 0.5);
}

.progress-track {
  width: 100%;
  height: 8px;
  border-radius: 10px;
  background: var(--gray-700);
  overflow: hidden;
}
.progress-fill {
  height: 100%;
  border-radius: 10px;
  background: linear-gradient(90deg, var(--pink-deep), var(--pink-light));
  box-shadow: 0 0 14px var(--pink-glow);
  transition: width 0.5s var(--ease);
}
.progress-indicator {
  margin: 8px 0 14px;
  font-size: clamp(12px, 2.8vw, 14px);
  font-weight: 700;
  color: var(--gray-400);
}

.swap-enter-active, .swap-leave-active { transition: all 0.25s var(--ease); }
.swap-enter-from { opacity: 0; transform: translateX(30px) scale(0.97); }
.swap-leave-to { opacity: 0; transform: translateX(-30px) scale(0.97); }

.product-image {
  position: relative;
  width: 100%;
  height: clamp(160px, 38vw, 230px);
  margin-bottom: 14px;
  border-radius: var(--radius-md);
  overflow: hidden;
  background: var(--gray-800);
  box-shadow: 0 8px 26px rgba(0, 0, 0, 0.5);
}
.product-image img {
  width: 100%; height: 100%;
  object-fit: cover;
  transition: transform 0.6s var(--ease);
}
.product-image:hover img { transform: scale(1.08); }
.product-image::after {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(to top, rgba(0, 0, 0, 0.55), transparent 55%);
  pointer-events: none;
}
.price-badge {
  position: absolute;
  z-index: 2;
  right: 12px; bottom: 12px;
  padding: 6px 14px;
  border-radius: 50px;
  background: var(--pink);
  color: var(--white);
  font-weight: 800;
  font-size: clamp(13px, 3vw, 15px);
  box-shadow: 0 4px 16px var(--pink-glow);
}

.product-name {
  margin: 0 0 16px;
  font-size: clamp(20px, 5vw, 26px);
  font-weight: 800;
  word-break: break-word;
}

.quantity-section {
  margin-bottom: 20px;
  padding: clamp(14px, 3.5vw, 20px);
  background: var(--black);
  border: 1px solid var(--gray-700);
  border-radius: var(--radius-md);
}
.current-stock {
  margin: 0 0 16px;
  font-size: clamp(13px, 3vw, 15px);
  color: var(--gray-300);
}
.current-stock strong { color: var(--white); font-size: clamp(17px, 4vw, 20px); }

.validation-warning {
  margin: 12px 0 0;
  padding: 10px 14px;
  text-align: left;
  font-size: clamp(12px, 2.8vw, 14px);
  font-weight: 700;
  color: var(--pink-light);
  background: rgba(255, 61, 154, 0.1);
  border-left: 4px solid var(--pink);
  border-radius: 8px;
  animation: pulseWarning 2s ease-in-out infinite;
}
@keyframes pulseWarning {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.65; }
}

.navigation-buttons {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 12px;
}

/* ============================================
   EMPTY STATES
   ============================================ */
.empty-state {
  width: 100%;
  max-width: 720px;
  padding: clamp(24px, 6vw, 40px) 20px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 14px;
  background: var(--gray-900);
  border: 2px dashed var(--gray-600);
  border-radius: var(--radius-md);
}
.empty-state p {
  margin: 0;
  color: var(--gray-400);
  font-size: clamp(14px, 3vw, 16px);
  font-weight: 600;
}

/* ============================================
   VISTA: NUEVOS PRODUCTOS
   ============================================ */
.adding-view,
.summary-view,
.single-view { max-width: 720px; margin-inline: auto; }

.products-list {
  width: 100%;
  max-height: min(320px, 45dvh);
  overflow-y: auto;
  padding: 12px;
  background: var(--gray-900);
  border: 1px solid var(--gray-700);
  border-radius: var(--radius-md);
  scrollbar-width: thin;
  scrollbar-color: var(--pink) transparent;
}
.product-item {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 14px;
  padding: 14px;
  margin-bottom: 10px;
  text-align: left;
  background: var(--gray-800);
  border: 1.5px solid var(--gray-700);
  border-radius: var(--radius-md);
  transition: all 0.3s var(--ease);
}
.product-item:last-child { margin-bottom: 0; }
.product-item:hover {
  border-color: var(--pink);
  transform: translateY(-2px);
  box-shadow: 0 10px 26px rgba(0, 0, 0, 0.45);
}
.product-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.product-item-name {
  font-weight: 800;
  font-size: clamp(14px, 3.2vw, 16px);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.product-item-price { color: var(--pink-light); font-weight: 700; font-size: clamp(13px, 3vw, 15px); }
.product-item-qty { color: var(--gray-300); font-size: clamp(12px, 2.8vw, 14px); }
.product-item-qty strong { color: var(--white); }

.product-actions { display: flex; gap: 8px; flex-shrink: 0; }
.btn-icon {
  width: 40px; height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 12px;
  border: 1.5px solid var(--gray-600);
  background: var(--gray-900);
  font-size: 17px;
  cursor: pointer;
  transition: all 0.25s var(--ease);
}
.btn-icon:hover { transform: scale(1.12) rotate(-4deg); border-color: var(--pink); background: var(--gray-700); }

/* ============================================
   MODALES INTERNOS
   ============================================ */
.modal-overlay-inner {
  position: fixed;
  inset: 0;
  z-index: 1010;
  display: flex;
  justify-content: center;
  align-items: center;
  padding: clamp(10px, 3vw, 20px);
  background: rgba(0, 0, 0, 0.75);
  backdrop-filter: blur(6px);
  -webkit-backdrop-filter: blur(6px);
}
.modal-content {
  position: relative;
  width: 100%;
  max-width: 500px;
  max-height: 92dvh;
  overflow-y: auto;
  padding: clamp(22px, 5vw, 36px);
  text-align: left;
  background: linear-gradient(160deg, var(--gray-800), var(--black));
  border: 1px solid var(--gray-600);
  border-radius: var(--radius-lg);
  box-shadow: 0 24px 70px rgba(0, 0, 0, 0.7), 0 0 0 1px rgba(255, 61, 154, 0.12);
  scrollbar-width: thin;
  scrollbar-color: var(--pink) transparent;
}
.modal-content h3 {
  margin: 0 36px 22px 0;
  font-size: clamp(19px, 4.5vw, 23px);
  font-weight: 800;
  color: var(--white);
}

.btn-close {
  position: absolute;
  top: 14px; right: 14px;
  width: 36px; height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  border: 1.5px solid var(--gray-600);
  background: var(--gray-900);
  color: var(--white);
  font-size: 22px;
  cursor: pointer;
  transition: all 0.3s var(--ease);
}
.btn-close:hover { background: var(--danger); border-color: var(--danger); transform: rotate(90deg); }

.pop-enter-active, .pop-leave-active { transition: opacity 0.25s ease; }
.pop-enter-active .modal-content,
.pop-leave-active .modal-content,
.pop-enter-active .success-modal,
.pop-leave-active .success-modal { transition: transform 0.35s var(--ease); }
.pop-enter-from, .pop-leave-to { opacity: 0; }
.pop-enter-from .modal-content,
.pop-leave-to .modal-content,
.pop-enter-from .success-modal,
.pop-leave-to .success-modal { transform: scale(0.88) translateY(14px); }

/* Formulario */
.form-group { margin-bottom: 18px; }
.form-group label.letras {
  display: block;
  margin-bottom: 8px;
  font-weight: 700;
  font-size: clamp(13px, 3vw, 14px);
  color: var(--gray-300);
}
.form-input {
  width: 100%;
  padding: 13px 15px;
  font-size: 16px;
  font-weight: 600;
  color: var(--white);
  background: var(--black);
  border: 1.5px solid var(--gray-600);
  border-radius: var(--radius-sm);
  transition: all 0.3s ease;
}
.form-input:focus {
  outline: none;
  border-color: var(--pink);
  box-shadow: 0 0 0 4px rgba(255, 61, 154, 0.2);
}
.form-input::placeholder { color: var(--gray-400); font-weight: 500; }

.file-upload-label,
.file-upload {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-wrap: wrap;
  gap: 10px;
  padding: clamp(14px, 3.5vw, 18px);
  text-align: center;
  font-weight: 700;
  font-size: clamp(13px, 3vw, 15px);
  color: var(--pink-light);
  background: rgba(255, 61, 154, 0.06);
  border: 2px dashed var(--pink);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: all 0.3s var(--ease);
}
.file-upload-label:hover,
.file-upload:hover {
  background: rgba(255, 61, 154, 0.14);
  transform: scale(1.015);
  box-shadow: 0 8px 26px rgba(255, 61, 154, 0.2);
}
.upload-icon { font-size: 24px; }
.file-name-display { color: var(--gray-300); font-weight: 600; word-break: break-word; }
.file-name { color: var(--white); font-weight: 800; word-break: break-word; }

.image-preview { margin-top: 14px; text-align: center; }
.product-thumb-preview {
  width: clamp(100px, 28vw, 130px);
  height: clamp(100px, 28vw, 130px);
  object-fit: cover;
  border-radius: 16px;
  border: 3px solid var(--pink);
  box-shadow: 0 8px 26px var(--pink-glow);
}

/* Confirmaciones */
.confirm-modal { text-align: center; }
.confirm-modal h3 { margin: 0 0 14px; }
.confirm-modal p {
  margin: 0 0 26px;
  color: var(--gray-300);
  line-height: 1.6;
  font-size: clamp(14px, 3.2vw, 16px);
}
.confirm-modal strong { color: var(--white); }
.exit-confirm-overlay h3 { color: var(--danger); }
.finish-confirm-overlay h3 { color: var(--ok); }

.confirm-buttons {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 12px;
}
.confirm-buttons .btn-secondary,
.confirm-buttons .btn-delete,
.btn-success-finish {
  flex: 1;
  min-width: 140px;
  max-width: none;
  padding: 13px 20px;
  border-radius: 50px;
  font-weight: 800;
  font-size: clamp(13px, 3vw, 15px);
  cursor: pointer;
  transition: all 0.3s var(--ease);
}
.btn-delete {
  border: none;
  color: var(--white);
  background: var(--danger);
  box-shadow: 0 6px 20px rgba(255, 77, 94, 0.35);
}
.btn-delete:hover { transform: translateY(-3px); box-shadow: 0 12px 28px rgba(255, 77, 94, 0.5); }
.btn-success-finish {
  border: none;
  color: var(--black);
  background: linear-gradient(135deg, #2fcf86, var(--ok));
  box-shadow: 0 6px 20px rgba(61, 220, 151, 0.3);
}
.btn-success-finish:hover { transform: translateY(-3px); box-shadow: 0 12px 28px rgba(61, 220, 151, 0.5); }

/* ============================================
   VISTA: RESUMEN
   ============================================ */
.summary-content {
  width: 100%;
  max-height: min(340px, 42dvh);
  overflow-y: auto;
  padding: 12px;
  background: var(--gray-900);
  border: 1px solid var(--gray-700);
  border-radius: var(--radius-md);
  text-align: left;
  scrollbar-width: thin;
  scrollbar-color: var(--pink) transparent;
}
.movement-section {
  margin-bottom: 14px;
  padding: clamp(12px, 3vw, 18px);
  background: var(--black);
  border: 1px solid var(--gray-700);
  border-radius: var(--radius-md);
}
.movement-section:last-child { margin-bottom: 0; }
.movement-section h3 {
  margin: 0 0 14px;
  padding-bottom: 8px;
  font-size: clamp(15px, 3.6vw, 18px);
  font-weight: 800;
  color: var(--pink-light);
  border-bottom: 2px solid var(--pink);
}
.movement-list { display: flex; flex-direction: column; gap: 10px; }
.movement-item {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px;
  background: var(--gray-800);
  border: 1.5px solid var(--gray-700);
  border-radius: var(--radius-sm);
  transition: all 0.3s var(--ease);
}
.movement-item:hover { border-color: var(--pink); transform: translateX(4px); }
.movement-item .item-visuals { justify-content: flex-start; }
.item-name { font-weight: 800; font-size: clamp(14px, 3.2vw, 16px); word-break: break-word; }
.item-detail {
  padding-left: clamp(0px, 8vw, 46px);
  font-size: clamp(12px, 2.8vw, 14px);
  font-weight: 600;
  color: var(--gray-300);
  line-height: 1.5;
  word-break: break-word;
}
.item-detail strong { color: var(--white); }
.added-qty { color: var(--pink) !important; font-weight: 900; }
.new-product-item .item-name { color: var(--pink-light); }

.invoice-section { width: 100%; }
.warning-text {
  margin: 0;
  font-size: clamp(12px, 2.8vw, 14px);
  font-weight: 700;
  color: var(--danger);
  text-align: center;
}

/* ============================================
   ÉXITO
   ============================================ */
.success-overlay {
  position: fixed;
  inset: 0;
  z-index: 2000;
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 20px;
  background: rgba(0, 0, 0, 0.92);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
}
.success-modal {
  width: min(92%, 440px);
  padding: clamp(30px, 8vw, 52px) clamp(22px, 6vw, 44px);
  text-align: center;
  background: linear-gradient(160deg, var(--gray-800), var(--black));
  border: 1px solid var(--pink);
  border-radius: 28px;
  box-shadow: 0 0 60px var(--pink-glow), 0 25px 70px rgba(0, 0, 0, 0.6);
}
.success-icon-wrap {
  position: relative;
  width: clamp(76px, 20vw, 96px);
  height: clamp(76px, 20vw, 96px);
  margin: 0 auto 26px;
}
.success-icon {
  position: relative;
  z-index: 2;
  width: 100%; height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  font-size: clamp(38px, 10vw, 50px);
  font-weight: 900;
  color: var(--white);
  background: linear-gradient(135deg, var(--pink-deep), var(--pink));
  box-shadow: 0 10px 30px var(--pink-glow);
  animation: iconPop 0.7s var(--ease);
}
@keyframes iconPop {
  0% { transform: scale(0); }
  60% { transform: scale(1.18); }
  100% { transform: scale(1); }
}
.ring {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  border: 2px solid var(--pink);
  opacity: 0;
  animation: ringOut 2s ease-out infinite;
}
.ring-2 { animation-delay: 1s; }
@keyframes ringOut {
  0% { transform: scale(1); opacity: 0.7; }
  100% { transform: scale(2.2); opacity: 0; }
}
.success-modal h2 { margin: 0 0 10px; font-size: clamp(21px, 5.5vw, 27px); font-weight: 800; }
.success-modal p { margin: 0 0 28px; color: var(--gray-300); font-size: clamp(14px, 3.2vw, 16px); line-height: 1.5; }
.btn-success {
  padding: 14px clamp(30px, 8vw, 44px);
  border: none;
  border-radius: 50px;
  font-size: clamp(15px, 3.5vw, 17px);
  font-weight: 800;
  color: var(--white);
  background: linear-gradient(135deg, var(--pink-deep), var(--pink));
  box-shadow: 0 8px 26px var(--pink-glow);
  cursor: pointer;
  transition: all 0.3s var(--ease);
}
.btn-success:hover { transform: translateY(-3px); box-shadow: 0 14px 34px var(--pink-glow); }

/* ============================================
   ACCESIBILIDAD
   ============================================ */
.inv-overlay button:focus-visible,
.inv-overlay input:focus-visible {
  outline: 3px solid var(--pink-light);
  outline-offset: 2px;
}

/* ============================================
   RESPONSIVE
   ============================================ */
@media (max-width: 768px) {
  .inv-modal { border-radius: 20px; }
  .navigation-buttons .btn-primary,
  .navigation-buttons .btn-secondary { max-width: none; }
}

@media (max-width: 600px) {
  .inv-overlay { padding: 0; align-items: stretch; }
  .inv-modal {
    max-height: 100dvh;
    height: 100dvh;
    border-radius: 0;
    border: none;
    padding-top: max(18px, env(safe-area-inset-top));
    padding-bottom: max(18px, env(safe-area-inset-bottom));
  }
  .btn-cancel-text { display: none; }
  .btn-cancel-exit { padding: 10px 14px; }

  .navigation-buttons { flex-direction: column; }
  .navigation-buttons .btn-primary,
  .navigation-buttons .btn-secondary { width: 100%; }
  .navigation-buttons .btn-secondary { order: 2; }

  .single-actions { flex-direction: column; }
  .single-actions .btn-primary,
  .single-actions .btn-secondary { width: 100%; max-width: none; }

  .confirm-buttons { flex-direction: column; }
  .confirm-buttons .btn-secondary,
  .confirm-buttons .btn-delete,
  .btn-success-finish { width: 100%; min-width: 0; }

  .product-actions { width: 100%; justify-content: flex-end; }
  .item-detail { padding-left: 0; }

  .modal-overlay-inner { align-items: flex-end; padding: 0; }
  .modal-content {
    max-width: 100%;
    border-radius: var(--radius-lg) var(--radius-lg) 0 0;
    padding-bottom: max(24px, env(safe-area-inset-bottom));
  }
  .exit-confirm-overlay,
  .finish-confirm-overlay { align-items: center; padding: 14px; }
  .exit-confirm-overlay .modal-content,
  .finish-confirm-overlay .modal-content { border-radius: var(--radius-lg); }
}

@media (max-width: 380px) {
  .stats-row { gap: 6px; }
  .options-buttons { grid-template-columns: 1fr; }
  .quick-chips .chip { padding: 6px 12px; }
}

/* Móvil en horizontal */
@media (max-height: 560px) and (orientation: landscape) {
  .inv-modal { padding: 14px 20px; }
  .btn-option { min-height: 90px; padding: 12px; }
  .opt-desc { display: none; }
  .product-image { height: 120px; }
  .products-list-single,
  .summary-content,
  .products-list { max-height: 180px; }
}

/* Pantallas táctiles: sin hover pegajoso y áreas grandes */
@media (hover: none) and (pointer: coarse) {
  .btn-option:hover,
  .btn-primary:hover,
  .btn-secondary:hover,
  .btn-back:hover,
  .btn-icon:hover,
  .chip:hover,
  .step-btn:hover,
  .product-item-single:hover,
  .product-item:hover,
  .movement-item:hover,
  .stat:hover,
  .file-upload:hover,
  .file-upload-label:hover { transform: none; }

  .btn-option:active,
  .btn-primary:active,
  .btn-secondary:active,
  .product-item-single:active { transform: scale(0.97); }

  .btn-option::before { display: none; }

  button,
  .btn-option,
  .btn-icon,
  .chip { min-height: 44px; }
  .btn-icon { min-width: 44px; }
}

/* Respeta usuarios que prefieren menos movimiento */
@media (prefers-reduced-motion: reduce) {
  .inv-overlay *,
  .inv-overlay *::before,
  .inv-overlay *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}

/* Impresión */
@media print {
  .topbar, .btn-back, .navigation-buttons, .btn-add-main,
  .product-actions, .invoice-section, .confirm-buttons, .glow { display: none !important; }
  .inv-overlay { position: static; background: #fff; }
  .inv-modal { box-shadow: none; max-width: 100%; background: #fff; color: #000; height: auto; max-height: none; }
  .summary-content { max-height: none; overflow: visible; }
  .movement-section { page-break-inside: avoid; }
}
</style>