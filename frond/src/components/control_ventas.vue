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

      <!-- Ventas por mesero (turno en curso) -->
      <section
        v-if="hayTurnoAbierto && !primeraCarga && meserosActuales.length"
        class="meseros"
        aria-labelledby="titulo-meseros"
      >
        <div class="panel-cabecera">
          <h2 id="titulo-meseros">Ventas por mesero</h2>
          <span class="panel-sub">
            {{ meserosActuales.length }} {{ meserosActuales.length === 1 ? 'mesero' : 'meseros' }}
          </span>
        </div>

        <div class="meseros-scroll">
          <button
            v-for="(m, i) in meserosActuales"
            :key="m.nombre"
            type="button"
            class="mesero-card"
            :style="{ '--tono': tonoDe(m.nombre), '--i': i }"
            @click="abrirMesero('actual', m.nombre)"
          >
            <span class="mesero-card-top">
              <span class="avatar">{{ inicialesDe(m.nombre) }}</span>
              <span v-if="m.puesto === 1 && meserosActuales.length > 1" class="mesero-card-top-badge">★ Top</span>
            </span>
            <strong class="mesero-card-nombre">{{ m.nombre }}</strong>
            <span class="mesero-card-total">$ {{ formatearMoneda(m.total) }}</span>
            <small class="mesero-card-sub">
              {{ m.unidades }} {{ m.unidades === 1 ? 'unidad' : 'unidades' }} · {{ m.numVentas }}
              {{ m.numVentas === 1 ? 'venta' : 'ventas' }}
            </small>
          </button>
        </div>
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
          :placeholder="vista === 'historial' ? 'Buscar producto o mesero' : 'Buscar producto'"
          :aria-label="vista === 'historial' ? 'Buscar producto o mesero' : 'Buscar producto'"
          autocomplete="off"
        />
      </div>

      <!-- Productos / Historial -->
      <section class="panel" aria-labelledby="titulo-productos">
        <div class="panel-cabecera">
          <h2 id="titulo-productos">
            {{ vista === 'productos' ? 'Vendido por producto' : 'Historial de ventas' }}
          </h2>
          <span class="panel-sub">{{ listaVisibles.length }} de {{ listaActiva.length }}</span>
        </div>

        <!-- Variador -->
        <div class="segmentado" role="tablist" aria-label="Cambiar vista">
          <button
            type="button"
            role="tab"
            class="segmentado-btn"
            :class="{ activo: vista === 'productos' }"
            :aria-selected="vista === 'productos'"
            @click="vista = 'productos'"
          >
            Por producto
            <span class="segmentado-cuenta">{{ resumenPorProducto.length }}</span>
          </button>
          <button
            type="button"
            role="tab"
            class="segmentado-btn"
            :class="{ activo: vista === 'historial' }"
            :aria-selected="vista === 'historial'"
            @click="vista = 'historial'"
          >
            Historial
            <span class="segmentado-cuenta">{{ historialVentas.length }}</span>
          </button>
        </div>

        <!-- Vista: por producto -->
        <ul v-if="vista === 'productos' && listaVisibles.length > 0" class="lista">
          <li
            v-for="(item, i) in listaVisibles"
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

        <!-- Vista: historial -->
        <ul v-else-if="vista === 'historial' && listaVisibles.length > 0" class="lista">
          <li
            v-for="(item, i) in listaVisibles"
            :key="item.id ?? 'h-' + i"
            class="fila-hist"
            :style="{ '--i': i % tamanoLote }"
          >
            <img :src="item.imagen || IMG_VACIA" :alt="item.nombre" class="fila-img" loading="lazy" decoding="async" />
            <div class="fila-hist-info">
              <strong class="fila-nombre">{{ item.nombre }}</strong>
              <span class="fila-hist-meta">
                <span>{{ item.fecha ? formatearHora(aFecha(item.fecha)) : '--:--' }}</span>
                <button
                  type="button"
                  class="mesero-link"
                  :style="{ '--tono': tonoDe(item.mesero) }"
                  @click="abrirMesero('actual', item.mesero)"
                >
                  <span class="avatar avatar-xs">{{ inicialesDe(item.mesero) }}</span>
                  {{ item.mesero }}
                </button>
              </span>
            </div>
            <span class="fila-hist-der">
              <strong>$ {{ formatearMoneda(item.subtotal) }}</strong>
              <small>{{ item.cantidad }} {{ item.cantidad === 1 ? 'unidad' : 'unidades' }}</small>
            </span>
          </li>
        </ul>

        <p v-else-if="busqueda" class="vacio">
          Ningún resultado coincide con “{{ busqueda }}”. Prueba con otro nombre.
        </p>
        <p v-else class="vacio">
          {{
            vista === 'productos'
              ? 'Todavía no hay productos vendidos en este turno.'
              : 'Todavía no hay ventas registradas en este turno.'
          }}
        </p>

        <div v-if="hayMasPorCargar" ref="centinela" class="cargando" role="status" aria-live="polite">
          <span class="spinner" aria-hidden="true"></span>
          Cargando más…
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
              <span class="hoja-etiqueta">Factura</span>
              <h2 id="titulo-detalle">Cierre de turno</h2>
              <p>
                {{ formatearFechaHora(aFecha(turnoSeleccionado.fecha_inicio)) }}
                →
                {{ formatearFechaHora(aFecha(turnoSeleccionado.fecha_fin)) }}
              </p>
            </div>
            <button type="button" class="btn-cerrar" @click="cerrarDetalle" aria-label="Cerrar detalle">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 6.5l11 11M17.5 6.5l-11 11" /></svg>
            </button>
          </header>

          <div class="hoja-cuerpo">
            <!-- 1. Neto del turno -->
            <div class="neto">
              <span class="neto-label">Neto del turno</span>
              <strong class="neto-valor">
                <span class="moneda">$</span>{{ formatearMoneda(turnoSeleccionado.total_neto) }}
              </strong>
              <span v-if="duracionDe(turnoSeleccionado)" class="neto-duracion">
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <circle cx="12" cy="12" r="8.5" />
                  <path d="M12 7.5V12l3 2" />
                </svg>
                {{ duracionDe(turnoSeleccionado) }} de turno
              </span>
            </div>

            <!-- Ingresos / Gastos -->
            <div class="balance">
              <div class="balance-item balance-ingresos">
                <span class="balance-label">Ingresos</span>
                <strong>$ {{ formatearMoneda(turnoSeleccionado.total_ingresos) }}</strong>
              </div>
              <span class="balance-signo" aria-hidden="true">−</span>
              <div class="balance-item balance-gastos">
                <span class="balance-label">Gastos</span>
                <strong>$ {{ formatearMoneda(turnoSeleccionado.total_gastos) }}</strong>
              </div>
            </div>

            <!-- 2. Gastos -->
            <div class="bloque">
              <div class="bloque-cabecera">
                <h3><span class="punto punto-gasto"></span>Gastos</h3>
                <span>{{ gastosUnicos.length }}</span>
              </div>

              <template v-if="gastosUnicos.length">
                <TransitionGroup name="gasto" tag="ul" class="items">
                  <li v-for="g in gastosVisiblesDetalle" :key="g.concepto + '|' + g.precio" class="item-gasto">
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

            <!-- 3. Total vendido por producto (el más vendido primero) -->
            <div class="bloque">
              <div class="bloque-cabecera">
                <h3><span class="punto punto-rosa"></span>Vendido por producto</h3>
                <span>{{ unidadesDetalle }} {{ unidadesDetalle === 1 ? 'unidad' : 'unidades' }}</span>
              </div>

              <template v-if="resumenDetalle.length">
                <TransitionGroup name="gasto" tag="ul" class="items">
                  <li
                    v-for="(item, i) in resumenDetalleVisible"
                    :key="item.nombre"
                    class="item-ranking"
                    :class="{ 'item-ranking-podio': item.puesto <= 3 }"
                    :style="{ '--i': Math.min(i, 8) }"
                  >
                    <span class="fila-rank" :class="'rank-' + (item.puesto <= 3 ? item.puesto : 'n')">{{ item.puesto }}</span>
                    <img :src="item.imagen || IMG_VACIA" :alt="item.nombre" class="item-img" loading="lazy" />
                    <span class="item-info">
                      <strong class="item-nombre">{{ item.nombre }}</strong>
                      <span class="fila-barra" aria-hidden="true">
                        <span class="fila-barra-fill" :style="{ width: porcentajeDetalle(item) + '%' }"></span>
                      </span>
                    </span>
                    <span class="item-cant">
                      <strong>{{ item.cantidad }}</strong>
                      <small>{{ item.cantidad === 1 ? 'vendido' : 'vendidos' }}</small>
                    </span>
                  </li>
                </TransitionGroup>

                <button
                  v-if="resumenDetalle.length > LIMITE_LISTA"
                  type="button"
                  class="ver-mas ver-mas-centro ver-mas-rosa"
                  :aria-expanded="verTodosRanking"
                  @click="verTodosRanking = !verTodosRanking"
                >
                  {{ verTodosRanking ? 'Ver menos' : `Ver ${resumenDetalle.length - LIMITE_LISTA} más` }}
                  <svg viewBox="0 0 24 24" aria-hidden="true" :class="{ abierto: verTodosRanking }">
                    <path d="M6 9.5l6 6 6-6" />
                  </svg>
                </button>
              </template>
              <p v-else class="bloque-vacio">No se registraron ventas en este turno.</p>
            </div>

            <!-- 4. Ventas por mesero -->
            <div class="bloque">
              <div class="bloque-cabecera">
                <h3><span class="punto punto-verde"></span>Ventas por mesero</h3>
                <span>{{ meserosDetalle.length }}</span>
              </div>

              <template v-if="meserosDetalle.length">
                <TransitionGroup name="gasto" tag="ul" class="items">
                  <li v-for="(m, i) in meserosDetalleVisible" :key="m.nombre">
                    <button
                      type="button"
                      class="mesero-fila"
                      :class="{ 'item-ranking-podio': m.puesto <= 3 && meserosDetalle.length > 1 }"
                      :style="{ '--tono': tonoDe(m.nombre), '--i': Math.min(i, 8) }"
                      @click="abrirMesero('factura', m.nombre)"
                    >
                      <span class="fila-rank" :class="'rank-' + (m.puesto <= 3 ? m.puesto : 'n')">{{ m.puesto }}</span>
                      <span class="avatar">{{ inicialesDe(m.nombre) }}</span>
                      <span class="item-info">
                        <strong class="item-nombre">{{ m.nombre }}</strong>
                        <small>
                          {{ m.unidades }} {{ m.unidades === 1 ? 'unidad' : 'unidades' }} · {{ m.numVentas }}
                          {{ m.numVentas === 1 ? 'venta' : 'ventas' }}
                        </small>
                        <span class="fila-barra" aria-hidden="true">
                          <span class="fila-barra-fill barra-mesero" :style="{ width: porcentajeMeseroDetalle(m) + '%' }"></span>
                        </span>
                      </span>
                      <span class="mesero-fila-total">
                        <strong>$ {{ formatearMoneda(m.total) }}</strong>
                      </span>
                      <svg class="factura-flecha" viewBox="0 0 24 24" aria-hidden="true">
                        <path d="M9.5 5.5L16 12l-6.5 6.5" />
                      </svg>
                    </button>
                  </li>
                </TransitionGroup>

                <button
                  v-if="meserosDetalle.length > LIMITE_LISTA"
                  type="button"
                  class="ver-mas ver-mas-centro ver-mas-verde"
                  :aria-expanded="verTodosMeseros"
                  @click="verTodosMeseros = !verTodosMeseros"
                >
                  {{ verTodosMeseros ? 'Ver menos' : `Ver ${meserosDetalle.length - LIMITE_LISTA} más` }}
                  <svg viewBox="0 0 24 24" aria-hidden="true" :class="{ abierto: verTodosMeseros }">
                    <path d="M6 9.5l6 6 6-6" />
                  </svg>
                </button>
              </template>
              <p v-else class="bloque-vacio">No se registraron ventas en este turno.</p>
            </div>

            <!-- 5. Historial de venta -->
            <div class="bloque">
              <div class="bloque-cabecera">
                <h3><span class="punto punto-azul"></span>Historial de venta</h3>
                <span>{{ ventasDetalle.length }}</span>
              </div>

              <template v-if="ventasDetalle.length">
                <TransitionGroup name="gasto" tag="ul" class="items">
                  <li
                    v-for="(item, i) in ventasDetalleVisible"
                    :key="item.nombre + '-' + i"
                    class="item-venta"
                    :style="{ '--i': Math.min(i, 8) }"
                  >
                    <img :src="item.imagen || IMG_VACIA" :alt="item.nombre" class="item-img" loading="lazy" />
                    <span class="item-info">
                      <strong class="item-nombre">{{ item.nombre }}</strong>
                      <small>
                        {{ item.fecha ? formatearHora(aFecha(item.fecha)) : '--:--' }}
                        · {{ nombreMesero(item) }}
                      </small>
                      <small class="item-cantidad">{{ item.cantidad }} {{ item.cantidad === 1 ? 'unidad' : 'unidades' }}</small>
                    </span>
                    <strong class="item-precio">$ {{ formatearMoneda(item.subtotal) }}</strong>
                  </li>
                </TransitionGroup>

                <button
                  v-if="ventasDetalle.length > LIMITE_LISTA"
                  type="button"
                  class="ver-mas ver-mas-centro ver-mas-azul"
                  :aria-expanded="verTodosHistorialVentas"
                  @click="verTodosHistorialVentas = !verTodosHistorialVentas"
                >
                  {{ verTodosHistorialVentas ? 'Ver menos' : `Ver ${ventasDetalle.length - LIMITE_LISTA} más` }}
                  <svg viewBox="0 0 24 24" aria-hidden="true" :class="{ abierto: verTodosHistorialVentas }">
                    <path d="M6 9.5l6 6 6-6" />
                  </svg>
                </button>
              </template>
              <p v-else class="bloque-vacio">No se registraron ventas en este turno.</p>
            </div>
          </div>

          <footer class="hoja-pie">
            <button type="button" class="btn-prim" @click="cerrarDetalle">Listo</button>
          </footer>
        </section>
      </div>
    </Transition>

    <!-- Ventana emergente: detalle de un mesero -->
    <Transition name="hoja">
      <div v-if="mostrarMesero" class="hoja-fondo hoja-fondo-mesero" @click.self="cerrarMesero">
        <section class="hoja hoja-mesero" role="dialog" aria-modal="true" aria-labelledby="titulo-mesero">
          <span class="hoja-agarre" aria-hidden="true"></span>

          <header class="hoja-cabecera">
            <div class="mesero-cab" :style="{ '--tono': tonoDe(meseroActivo.nombre) }">
              <span class="avatar avatar-lg">{{ inicialesDe(meseroActivo.nombre) }}</span>
              <div class="mesero-cab-texto">
                <span class="hoja-etiqueta">Mesero {{ indiceMesero + 1 }} de {{ listaMeseros.length }}</span>
                <h2 id="titulo-mesero">{{ meseroActivo.nombre }}</h2>
              </div>
            </div>
            <button type="button" class="btn-cerrar" @click="cerrarMesero" aria-label="Cerrar mesero">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 6.5l11 11M17.5 6.5l-11 11" /></svg>
            </button>
          </header>

          <!-- Pestañas para pasar de un mesero a otro -->
          <nav v-if="listaMeseros.length > 1" class="mesero-tabs" aria-label="Meseros">
            <button
              v-for="(m, i) in listaMeseros"
              :key="m.nombre"
              type="button"
              class="mesero-tab"
              :class="{ activo: i === indiceMesero }"
              :style="{ '--tono': tonoDe(m.nombre) }"
              :aria-current="i === indiceMesero ? 'true' : undefined"
              @click="irAMesero(i)"
            >
              <span class="avatar">{{ inicialesDe(m.nombre) }}</span>
              {{ m.nombre }}
            </button>
          </nav>

          <div
            ref="cuerpoMesero"
            class="hoja-cuerpo"
            @touchstart.passive="tocarInicio"
            @touchend.passive="tocarFin"
          >
            <Transition :name="direccion > 0 ? 'desliza-der' : 'desliza-izq'" mode="out-in">
              <div
                :key="meseroActivo.nombre"
                class="mesero-contenido"
                :style="{ '--tono': tonoDe(meseroActivo.nombre) }"
              >
                <!-- Total del mesero -->
                <div class="mesero-total">
                  <span class="neto-label">Total vendido</span>
                  <strong class="mesero-total-valor">
                    <span class="moneda">$</span>{{ formatearMoneda(meseroActivo.total) }}
                  </strong>
                  <div class="mesero-pills">
                    <span class="pill">
                      {{ meseroActivo.unidades }} {{ meseroActivo.unidades === 1 ? 'unidad' : 'unidades' }}
                    </span>
                    <span class="pill">
                      {{ meseroActivo.numVentas }} {{ meseroActivo.numVentas === 1 ? 'venta' : 'ventas' }}
                    </span>
                    <span v-if="listaMeseros.length > 1" class="pill pill-destacado">
                      {{ participacionMesero }}% del total
                    </span>
                  </div>
                </div>

                <!-- Variador -->
                <div class="segmentado segmentado-modal" role="tablist" aria-label="Cambiar vista del mesero">
                  <button
                    type="button"
                    role="tab"
                    class="segmentado-btn"
                    :class="{ activo: vistaMesero === 'productos' }"
                    :aria-selected="vistaMesero === 'productos'"
                    @click="vistaMesero = 'productos'"
                  >
                    Lo que vendió
                    <span class="segmentado-cuenta">{{ meseroActivo.productos.length }}</span>
                  </button>
                  <button
                    type="button"
                    role="tab"
                    class="segmentado-btn"
                    :class="{ activo: vistaMesero === 'historial' }"
                    :aria-selected="vistaMesero === 'historial'"
                    @click="vistaMesero = 'historial'"
                  >
                    Historial
                    <span class="segmentado-cuenta">{{ meseroActivo.ventas.length }}</span>
                  </button>
                </div>

                <ul v-if="vistaMesero === 'productos'" class="items">
                  <li
                    v-for="(p, i) in meseroActivo.productos"
                    :key="p.nombre"
                    class="item-prod"
                    :style="{ '--i': Math.min(i, 8) }"
                  >
                    <img :src="p.imagen || IMG_VACIA" :alt="p.nombre" class="item-img" loading="lazy" />
                    <span class="item-info">
                      <strong class="item-nombre">{{ p.nombre }}</strong>
                      <span class="fila-barra" aria-hidden="true">
                        <span class="fila-barra-fill" :style="{ width: porcentajeProductoMesero(p) + '%' }"></span>
                      </span>
                    </span>
                    <span class="item-prod-der">
                      <strong>× {{ p.cantidad }}</strong>
                      <small>$ {{ formatearMoneda(p.subtotal) }}</small>
                    </span>
                  </li>
                </ul>

                <ul v-else class="items">
                  <li
                    v-for="(item, i) in meseroActivo.ventas"
                    :key="(item.id ?? 'v') + '-' + i"
                    class="item-venta"
                    :style="{ '--i': Math.min(i, 8) }"
                  >
                    <img :src="item.imagen || IMG_VACIA" :alt="item.nombre" class="item-img" loading="lazy" />
                    <span class="item-info">
                      <strong class="item-nombre">{{ item.nombre }}</strong>
                      <small>{{ item.fecha ? formatearHora(aFecha(item.fecha)) : '--:--' }}</small>
                      <small class="item-cantidad">{{ item.cantidad }} {{ item.cantidad === 1 ? 'unidad' : 'unidades' }}</small>
                    </span>
                    <strong class="item-precio">$ {{ formatearMoneda(item.subtotal) }}</strong>
                  </li>
                </ul>
              </div>
            </Transition>
          </div>

          <footer class="hoja-pie mesero-pie">
            <button
              type="button"
              class="btn-nav"
              :disabled="listaMeseros.length < 2"
              @click="moverMesero(-1)"
              aria-label="Mesero anterior"
            >
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14.5 5.5L8 12l6.5 6.5" /></svg>
              <span>{{ anteriorNombre || 'Anterior' }}</span>
            </button>
            <button
              type="button"
              class="btn-nav btn-nav-sig"
              :disabled="listaMeseros.length < 2"
              @click="moverMesero(1)"
              aria-label="Mesero siguiente"
            >
              <span>{{ siguienteNombre || 'Siguiente' }}</span>
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9.5 5.5L16 12l-6.5 6.5" /></svg>
            </button>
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

const SIN_MESERO = 'Sin mesero'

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

/* Vista del panel principal: 'productos' | 'historial' */
const vista = ref('productos')

/* Gastos: ver más / ver menos */
const LIMITE_GASTOS = 3
const verTodosGastos = ref(false)
const verTodosGastosDetalle = ref(false)

/* Listas de la factura: ver más / ver menos */
const LIMITE_LISTA = 5
const verTodosRanking = ref(false)
const verTodosHistorialVentas = ref(false)
const verTodosMeseros = ref(false)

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

// new Date(null) da 1970, así que se descarta null/vacío antes de convertir
const aFecha = (v) => {
  if (v === null || v === undefined || v === '') return null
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

/* ---------- Meseros: utilidades ---------- */
const nombreMesero = (v) => {
  const m = v?.mesero_nombre ?? v?.nombre_mesero ?? v?.mesero
  const n = typeof m === 'object' && m !== null ? m.nombre : m
  const limpio = String(n ?? '').trim()
  return limpio || SIN_MESERO
}

// Un color estable por mesero (a partir de su nombre)
const tonoDe = (nombre) => {
  let h = 0
  for (const c of String(nombre)) h = (h * 31 + c.codePointAt(0)) % 360
  return (h + 200) % 360
}

const inicialesDe = (nombre) => {
  const p = String(nombre).trim().split(/\s+/).filter(Boolean)
  if (!p.length) return '?'
  return ((p[0][0] || '') + (p.length > 1 ? p[1][0] || '' : '')).toUpperCase()
}

// Más reciente primero (por fecha; si no hay, por id)
const ordenarRecientes = (a, b) => {
  const fa = a.fecha ? new Date(a.fecha).getTime() || 0 : 0
  const fb = b.fecha ? new Date(b.fecha).getTime() || 0 : 0
  if (fa || fb) return fb - fa
  return (Number(b.id) || 0) - (Number(a.id) || 0)
}

// Agrupa ventas normalizadas {nombre, imagen, cantidad, subtotal, mesero, fecha}
const agruparPorMesero = (lista) => {
  const mapa = new Map()
  for (const v of lista) {
    const nombre = v.mesero || SIN_MESERO
    let m = mapa.get(nombre)
    if (!m) {
      m = { nombre, total: 0, unidades: 0, numVentas: 0, productos: new Map(), ventas: [] }
      mapa.set(nombre, m)
    }
    const cant = Number(v.cantidad) || 0
    const sub = Number(v.subtotal) || 0
    m.total += sub
    m.unidades += cant
    m.numVentas += 1
    m.ventas.push(v)
    const p = m.productos.get(v.nombre)
    if (p) {
      p.cantidad += cant
      p.subtotal += sub
      if (!p.imagen && v.imagen) p.imagen = v.imagen
    } else {
      m.productos.set(v.nombre, {
        nombre: v.nombre,
        imagen: v.imagen || '',
        cantidad: cant,
        subtotal: sub
      })
    }
  }
  return Array.from(mapa.values())
    .map((m) => ({
      ...m,
      productos: Array.from(m.productos.values()).sort((a, b) => b.cantidad - a.cantidad),
      ventas: [...m.ventas].sort(ordenarRecientes)
    }))
    .sort((a, b) => b.total - a.total)
    .map((m, i) => ({ ...m, puesto: i + 1 }))
}

/* ---------- Productos (turno en curso) ---------- */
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

/* Ventas normalizadas del turno en curso */
const ventasActualesNorm = computed(() =>
  ventasRealizadas.value.map((v) => ({
    id: v.id,
    nombre: v.producto,
    imagen: v.imagen,
    cantidad: v.cantidad,
    subtotal: v.total,
    mesero: v.mesero,
    fecha: v.fecha
  }))
)

const historialVentas = computed(() => [...ventasActualesNorm.value].sort(ordenarRecientes))

const meserosActuales = computed(() => agruparPorMesero(ventasActualesNorm.value))

/* Lista activa según la vista + búsqueda */
const resumenFiltrado = computed(() => {
  const q = busqueda.value.toLowerCase().trim()
  if (!q) return resumenPorProducto.value
  return resumenPorProducto.value.filter((item) => item.nombre.toLowerCase().includes(q))
})

const historialFiltrado = computed(() => {
  const q = busqueda.value.toLowerCase().trim()
  if (!q) return historialVentas.value
  return historialVentas.value.filter(
    (item) =>
      String(item.nombre).toLowerCase().includes(q) || String(item.mesero).toLowerCase().includes(q)
  )
})

const listaActiva = computed(() =>
  vista.value === 'productos' ? resumenFiltrado.value : historialFiltrado.value
)

const listaVisibles = computed(() => listaActiva.value.slice(0, limiteVisible.value))
const hayMasPorCargar = computed(() => limiteVisible.value < listaActiva.value.length)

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
watch([busqueda, vista], () => {
  limiteVisible.value = tamanoLote
})

/* ---------- Detalle de factura ---------- */
const turnoSeleccionado = ref(null)

// Historial de venta: tal como llegó del servidor
const ventasDetalle = computed(() => turnoSeleccionado.value?.ventas || [])

const ventasDetalleVisible = computed(() =>
  verTodosHistorialVentas.value ? ventasDetalle.value : ventasDetalle.value.slice(0, LIMITE_LISTA)
)

// Total vendido por producto, el más vendido primero
const resumenDetalle = computed(() => {
  const mapa = new Map()
  for (const v of ventasDetalle.value) {
    const actual = mapa.get(v.nombre)
    if (actual) {
      actual.cantidad += Number(v.cantidad) || 0
      actual.subtotal += Number(v.subtotal) || 0
      if (!actual.imagen && v.imagen) actual.imagen = v.imagen
    } else {
      mapa.set(v.nombre, {
        nombre: v.nombre,
        imagen: v.imagen || '',
        cantidad: Number(v.cantidad) || 0,
        subtotal: Number(v.subtotal) || 0
      })
    }
  }
  return Array.from(mapa.values())
    .sort((a, b) => b.cantidad - a.cantidad)
    .map((item, i) => ({ ...item, puesto: i + 1 }))
})

const resumenDetalleVisible = computed(() =>
  verTodosRanking.value ? resumenDetalle.value : resumenDetalle.value.slice(0, LIMITE_LISTA)
)

const unidadesDetalle = computed(() =>
  resumenDetalle.value.reduce((suma, p) => suma + p.cantidad, 0)
)

const maxDetalle = computed(() => resumenDetalle.value[0]?.cantidad || 1)
const porcentajeDetalle = (item) =>
  Math.max(6, Math.round((item.cantidad / maxDetalle.value) * 100))

/* Meseros de la factura */
const ventasDetalleNorm = computed(() =>
  ventasDetalle.value.map((v) => ({
    id: v.id,
    nombre: v.nombre,
    imagen: v.imagen,
    cantidad: v.cantidad,
    subtotal: v.subtotal,
    mesero: nombreMesero(v),
    fecha: v.fecha
  }))
)

const meserosDetalle = computed(() => agruparPorMesero(ventasDetalleNorm.value))

const meserosDetalleVisible = computed(() =>
  verTodosMeseros.value ? meserosDetalle.value : meserosDetalle.value.slice(0, LIMITE_LISTA)
)

const maxMeseroDetalle = computed(() => meserosDetalle.value[0]?.total || 1)
const porcentajeMeseroDetalle = (m) =>
  Math.max(6, Math.round((m.total / maxMeseroDetalle.value) * 100))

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

/* ---------- Ventana emergente de mesero ---------- */
const meseroModal = ref(null) // { origen: 'actual' | 'factura', nombre }
const direccion = ref(1)
const vistaMesero = ref('productos')
const cuerpoMesero = ref(null)

const listaMeseros = computed(() =>
  meseroModal.value?.origen === 'factura' ? meserosDetalle.value : meserosActuales.value
)

const indiceMesero = computed(() =>
  listaMeseros.value.findIndex((m) => m.nombre === meseroModal.value?.nombre)
)

const meseroActivo = computed(() => listaMeseros.value[indiceMesero.value] || null)
const mostrarMesero = computed(() => !!meseroModal.value && !!meseroActivo.value)

const totalMeseros = computed(() => listaMeseros.value.reduce((s, m) => s + m.total, 0))
const participacionMesero = computed(() =>
  totalMeseros.value > 0 && meseroActivo.value
    ? Math.round((meseroActivo.value.total / totalMeseros.value) * 100)
    : 0
)

const maxProductoMesero = computed(() => meseroActivo.value?.productos[0]?.cantidad || 1)
const porcentajeProductoMesero = (p) =>
  Math.max(6, Math.round((p.cantidad / maxProductoMesero.value) * 100))

const anteriorNombre = computed(() => {
  const l = listaMeseros.value
  if (l.length < 2 || indiceMesero.value < 0) return ''
  return l[(indiceMesero.value - 1 + l.length) % l.length].nombre
})

const siguienteNombre = computed(() => {
  const l = listaMeseros.value
  if (l.length < 2 || indiceMesero.value < 0) return ''
  return l[(indiceMesero.value + 1) % l.length].nombre
})

const abrirMesero = (origen, nombre) => {
  vistaMesero.value = 'productos'
  direccion.value = 1
  meseroModal.value = { origen, nombre }
}

const cerrarMesero = () => {
  meseroModal.value = null
}

const irAMesero = (i) => {
  const l = listaMeseros.value
  if (i < 0 || i >= l.length || i === indiceMesero.value) return
  direccion.value = i > indiceMesero.value ? 1 : -1
  meseroModal.value = { ...meseroModal.value, nombre: l[i].nombre }
}

const moverMesero = (paso) => {
  const l = listaMeseros.value
  if (l.length < 2 || indiceMesero.value < 0) return
  direccion.value = paso
  const i = (indiceMesero.value + paso + l.length) % l.length
  meseroModal.value = { ...meseroModal.value, nombre: l[i].nombre }
}

// Deslizar el dedo para cambiar de mesero
let toqueX = null
const tocarInicio = (e) => {
  toqueX = e.touches?.[0]?.clientX ?? null
}
const tocarFin = (e) => {
  if (toqueX === null) return
  const x = e.changedTouches?.[0]?.clientX ?? toqueX
  const dx = x - toqueX
  toqueX = null
  if (Math.abs(dx) > 70) moverMesero(dx < 0 ? 1 : -1)
}

watch(indiceMesero, () => {
  nextTick(() => {
    if (cuerpoMesero.value) cuerpoMesero.value.scrollTop = 0
    document.querySelector('.mesero-tab.activo')?.scrollIntoView({
      inline: 'center',
      block: 'nearest',
      behavior: prefiereMenosMovimiento() ? 'auto' : 'smooth'
    })
  })
})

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
        total: v.subtotal,
        mesero: nombreMesero(v),
        fecha: v.fecha || v.fecha_venta || v.created_at || null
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
  verTodosRanking.value = false
  verTodosHistorialVentas.value = false
  verTodosMeseros.value = false
  turnoSeleccionado.value = turno
}

const cerrarDetalle = () => {
  meseroModal.value = null
  turnoSeleccionado.value = null
}

watch([mostrarHistorial, turnoSeleccionado, mostrarMesero], ([hist, det, mes]) => {
  document.body.style.overflow = hist || det || mes ? 'hidden' : ''
})

const alTeclear = (e) => {
  if (mostrarMesero.value) {
    if (e.key === 'Escape') cerrarMesero()
    else if (e.key === 'ArrowRight') moverMesero(1)
    else if (e.key === 'ArrowLeft') moverMesero(-1)
    return
  }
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
  --verde: #3ddc97;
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
.punto-rosa { background: var(--rosa); box-shadow: 0 0 10px rgba(255, 42, 133, 0.6); }
.punto-azul { background: var(--azul); box-shadow: 0 0 10px rgba(91, 155, 255, 0.6); }
.punto-verde { background: var(--verde); box-shadow: 0 0 10px rgba(61, 220, 151, 0.6); }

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

.ver-mas-rosa {
  border-color: rgba(255, 42, 133, 0.45);
  color: var(--rosa-claro);
}

.ver-mas-rosa:active {
  background: rgba(255, 42, 133, 0.12);
}

.ver-mas-azul {
  border-color: rgba(91, 155, 255, 0.45);
  color: var(--azul);
}

.ver-mas-azul:active {
  background: rgba(91, 155, 255, 0.12);
}

.ver-mas-verde {
  border-color: rgba(61, 220, 151, 0.45);
  color: var(--verde);
}

.ver-mas-verde:active {
  background: rgba(61, 220, 151, 0.12);
}

/* Animación al mostrar / ocultar gastos y listas */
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

/* ---------- Avatares de mesero ---------- */
.avatar {
  --tono: 330;
  flex: none;
  display: grid;
  place-items: center;
  width: 40px;
  height: 40px;
  border-radius: 14px;
  font-size: 0.85rem;
  font-weight: 800;
  letter-spacing: 0.02em;
  color: hsl(var(--tono) 90% 78%);
  background: hsl(var(--tono) 80% 55% / 0.16);
  border: 1px solid hsl(var(--tono) 80% 62% / 0.45);
}

.avatar-lg {
  width: 52px;
  height: 52px;
  border-radius: 16px;
  font-size: 1.05rem;
}

.avatar-xs {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  font-size: 0.55rem;
}

/* ---------- Ventas por mesero (turno en curso) ---------- */
.meseros {
  animation: aparecer 0.6s var(--ease) 0.08s both;
}

.meseros .panel-cabecera {
  padding: 0 4px 10px;
}

.meseros .panel-cabecera h2 {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 800;
}

.meseros-scroll {
  display: flex;
  gap: 10px;
  margin: 0 -14px;
  padding: 2px 14px 8px;
  overflow-x: auto;
  scroll-snap-type: x proximity;
  scrollbar-width: none;
  -webkit-overflow-scrolling: touch;
}

.meseros-scroll::-webkit-scrollbar {
  display: none;
}

.mesero-card {
  --tono: 330;
  flex: none;
  scroll-snap-align: start;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
  width: 162px;
  padding: 12px;
  text-align: left;
  color: var(--texto);
  background:
    linear-gradient(160deg, hsl(var(--tono) 80% 55% / 0.16), transparent 70%),
    var(--superficie);
  border: 1px solid hsl(var(--tono) 80% 62% / 0.38);
  border-radius: 20px;
  cursor: pointer;
  transition: transform 0.1s, border-color 0.15s;
  animation: aparecer 0.45s var(--ease) both;
  animation-delay: calc(var(--i) * 60ms);
  -webkit-tap-highlight-color: transparent;
}

.mesero-card:active {
  transform: scale(0.96);
  border-color: hsl(var(--tono) 80% 62% / 0.9);
}

.mesero-card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  width: 100%;
  margin-bottom: 6px;
}

.mesero-card-top-badge {
  padding: 2px 8px;
  border-radius: 999px;
  background: rgba(255, 201, 77, 0.16);
  border: 1px solid rgba(255, 201, 77, 0.45);
  color: var(--oro);
  font-size: 0.68rem;
  font-weight: 800;
}

.mesero-card-nombre {
  display: block;
  max-width: 100%;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
  font-size: 0.92rem;
  font-weight: 700;
}

.mesero-card-total {
  font-size: 1.2rem;
  font-weight: 800;
  line-height: 1.1;
  color: hsl(var(--tono) 90% 78%);
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
}

.mesero-card-sub {
  font-size: 0.72rem;
  color: var(--texto-suave);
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

/* ---------- Panel de productos / historial ---------- */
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

/* Variador (segmentado) */
.segmentado {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 4px;
  margin: 0 0 12px;
  padding: 4px;
  background: var(--superficie-2);
  border: 1px solid var(--borde);
  border-radius: 16px;
}

.segmentado-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 40px;
  padding: 0 10px;
  background: transparent;
  border: none;
  border-radius: 12px;
  color: var(--texto-suave);
  font-size: 0.85rem;
  font-weight: 800;
  cursor: pointer;
  transition: background 0.2s, color 0.2s, box-shadow 0.2s, transform 0.1s;
  -webkit-tap-highlight-color: transparent;
}

.segmentado-btn:active {
  transform: scale(0.97);
}

.segmentado-btn.activo {
  background: linear-gradient(135deg, #ff2a85 0%, #ff5fa2 100%);
  color: #fff;
  box-shadow: 0 4px 14px rgba(255, 42, 133, 0.3);
}

.segmentado-cuenta {
  min-width: 22px;
  padding: 1px 7px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.08);
  font-size: 0.72rem;
  font-variant-numeric: tabular-nums;
}

.segmentado-btn.activo .segmentado-cuenta {
  background: rgba(0, 0, 0, 0.25);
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

/* Historial (panel principal) */
.fila-hist {
  display: grid;
  grid-template-columns: 52px minmax(0, 1fr) auto;
  align-items: center;
  gap: 12px;
  padding: 10px;
  background: var(--superficie-2);
  border-left: 3px solid var(--azul);
  border-radius: 16px;
  animation: aparecer 0.45s var(--ease) both;
  animation-delay: calc(var(--i) * 45ms);
}

.fila-hist-info {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
}

.fila-hist-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  font-size: 0.75rem;
  color: var(--texto-suave);
  font-variant-numeric: tabular-nums;
}

.mesero-link {
  --tono: 330;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  max-width: 100%;
  padding: 2px 9px 2px 3px;
  background: hsl(var(--tono) 80% 55% / 0.14);
  border: 1px solid hsl(var(--tono) 80% 62% / 0.4);
  border-radius: 999px;
  color: hsl(var(--tono) 90% 80%);
  font-size: 0.72rem;
  font-weight: 700;
  cursor: pointer;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
  -webkit-tap-highlight-color: transparent;
}

.mesero-link:active {
  transform: scale(0.96);
}

.fila-hist-der {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  line-height: 1.15;
}

.fila-hist-der strong {
  font-size: 1rem;
  font-weight: 800;
  color: var(--azul);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.fila-hist-der small {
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

.hoja-fondo-mesero {
  z-index: 70;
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

.hoja-etiqueta {
  display: inline-block;
  margin-bottom: 6px;
  padding: 3px 10px;
  border-radius: 999px;
  background: rgba(255, 42, 133, 0.14);
  border: 1px solid rgba(255, 42, 133, 0.4);
  font-size: 0.68rem;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--rosa-claro);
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
  padding: 26px 16px 22px;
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

.neto-duracion {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-top: 8px;
  padding: 5px 12px;
  border-radius: 999px;
  background: rgba(0, 0, 0, 0.22);
  font-size: 0.78rem;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.92);
}

.neto-duracion svg {
  width: 14px;
  height: 14px;
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
}

/* Ingresos − Gastos */
.balance {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);
  align-items: center;
  gap: 8px;
  margin-top: 10px;
  animation: aparecer 0.5s var(--ease) 0.08s both;
}

.balance-item {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
  padding: 12px 14px;
  border-radius: 16px;
  background: var(--superficie-2);
  border: 1px solid var(--borde);
}

.balance-label {
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--texto-suave);
}

.balance-item strong {
  font-size: 1rem;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
}

.balance-ingresos {
  background: rgba(91, 155, 255, 0.08);
  border-color: rgba(91, 155, 255, 0.35);
}

.balance-ingresos strong {
  color: var(--azul);
}

.balance-gastos {
  background: rgba(255, 181, 71, 0.07);
  border-color: rgba(255, 181, 71, 0.35);
}

.balance-gastos strong {
  color: var(--ambar);
}

.balance-signo {
  font-size: 1.3rem;
  font-weight: 800;
  color: var(--texto-suave);
}

/* Bloques (gastos, vendido por producto, meseros, historial) */
.bloque {
  margin-top: 14px;
  padding: 14px 12px 12px;
  background: var(--superficie);
  border: 1px solid var(--borde);
  border-radius: 22px;
}

.bloque-cabecera {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 0 4px 12px;
}

.bloque-cabecera h3 {
  display: flex;
  align-items: center;
  gap: 9px;
  margin: 0;
  font-size: 1rem;
  font-weight: 800;
}

.bloque-cabecera > span {
  min-width: 26px;
  padding: 2px 10px;
  border-radius: 999px;
  background: var(--superficie-2);
  border: 1px solid var(--borde);
  font-size: 0.76rem;
  font-weight: 700;
  text-align: center;
  white-space: nowrap;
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

/* Historial de venta */
.item-venta {
  display: grid;
  grid-template-columns: 46px minmax(0, 1fr) auto;
  align-items: center;
  gap: 12px;
  padding: 10px;
  background: var(--superficie-2);
  border-left: 3px solid var(--azul);
  border-radius: 14px;
  animation: aparecer 0.4s var(--ease) both;
  animation-delay: calc(var(--i) * 40ms + 150ms);
}

.item-venta .item-precio {
  color: var(--azul);
}

.item-venta .item-info small {
  display: block;
  line-height: 1.3;
}

.item-venta .item-cantidad {
  opacity: 0.75;
  font-size: 0.72rem;
}

/* Vendido por producto (ranking) */
.item-ranking {
  display: grid;
  grid-template-columns: 26px 46px minmax(0, 1fr) auto;
  align-items: center;
  gap: 10px;
  padding: 10px;
  background: var(--superficie-2);
  border: 1px solid transparent;
  border-radius: 14px;
  animation: aparecer 0.4s var(--ease) both;
  animation-delay: calc(var(--i) * 40ms + 150ms);
}

.item-ranking-podio {
  border-color: rgba(255, 42, 133, 0.28);
  background:
    linear-gradient(90deg, rgba(255, 42, 133, 0.08), transparent 60%),
    var(--superficie-2);
}

.item-ranking .item-info {
  gap: 8px;
}

.item-cant {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  line-height: 1.1;
}

.item-cant strong {
  font-size: 1.2rem;
  font-weight: 800;
  color: var(--rosa-claro);
  font-variant-numeric: tabular-nums;
}

.item-cant small {
  margin-top: 2px;
  font-size: 0.7rem;
  color: var(--texto-suave);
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

/* Fila de mesero dentro de la factura */
.mesero-fila {
  --tono: 330;
  display: grid;
  grid-template-columns: 26px 40px minmax(0, 1fr) auto 16px;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 10px;
  background: var(--superficie-2);
  border: 1px solid transparent;
  border-radius: 14px;
  color: var(--texto);
  text-align: left;
  cursor: pointer;
  transition: border-color 0.15s, transform 0.1s, background 0.15s;
  animation: aparecer 0.4s var(--ease) both;
  animation-delay: calc(var(--i) * 40ms + 150ms);
  -webkit-tap-highlight-color: transparent;
}

.mesero-fila:active {
  transform: scale(0.985);
  border-color: hsl(var(--tono) 80% 62% / 0.8);
}

@media (hover: hover) {
  .mesero-fila:hover {
    border-color: hsl(var(--tono) 80% 62% / 0.6);
    background: #25212a;
  }
  .mesero-fila:hover .factura-flecha {
    transform: translateX(3px);
    stroke: hsl(var(--tono) 90% 78%);
  }
}

.mesero-fila.item-ranking-podio {
  border-color: hsl(var(--tono) 80% 62% / 0.3);
  background:
    linear-gradient(90deg, hsl(var(--tono) 80% 55% / 0.1), transparent 60%),
    var(--superficie-2);
}

.mesero-fila .item-info {
  gap: 4px;
}

.mesero-fila-total strong {
  font-size: 1rem;
  font-weight: 800;
  color: hsl(var(--tono) 90% 78%);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.mesero-fila .factura-flecha {
  width: 16px;
  height: 16px;
}

.barra-mesero {
  background: linear-gradient(90deg, hsl(var(--tono) 85% 55%), hsl(var(--tono) 90% 72%));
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

/* =====================================================
   Ventana emergente de mesero
   ===================================================== */
.hoja-mesero {
  border-top-color: var(--verde);
  box-shadow: 0 -20px 60px rgba(0, 0, 0, 0.5), 0 -2px 30px rgba(61, 220, 151, 0.14);
}

.mesero-cab {
  --tono: 330;
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.mesero-cab-texto {
  min-width: 0;
}

.mesero-cab-texto h2 {
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.mesero-cab .hoja-etiqueta {
  background: hsl(var(--tono) 80% 55% / 0.14);
  border-color: hsl(var(--tono) 80% 62% / 0.4);
  color: hsl(var(--tono) 90% 80%);
}

/* Pestañas para saltar entre meseros */
.mesero-tabs {
  flex: none;
  display: flex;
  gap: 8px;
  padding: 12px 14px;
  overflow-x: auto;
  border-bottom: 1px solid var(--borde);
  scrollbar-width: none;
  -webkit-overflow-scrolling: touch;
}

.mesero-tabs::-webkit-scrollbar {
  display: none;
}

.mesero-tab {
  --tono: 330;
  flex: none;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 5px 13px 5px 5px;
  background: var(--superficie-2);
  border: 1px solid var(--borde);
  border-radius: 999px;
  color: var(--texto-suave);
  font-size: 0.82rem;
  font-weight: 700;
  white-space: nowrap;
  cursor: pointer;
  transition: background 0.2s, border-color 0.2s, color 0.2s, transform 0.1s;
  -webkit-tap-highlight-color: transparent;
}

.mesero-tab:active {
  transform: scale(0.96);
}

.mesero-tab .avatar {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  font-size: 0.62rem;
}

.mesero-tab.activo {
  color: var(--texto);
  border-color: hsl(var(--tono) 80% 62% / 0.85);
  background: hsl(var(--tono) 80% 55% / 0.18);
}

/* Contenido del mesero */
.mesero-contenido {
  --tono: 330;
}

.mesero-total {
  position: relative;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 22px 16px 18px;
  text-align: center;
  background:
    radial-gradient(300px 140px at 50% 0%, hsl(var(--tono) 90% 70% / 0.28), transparent 70%),
    var(--superficie-2);
  border: 1px solid hsl(var(--tono) 80% 62% / 0.45);
  border-radius: 22px;
}

.mesero-total .neto-label {
  color: var(--texto-suave);
}

.mesero-total-valor {
  font-size: clamp(1.9rem, 9vw, 2.6rem);
  font-weight: 800;
  line-height: 1.1;
  letter-spacing: -0.02em;
  color: var(--texto);
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
}

.mesero-total-valor .moneda {
  color: hsl(var(--tono) 90% 78%);
}

.mesero-pills {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 6px;
  margin-top: 8px;
}

.pill {
  padding: 4px 11px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.08);
  font-size: 0.74rem;
  font-weight: 700;
  color: var(--texto-suave);
}

.pill-destacado {
  background: hsl(var(--tono) 80% 55% / 0.16);
  border-color: hsl(var(--tono) 80% 62% / 0.45);
  color: hsl(var(--tono) 90% 80%);
}

.segmentado-modal {
  margin: 14px 0 12px;
}

.mesero-contenido .segmentado-btn.activo {
  background: linear-gradient(135deg, hsl(var(--tono) 85% 52%), hsl(var(--tono) 85% 62%));
  box-shadow: 0 4px 14px hsl(var(--tono) 85% 52% / 0.3);
}

/* Productos vendidos por el mesero */
.item-prod {
  display: grid;
  grid-template-columns: 46px minmax(0, 1fr) auto;
  align-items: center;
  gap: 12px;
  padding: 10px;
  background: var(--superficie-2);
  border: 1px solid transparent;
  border-radius: 14px;
  animation: aparecer 0.4s var(--ease) both;
  animation-delay: calc(var(--i) * 40ms + 100ms);
}

.item-prod .item-info {
  gap: 8px;
}

.item-prod-der {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  line-height: 1.15;
}

.item-prod-der strong {
  font-size: 1.1rem;
  font-weight: 800;
  color: hsl(var(--tono) 90% 78%);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.item-prod-der small {
  margin-top: 2px;
  font-size: 0.72rem;
  color: var(--texto-suave);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.mesero-contenido .fila-barra-fill {
  background: linear-gradient(90deg, hsl(var(--tono) 85% 55%), hsl(var(--tono) 90% 72%));
}

.mesero-contenido .item-venta {
  border-left-color: hsl(var(--tono) 80% 62%);
}

.mesero-contenido .item-venta .item-precio {
  color: hsl(var(--tono) 90% 78%);
}

/* Navegación anterior / siguiente */
.mesero-pie {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.btn-nav {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
  min-height: 48px;
  padding: 0 14px;
  background: var(--superficie-2);
  border: 1px solid var(--borde);
  border-radius: 14px;
  color: var(--texto);
  font-size: 0.85rem;
  font-weight: 700;
  cursor: pointer;
  transition: transform 0.1s, border-color 0.15s, opacity 0.2s;
  -webkit-tap-highlight-color: transparent;
}

.btn-nav span {
  min-width: 0;
  flex: 1;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.btn-nav-sig {
  justify-content: flex-end;
  text-align: right;
}

.btn-nav svg {
  flex: none;
  width: 18px;
  height: 18px;
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.btn-nav:active:not(:disabled) {
  transform: scale(0.96);
  border-color: var(--verde);
}

.btn-nav:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

/* Deslizar entre meseros */
.desliza-der-enter-active,
.desliza-der-leave-active,
.desliza-izq-enter-active,
.desliza-izq-leave-active {
  transition: opacity 0.18s ease, transform 0.22s var(--ease);
}

.desliza-der-enter-from { opacity: 0; transform: translateX(28px); }
.desliza-der-leave-to { opacity: 0; transform: translateX(-28px); }
.desliza-izq-enter-from { opacity: 0; transform: translateX(-28px); }
.desliza-izq-leave-to { opacity: 0; transform: translateX(28px); }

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
  .balance-item strong {
    font-size: 0.92rem;
  }
  .mesero-fila {
    grid-template-columns: 26px 40px minmax(0, 1fr) auto;
  }
  .mesero-fila .factura-flecha {
    display: none;
  }
  .segmentado-btn {
    font-size: 0.8rem;
    padding: 0 6px;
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
  .fila-hist {
    grid-template-columns: 44px minmax(0, 1fr) auto;
    gap: 8px;
  }
  .item-ranking {
    grid-template-columns: 26px 40px minmax(0, 1fr) auto;
    gap: 8px;
  }
  .item-ranking .item-img {
    width: 40px;
    height: 40px;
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
  .meseros-scroll {
    margin: 0 -24px;
    padding: 2px 24px 8px;
  }
  .mesero-card {
    width: 190px;
  }
  .panel {
    padding: 20px 16px 16px;
  }
  .fila {
    padding: 12px 14px;
    gap: 14px;
  }
  .fila-hist {
    padding: 12px 14px;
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
  /* La ventana del mesero mantiene altura fija para que no "salte" al cambiar de mesero */
  .hoja.hoja-mesero {
    height: min(86dvh, 700px);
    border-top-color: var(--verde);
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