<template>
  <div class="movimientos-page">
    <header class="elegant-header-wrapper">
      <div class="header-inner">
        <button class="back-button" aria-label="Volver" @click="goBack">
          <span class="back-arrow">←</span>
          <span class="back-text">Volver</span>
        </button>

        <div class="tabs-container" role="tablist" aria-label="Tipo de movimientos">
          <button
            role="tab"
            :aria-selected="activeTab === 'owner'"
            :class="['tab-button', { active: activeTab === 'owner' }]"
            @click="setActiveTab('owner')"
          >
            <span class="tab-icon">🧊</span>
            <span class="tab-label">Mis movimientos</span>
          </button>

          <button
            role="tab"
            :aria-selected="activeTab === 'admin'"
            :class="['tab-button', { active: activeTab === 'admin' }]"
            @click="setActiveTab('admin')"
          >
            <span class="tab-icon">🧾</span>
            <span class="tab-label">Movimientos admin</span>
          </button>
        </div>

        <!-- Espaciador para centrar las pestañas en escritorio -->
        <div class="header-spacer" aria-hidden="true"></div>
      </div>
    </header>

    <main class="main-content">
      <div class="content-container">
        <div v-if="activeTab === 'owner'" class="movimientos-dueño" role="tabpanel">
          <movimientos />
        </div>

        <div v-if="activeTab === 'admin'" class="movimientos-admin" role="tabpanel">
          <MovimientosdeInventario />
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import movimientos from './movimientos.vue';
import MovimientosdeInventario from './MovimientosdeInventario.vue';

const router = useRouter();

// ----------------------------------------------------
// Lógica de Pestañas y localStorage
// ----------------------------------------------------

const activeTab = ref('owner');
const LOCAL_STORAGE_KEY = 'lastActiveMovimientoTab';

const setActiveTab = (tab) => {
  activeTab.value = tab;
  try {
    localStorage.setItem(LOCAL_STORAGE_KEY, tab);
  } catch (e) {
    console.warn('No se pudo guardar la pestaña activa:', e);
  }
  window.scrollTo({ top: 0, behavior: 'smooth' });
};

onMounted(() => {
  let storedTab = null;
  try {
    storedTab = localStorage.getItem(LOCAL_STORAGE_KEY);
  } catch (e) {
    console.warn('No se pudo leer la pestaña guardada:', e);
  }

  if (storedTab === 'owner' || storedTab === 'admin') {
    activeTab.value = storedTab;
  } else {
    setActiveTabSilently('owner');
  }
});

// Guarda la pestaña por defecto sin mover el scroll
function setActiveTabSilently(tab) {
  activeTab.value = tab;
  try {
    localStorage.setItem(LOCAL_STORAGE_KEY, tab);
  } catch (e) {
    /* sin almacenamiento disponible: se ignora */
  }
}

// ----------------------------------------------------
// Lógica de Navegación
// ----------------------------------------------------

const goBack = () => {
  router.back();
};
</script>

<style scoped>
.movimientos-page {
  --bg: #0a0a0a;
  --surface: #151517;
  --surface-2: #1d1d20;
  --surface-3: #26262a;
  --border: #2c2c31;
  --pink: #ff006e;
  --pink-2: #ff1493;
  --text: #ffffff;
  --text-2: rgba(255, 255, 255, 0.72);
  --text-3: rgba(255, 255, 255, 0.5);

  min-height: 100vh;
  min-height: 100dvh;
  background: var(--bg);
}

.movimientos-page *,
.movimientos-page *::before,
.movimientos-page *::after {
  box-sizing: border-box;
}

/* ============ CABECERA ============ */
.elegant-header-wrapper {
  position: sticky;
  top: 0;
  z-index: 100; /* por debajo de los modales de los componentes hijos (1000) */
  padding: 0.75rem clamp(0.75rem, 3vw, 1.5rem);
  padding-top: calc(0.75rem + env(safe-area-inset-top, 0px));
  background: rgba(10, 10, 10, 0.88);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--border);
  box-shadow: 0 6px 24px rgba(0, 0, 0, 0.45);
}

.header-inner {
  display: grid;
  grid-template-columns: 1fr minmax(0, 520px) 1fr;
  align-items: center;
  gap: 0.75rem;
  max-width: 1200px;
  margin: 0 auto;
}

.header-spacer {
  display: block;
}

/* --- Botón volver --- */
.back-button {
  justify-self: start;
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.55rem 1rem;
  background: transparent;
  color: var(--text);
  border: 1.5px solid var(--border);
  border-radius: 12px;
  font-size: 0.9rem;
  font-weight: 600;
  font-family: inherit;
  cursor: pointer;
  transition: border-color 0.2s, color 0.2s, background 0.2s;
}

.back-arrow {
  color: var(--pink);
  font-size: 1.05rem;
  line-height: 1;
  transition: transform 0.2s;
}

@media (hover: hover) {
  .back-button:hover {
    border-color: var(--pink);
    background: rgba(255, 0, 110, 0.1);
  }

  .back-button:hover .back-arrow {
    transform: translateX(-3px);
  }
}

.back-button:active {
  transform: scale(0.97);
}

/* --- Pestañas (control segmentado) --- */
.tabs-container {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.35rem;
  padding: 0.3rem;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
}

.tab-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.45rem;
  min-width: 0;
  padding: 0.65rem 0.75rem;
  background: transparent;
  color: var(--text-2);
  border: none;
  border-radius: 10px;
  font-size: 0.92rem;
  font-weight: 600;
  font-family: inherit;
  cursor: pointer;
  transition: background 0.2s, color 0.2s, box-shadow 0.2s;
}

.tab-label {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tab-icon {
  flex-shrink: 0;
}

@media (hover: hover) {
  .tab-button:not(.active):hover {
    background: var(--surface-3);
    color: var(--text);
  }
}

.tab-button.active {
  background: linear-gradient(135deg, var(--pink), var(--pink-2));
  color: #fff;
  box-shadow: 0 4px 18px rgba(255, 0, 110, 0.45);
}

.back-button:focus-visible,
.tab-button:focus-visible {
  outline: 2px solid #fff;
  outline-offset: 2px;
}

/* ============ CONTENIDO ============ */
.main-content {
  width: 100%;
}

/* Sin fondo ni padding propio: cada vista hija ya trae su diseño completo */
.content-container {
  width: 100%;
  max-width: 1400px;
  margin: 0 auto;
}

/* ============ RESPONSIVE ============ */
@media (max-width: 768px) {
  .header-inner {
    grid-template-columns: auto 1fr;
    gap: 0.6rem;
  }

  .header-spacer {
    display: none;
  }

  .tab-button {
    font-size: 0.85rem;
    padding: 0.6rem 0.5rem;
  }
}

@media (max-width: 520px) {
  .elegant-header-wrapper {
    padding-bottom: 0.6rem;
  }

  /* Volver arriba, pestañas a todo el ancho debajo */
  .header-inner {
    grid-template-columns: 1fr;
    gap: 0.55rem;
  }

  .back-button {
    padding: 0.4rem 0.85rem;
    font-size: 0.85rem;
  }

  .tab-button {
    font-size: 0.82rem;
    gap: 0.3rem;
  }
}

@media (prefers-reduced-motion: reduce) {
  .movimientos-page *,
  .movimientos-page *::before,
  .movimientos-page *::after {
    transition-duration: 0.01ms !important;
  }
}
</style>