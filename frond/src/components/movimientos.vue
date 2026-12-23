<template>
  <div class="valka-history-container">
    <header class="valka-header">
      <div class="header-icon">🧊</div>
      <h1 class="header-title">Movimientos</h1>
      <p class="header-subtitle">
        <span class="subtitle-dot"></span>
        <span>
          El historial de la nevera se borrará el primer día de cada mes a las 3:00 a.m.
          y se enviará a tu correo.
        </span>
      </p>

      <div class="search-container">
        <span class="search-icon">🔍</span>
        <input
          v-model="searchTerm"
          type="text"
          inputmode="search"
          placeholder="Buscar por mensaje, tipo o fecha"
          class="search-input"
          aria-label="Buscar en el historial"
        />
        <button
          v-if="searchTerm"
          class="search-clear"
          aria-label="Limpiar búsqueda"
          @click="searchTerm = ''"
        >
          ×
        </button>
      </div>
      <p v-if="searchTerm && !isLoading && history.length" class="search-info">
        {{ filteredHistory.length }} de {{ history.length }} movimientos en esta página
      </p>
    </header>

    <main class="history-main">
      <div v-if="isLoading" class="state-box">
        <div class="spinner"></div>
        <p>Cargando historial...</p>
      </div>

      <div v-else-if="error" class="state-box state-error">
        <div class="state-icon">⚠️</div>
        <p>{{ error }}</p>
        <button class="retry-button" @click="fetchHistory">Reintentar</button>
      </div>

      <div v-else-if="!activeBarStore.id" class="state-box state-error">
        <div class="state-icon">🍸</div>
        <p>No se pudo encontrar la información del bar.</p>
      </div>

      <div v-else-if="history.length === 0" class="state-box">
        <div class="state-icon">📭</div>
        <h3>Aún no hay movimientos</h3>
        <p>Cuando agregues o modifiques productos de la nevera, aparecerán aquí.</p>
      </div>

      <div v-else-if="filteredHistory.length === 0" class="state-box">
        <div class="state-icon">🔎</div>
        <h3>Sin resultados</h3>
        <p>Prueba con otra palabra o con otra fecha.</p>
      </div>

      <div v-else class="history-list">
        <article
          v-for="item in filteredHistory"
          :key="item.id"
          :class="['history-item', `item-${item.tipo}`]"
        >
          <div class="item-icon" aria-hidden="true">{{ getIcon(item.tipo) }}</div>

          <div class="history-content">
            <div class="item-top">
              <span :class="['tipo-badge', `badge-${item.tipo}`]">{{ getLabel(item.tipo) }}</span>
              <span class="history-relative" :title="formatFullDate(item.tiempo)">
                {{ formatTimestamp(item.tiempo) }}
              </span>
            </div>

            <p class="history-message">{{ item.mensaje }}</p>

            <div class="history-timestamp">
              <span class="stamp">📅 {{ formatDay(item.tiempo) }}</span>
              <span class="stamp">🕒 {{ formatHour(item.tiempo) }}</span>
            </div>
          </div>
        </article>

        <nav class="pagination-controls" aria-label="Paginación">
          <button
            class="pagination-button"
            :disabled="currentPage === 0 || isLoading"
            @click="prevPage"
          >
            ← Anterior
          </button>
          <span class="pagination-page-info">Página {{ currentPage + 1 }}</span>
          <button
            class="pagination-button"
            :disabled="!hasMoreHistory || isLoading"
            @click="nextPage"
          >
            Siguiente →
          </button>
        </nav>
      </div>
    </main>

    <footer class="valka-footer">
      <p>&copy; 2025 Control AS Bar. Todos los derechos reservados.</p>
    </footer>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue';
import { useActiveBarStore } from '@/stores/activeBar';
import { useRouter } from 'vue-router';
import Swal from 'sweetalert2';
import { API_BASE_URL } from '../config/api';

const router = useRouter();
const activeBarStore = useActiveBarStore();

const history = ref([]);
const searchTerm = ref('');
const isLoading = ref(true);
const error = ref(null);

const currentPage = ref(0);
const pageSize = 10;
const hasMoreHistory = ref(true);

const TZ = 'America/Bogota';

/* ===================== API ===================== */

const confirmDelete = async () => {
  if (!activeBarStore.id) {
    console.error('ID del bar no disponible. No se puede borrar el historial.');
    return;
  }
  try {
    const response = await fetch(
      `${API_BASE_URL}/historial/bar/${activeBarStore.id}/eliminar-y-enviar-email`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
      }
    );
    if (!response.ok) {
      throw new Error(`Error HTTP: ${response.status}`);
    }
    history.value = [];
    currentPage.value = 0;
    hasMoreHistory.value = true;
    fetchHistory();
    Swal.fire({
      title: '¡Eliminado!',
      text: 'Tu historial ha sido eliminado y enviado a tu correo.',
      icon: 'success',
      background: '#151517',
      color: '#fff',
      confirmButtonColor: '#ff006e',
    });
  } catch (err) {
    console.error('Error al borrar el historial:', err);
    error.value = 'Hubo un error al borrar el historial.';
    Swal.fire({
      title: 'Error',
      text: 'Hubo un error al intentar eliminar el historial.',
      icon: 'error',
      background: '#151517',
      color: '#fff',
      confirmButtonColor: '#ff006e',
    });
  }
};

const fetchHistory = async () => {
  if (!activeBarStore.id) {
    console.error('ID del bar no disponible.');
    error.value = 'No se pudo cargar el historial. El ID del bar no está disponible.';
    isLoading.value = false;
    return;
  }
  isLoading.value = true;
  error.value = null;
  try {
    const skip = currentPage.value * pageSize;
    const response = await fetch(
      `${API_BASE_URL}/historial/bar/${activeBarStore.id}?skip=${skip}&limit=${pageSize}`
    );
    if (!response.ok) {
      throw new Error(`Error HTTP: ${response.status}`);
    }
    const data = await response.json();
    history.value = data;
    hasMoreHistory.value = data.length >= pageSize;
  } catch (err) {
    console.error('Error al obtener el historial:', err);
    error.value = 'Hubo un error al cargar el historial. Por favor, inténtalo de nuevo más tarde.';
    history.value = [];
    hasMoreHistory.value = false;
  } finally {
    isLoading.value = false;
  }
};

const scrollArriba = () => {
  window.scrollTo({ top: 0, behavior: 'smooth' });
};

const nextPage = () => {
  if (hasMoreHistory.value) {
    currentPage.value++;
    fetchHistory();
    scrollArriba();
  }
};

const prevPage = () => {
  if (currentPage.value > 0) {
    currentPage.value--;
    fetchHistory();
    scrollArriba();
  }
};

onMounted(() => {
  fetchHistory();
});

watch(
  () => activeBarStore.id,
  (newId, oldId) => {
    if (newId !== oldId && newId) {
      currentPage.value = 0;
      hasMoreHistory.value = true;
      fetchHistory();
    }
  }
);

/* ===================== BÚSQUEDA ===================== */

const sortedHistory = computed(() => history.value || []);

const filteredHistory = computed(() => {
  const query = searchTerm.value.toLowerCase().trim();
  if (!query) return sortedHistory.value;

  return sortedHistory.value.filter(item => {
    return (
      String(item.mensaje || '').toLowerCase().includes(query) ||
      String(item.tipo || '').toLowerCase().includes(query) ||
      formatFullDate(item.tiempo).toLowerCase().includes(query)
    );
  });
});

const goBack = () => {
  router.back();
};

/* ===================== UI HELPERS ===================== */

const ICONS = {
  elimino: '🗑️',
  agrego: '➕',
  aumento: '📈',
  disminuyo: '📉',
};

const LABELS = {
  elimino: 'Eliminó',
  agrego: 'Agregó',
  aumento: 'Aumentó',
  disminuyo: 'Disminuyó',
};

const getIcon = tipo => ICONS[tipo] || '📝';
const getLabel = tipo => LABELS[tipo] || tipo || 'Movimiento';

/* ===================== FECHAS ===================== */

// Tiempo relativo: "hace 5 minutos"
const formatTimestamp = timestamp => {
  if (!timestamp) return '';
  const date = new Date(timestamp);
  const now = new Date();
  const diffInSeconds = Math.max(0, Math.floor((now - date) / 1000));

  if (diffInSeconds < 60) {
    return 'hace unos segundos';
  } else if (diffInSeconds < 3600) {
    const minutes = Math.floor(diffInSeconds / 60);
    return `hace ${minutes} minuto${minutes > 1 ? 's' : ''}`;
  } else if (diffInSeconds < 86400) {
    const hours = Math.floor(diffInSeconds / 3600);
    return `hace ${hours} hora${hours > 1 ? 's' : ''}`;
  } else if (diffInSeconds < 604800) {
    const days = Math.floor(diffInSeconds / 86400);
    return `hace ${days} día${days > 1 ? 's' : ''}`;
  }
  return formatDay(timestamp);
};

// "6 de enero de 2026"
const formatDay = timestamp => {
  if (!timestamp) return '';
  return new Date(timestamp).toLocaleDateString('es-CO', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    timeZone: TZ,
  });
};

// "11:32 p. m."
const formatHour = timestamp => {
  if (!timestamp) return '';
  return new Date(timestamp).toLocaleTimeString('es-CO', {
    hour: '2-digit',
    minute: '2-digit',
    hour12: true,
    timeZone: TZ,
  });
};

// Fecha completa (tooltip y búsqueda)
const formatFullDate = timestamp => {
  if (!timestamp) return '';
  return new Date(timestamp).toLocaleString('es-CO', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    timeZone: TZ,
  });
};
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700&family=Roboto:wght@400;500;700&display=swap');

.valka-history-container {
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

  font-family: 'Roboto', system-ui, sans-serif;
  min-height: 100vh;
  min-height: 100dvh;
  display: flex;
  flex-direction: column;
  background:
    radial-gradient(ellipse 80% 40% at 50% -10%, rgba(255, 0, 110, 0.16), transparent 70%),
    var(--bg);
  color: var(--text);
  overflow-x: hidden;
}

.valka-history-container *,
.valka-history-container *::before,
.valka-history-container *::after {
  box-sizing: border-box;
}

/* ============ ENCABEZADO ============ */
.valka-header {
  width: 100%;
  max-width: 800px;
  margin: 0 auto;
  text-align: center;
  padding: clamp(1.75rem, 6vw, 3rem) clamp(1rem, 4vw, 1.5rem) 1rem;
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

.header-title {
  font-family: 'Playfair Display', serif;
  font-size: clamp(2rem, 7vw, 3rem);
  font-weight: 700;
  line-height: 1.1;
  margin: 0 0 0.9rem;
  color: #fff;
  text-shadow: 0 0 24px rgba(255, 0, 110, 0.55);
}

.header-subtitle {
  display: inline-flex;
  align-items: flex-start;
  gap: 0.6rem;
  max-width: 100%;
  margin: 0;
  padding: 0.6rem 1rem;
  text-align: left;
  font-size: clamp(0.78rem, 2.6vw, 0.9rem);
  line-height: 1.45;
  color: var(--text-2);
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
}

.subtitle-dot {
  width: 8px;
  height: 8px;
  margin-top: 0.4em;
  flex-shrink: 0;
  border-radius: 50%;
  background: var(--pink);
  box-shadow: 0 0 8px var(--pink);
}

/* ============ BUSCADOR ============ */
.search-container {
  position: relative;
  display: flex;
  align-items: center;
  width: 100%;
  max-width: 480px;
  margin: 1.25rem auto 0;
}

.search-icon {
  position: absolute;
  left: 1rem;
  font-size: 1.05rem;
  pointer-events: none;
}

.search-input {
  width: 100%;
  padding: 0.9rem 3rem 0.9rem 2.8rem;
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

.search-clear {
  position: absolute;
  right: 0.55rem;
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

.search-info {
  margin: 0.6rem 0 0;
  font-size: 0.85rem;
  color: var(--text-3);
}

/* ============ CONTENIDO ============ */
.history-main {
  flex: 1;
  width: 100%;
  max-width: 800px;
  margin: 0 auto;
  padding: 1rem clamp(0.75rem, 4vw, 1.5rem) 2.5rem;
}

.state-box {
  max-width: 440px;
  margin: 2rem auto;
  padding: clamp(1.75rem, 6vw, 2.75rem) 1.5rem;
  text-align: center;
  background: var(--surface);
  border: 1px dashed rgba(255, 0, 110, 0.5);
  border-radius: 20px;
  color: var(--text-2);
}

.state-box h3 {
  margin: 0 0 0.4rem;
  font-size: 1.25rem;
  color: var(--text);
}

.state-box p {
  margin: 0;
  line-height: 1.5;
}

.state-icon {
  font-size: 3rem;
  margin-bottom: 0.75rem;
}

.state-error {
  border-style: solid;
}

.retry-button {
  margin-top: 1rem;
  padding: 0.65rem 1.4rem;
  border: none;
  border-radius: 10px;
  background: linear-gradient(135deg, var(--pink), var(--pink-2));
  color: #fff;
  font-weight: 700;
  font-family: inherit;
  cursor: pointer;
}

.spinner {
  width: 44px;
  height: 44px;
  margin: 0 auto 1rem;
  border: 4px solid rgba(255, 0, 110, 0.18);
  border-top-color: var(--pink);
  border-radius: 50%;
  animation: spin 0.9s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* ============ LISTA ============ */
.history-list {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.history-item {
  position: relative;
  display: flex;
  align-items: flex-start;
  gap: 1rem;
  padding: 1rem 1.1rem 1rem 1.25rem;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 16px;
  overflow: hidden;
  transition: border-color 0.2s, box-shadow 0.2s, transform 0.2s;
}

/* Barra lateral según el tipo */
.history-item::before {
  content: '';
  position: absolute;
  inset: 0 auto 0 0;
  width: 5px;
  background: var(--text-3);
}

.item-elimino::before { background: var(--pink); }
.item-agrego::before { background: #fff; }
.item-aumento::before { background: linear-gradient(180deg, var(--pink), var(--pink-2)); }
.item-disminuyo::before { background: #8a8a92; }

@media (hover: hover) {
  .history-item:hover {
    border-color: rgba(255, 0, 110, 0.55);
    box-shadow: 0 8px 28px rgba(255, 0, 110, 0.12);
    transform: translateY(-2px);
  }
}

.item-icon {
  flex-shrink: 0;
  width: 44px;
  height: 44px;
  display: grid;
  place-items: center;
  font-size: 1.25rem;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 12px;
}

.item-elimino .item-icon { background: var(--pink-soft); border-color: rgba(255, 0, 110, 0.4); }

.history-content {
  flex: 1;
  min-width: 0;
}

.item-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem 0.75rem;
  flex-wrap: wrap;
  margin-bottom: 0.45rem;
}

.tipo-badge {
  display: inline-block;
  padding: 0.25rem 0.7rem;
  border-radius: 999px;
  font-size: 0.72rem;
  font-weight: 700;
  white-space: nowrap;
  background: var(--surface-3);
  color: var(--text);
  border: 1px solid rgba(255, 255, 255, 0.2);
}

.badge-elimino {
  background: var(--pink-soft);
  color: #ff5fa2;
  border-color: rgba(255, 0, 110, 0.55);
}

.badge-agrego {
  background: #fff;
  color: #0a0a0a;
  border-color: #fff;
}

.badge-aumento {
  background: linear-gradient(135deg, var(--pink), var(--pink-2));
  color: #fff;
  border-color: transparent;
}

.badge-disminuyo {
  background: var(--surface-3);
  color: var(--text-2);
  border-color: #4a4a52;
}

.history-relative {
  font-size: 0.8rem;
  color: var(--text-3);
}

.history-message {
  margin: 0;
  font-size: clamp(0.92rem, 3vw, 1.05rem);
  font-weight: 500;
  line-height: 1.5;
  color: var(--text);
  overflow-wrap: anywhere;
}

.history-timestamp {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
  margin-top: 0.75rem;
}

.stamp {
  padding: 0.25rem 0.7rem;
  border-radius: 999px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  font-size: 0.78rem;
  color: var(--text-2);
}

/* ============ PAGINACIÓN ============ */
.pagination-controls {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 1rem;
  margin-top: 1.25rem;
  padding: 0.5rem 0;
}

.pagination-button {
  min-width: 120px;
  padding: 0.7rem 1.25rem;
  border: none;
  border-radius: 10px;
  background: linear-gradient(135deg, var(--pink), var(--pink-2));
  color: #fff;
  font-size: 0.95rem;
  font-weight: 700;
  font-family: inherit;
  cursor: pointer;
  transition: box-shadow 0.2s, transform 0.2s, opacity 0.2s;
}

@media (hover: hover) {
  .pagination-button:hover:not(:disabled) {
    box-shadow: 0 4px 16px rgba(255, 0, 110, 0.45);
    transform: translateY(-1px);
  }
}

.pagination-button:active:not(:disabled) {
  transform: scale(0.97);
}

.pagination-button:disabled {
  background: var(--surface-3);
  color: var(--text-3);
  cursor: not-allowed;
  opacity: 0.7;
}

.pagination-button:focus-visible,
.retry-button:focus-visible {
  outline: 2px solid #fff;
  outline-offset: 2px;
}

.pagination-page-info {
  font-size: 0.95rem;
  font-weight: 500;
  color: var(--text-2);
  white-space: nowrap;
}

/* ============ PIE ============ */
.valka-footer {
  width: 100%;
  padding: 1.25rem 1rem;
  padding-bottom: calc(1.25rem + env(safe-area-inset-bottom, 0px));
  text-align: center;
  background: var(--surface);
  border-top: 1px solid var(--border);
  color: var(--text-3);
  font-size: 0.85rem;
}

.valka-footer p {
  margin: 0;
}

/* ============ RESPONSIVE ============ */
@media (max-width: 520px) {
  .history-item {
    flex-direction: column;
    gap: 0.75rem;
    padding: 1rem 1rem 1rem 1.2rem;
  }

  .item-icon {
    width: 38px;
    height: 38px;
    font-size: 1.1rem;
  }

  .pagination-controls {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.75rem;
  }

  .pagination-page-info {
    grid-column: 1 / -1;
    order: -1;
    text-align: center;
  }

  .pagination-button {
    min-width: 0;
    width: 100%;
  }
}

@media (prefers-reduced-motion: reduce) {
  .valka-history-container *,
  .valka-history-container *::before,
  .valka-history-container *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
</style>