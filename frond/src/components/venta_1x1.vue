<template>
  <div class="ventas">
    <header class="header">
      <div class="barra-top">
        <button class="btn-volver" @click="volver" aria-label="Volver">
          <span class="volver-icono" aria-hidden="true">
            <svg viewBox="0 0 24 24"><path d="M14.5 5.5L8 12l6.5 6.5" /></svg>
          </span>
          <span class="txt-volver">Volver</span>
        </button>

        <div class="turno-info">
          <template v-if="primeraVenta">
            <span class="turno-estado"><i class="punto-vivo"></i> Turno abierto</span>
            <strong class="turno-hora">{{ formatearFecha(primeraVenta) }} · {{ formatearHora(primeraVenta) }}</strong>
          </template>
          <template v-else>
            <span class="turno-estado">Turno nuevo</span>
            <strong class="turno-hora">Sin ventas aún</strong>
          </template>
        </div>

        <button class="btn-cerrar-turno" @click="abrirModalResumen">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" /></svg>
          Finalizar
        </button>
      </div>

      <section class="resumen" aria-label="Resumen de ventas">
        <div class="resumen-total">
          <div class="resumen-total-txt">
            <span class="resumen-label">Venta Final</span>
            <strong class="resumen-valor neto-valor">$ {{ formatearMoneda(gananciaNeta) }}</strong>
          </div>
        </div>
        <div class="resumen-metodos">
          <div class="metodo">
            <span class="metodo-ico">🧾</span>
            <div>
              <small>Venta total</small>
              <strong>$ {{ formatearMoneda(ventaTotal) }}</strong>
            </div>
          </div>
          <div class="metodo">
            <span class="metodo-ico">💸</span>
            <div>
              <small>Gastos</small>
              <strong>$ {{ formatearMoneda(totalGastos) }}</strong>
            </div>
          </div>
        </div>
      </section>

      <div class="acciones-header">
        <button type="button" class="btn-accion btn-ver-vendidos" @click="mostrarVendidos = true">
          <span class="accion-ico" aria-hidden="true">🧾</span>
          <span class="accion-txt">
            <strong>Vendidos</strong>
            <small>{{ unidadesTotales }} {{ unidadesTotales === 1 ? 'unidad' : 'unidades' }}</small>
          </span>
          <span class="accion-badge" aria-hidden="true">{{ ventasRealizadas.length }}</span>
        </button>

        <button type="button" class="btn-accion btn-gastos" @click="mostrarGastosRapidos = true">
          <span class="accion-ico" aria-hidden="true">💸</span>
          <span class="accion-txt">
            <strong>Gastos</strong>
            <small>$ {{ formatearMoneda(totalGastos) }}</small>
          </span>
          <span class="accion-badge" aria-hidden="true">{{ gastos.length }}</span>
        </button>

        <button type="button" class="btn-accion btn-meseros" @click="mostrarMeseros = true">
          <span class="accion-ico" aria-hidden="true">👤</span>
          <span class="accion-txt">
            <strong>Meseros</strong>
            <small>{{ meseros.length }} {{ meseros.length === 1 ? 'mesero' : 'meseros' }}</small>
          </span>
          <span class="accion-badge" aria-hidden="true">{{ meseros.length }}</span>
        </button>
      </div>
    </header>

    <div class="filtros">
      <div class="buscador">
        <svg class="buscador-ico" viewBox="0 0 20 20" aria-hidden="true"><circle cx="9" cy="9" r="6.5" /><path d="M14 14l4 4" /></svg>
        <input
          v-model="busqueda"
          type="search"
          class="input-buscador"
          placeholder="Buscar bebida o producto..."
          aria-label="Buscar producto"
        />
        <button v-if="busqueda" type="button" class="buscador-limpiar" aria-label="Limpiar búsqueda" @click="busqueda = ''">✕</button>
      </div>
      <p class="filtros-info">
        {{ productosFiltrados.length }} {{ productosFiltrados.length === 1 ? 'producto' : 'productos' }}
        <span v-if="busqueda">para “{{ busqueda }}”</span>
        <span v-else>· toca uno para vender</span>
      </p>
    </div>

    <main class="grid-productos">
      <template v-if="cargandoProductos">
        <div v-for="n in 6" :key="'sk' + n" class="card-producto skeleton" aria-hidden="true">
          <div class="card-img"></div>
          <div class="card-info"><span class="sk-linea"></span><span class="sk-linea corta"></span></div>
        </div>
      </template>

      <template v-else>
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
              {{ producto.stock > 0 ? (producto.stock <= 5 ? '⚠ Quedan ' : 'Quedan ') + producto.stock : 'Agotado' }}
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

        <div v-if="productosFiltrados.length === 0" class="sin-resultados">
          <span class="sin-resultados-ico">🔍</span>
          <strong>Sin resultados</strong>
          <span>Prueba con otro nombre o limpia la búsqueda.</span>
        </div>
      </template>
    </main>
    <div v-if="productoSeleccionado" class="overlay" @click.self="cerrarModal">
      <div class="modal" role="dialog" aria-modal="true" @click.stop>
        <div class="modal-handle" aria-hidden="true"></div>
        <div class="modal-header">
          <img :src="productoSeleccionado.imagen" :alt="productoSeleccionado.nombre" class="modal-img" />
          <div class="modal-header-texto">
            <h2 class="modal-titulo">{{ productoSeleccionado.nombre }}</h2>
            <p class="modal-precio">$ {{ formatearMoneda(productoSeleccionado.precio) }} <small>c/u</small></p>
            <p class="modal-sub">Disponibles: <strong>{{ productoSeleccionado.stock }}</strong></p>
          </div>
          <button type="button" class="btn-x" @click="cerrarModal" aria-label="Cerrar">✕</button>
        </div>

        <form class="modal-body" @submit.prevent="finalizarVenta">
          <div class="campo">
            <label>¿Quién vendió? *</label>

            <div v-if="meseros.length" class="meseros-picker" role="radiogroup" aria-label="Mesero">
              <button
                v-for="m in meseros"
                :key="m.id"
                type="button"
                role="radio"
                :aria-checked="meseroSeleccionado === m.id"
                class="mesero-chip"
                :class="{ activo: meseroSeleccionado === m.id }"
                :style="{ '--c': colorMesero(m.id) }"
                @click="meseroSeleccionado = m.id"
              >
                <span class="mesero-avatar">
                  <template v-if="meseroSeleccionado === m.id">✓</template>
                  <template v-else>{{ iniciales(m.nombre) }}</template>
                </span>
                <span class="mesero-chip-nombre">{{ m.nombre }}</span>
              </button>
            </div>

            <div v-else class="sin-meseros-venta">
              <span>Aún no hay meseros registrados. Cierra esta ventana y agrégalos desde el botón “Meseros”.</span>
            </div>

            <span v-if="intentoEnvio && !meseroSeleccionado" class="mensaje-error">
              Selecciona un mesero para continuar.
            </span>
          </div>

          <div class="campo">
            <label for="input-cantidad">Cantidad a vender *</label>
            <div class="control-cantidad">
              <button type="button" class="btn-cant" :disabled="cantidad <= 1" @click="cambiarCantidad(-1)" aria-label="Restar">−</button>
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
              <button type="button" class="btn-cant" :disabled="cantidad >= productoSeleccionado.stock" @click="cambiarCantidad(1)" aria-label="Sumar">+</button>
            </div>

            <div class="rapidas">
              <button
                v-for="n in cantidadesRapidas"
                :key="n"
                type="button"
                class="rapida"
                :class="{ activa: Number(cantidad) === n }"
                @click="cantidad = n"
              >{{ n }}</button>
            </div>

            <span v-if="intentoEnvio && (!cantidad || cantidad < 1)" class="mensaje-error">La cantidad es obligatoria y debe ser mínimo 1.</span>
            <div v-if="excedeStock" class="alerta-roja" role="alert">
              <span aria-hidden="true">⚠️</span>
              <span>No hay tantos productos. Solo {{ productoSeleccionado.stock === 1 ? 'queda 1 disponible' : 'quedan ' + productoSeleccionado.stock + ' disponibles' }}.</span>
            </div>
          </div>

          <div class="total-recibir">
            <div class="total-recibir-txt">
              <span>Debes recibir</span>
              <small>{{ cantidad > 0 ? cantidad : 0 }} × $ {{ formatearMoneda(productoSeleccionado.precio) }}</small>
            </div>
            <strong>$ {{ formatearMoneda(totalAPagar) }}</strong>
          </div>

          <div class="acciones">
            <button type="button" class="btn-sec" @click="cerrarModal">Cancelar</button>
            <button type="submit" class="btn-prim" :disabled="excedeStock">Finalizar venta</button>
          </div>
        </form>
      </div>
    </div>

    <div v-if="mostrarMeseros" class="overlay" @click.self="cerrarMeseros">
      <div class="modal modal-panel modal-meseros" role="dialog" aria-modal="true" aria-labelledby="titulo-meseros" @click.stop>
        <div class="modal-handle" aria-hidden="true"></div>
        <div class="modal-header panel-header">
          <span class="panel-icono" aria-hidden="true">👤</span>
          <div class="modal-header-texto">
            <h2 id="titulo-meseros" class="modal-titulo">Meseros</h2>
            <p class="modal-sub">Agrega o elimina los meseros con los que trabajas</p>
          </div>
          <button type="button" class="btn-x" @click="cerrarMeseros" aria-label="Cerrar">✕</button>
        </div>

        <div class="modal-body">
          <form class="mesero-add" @submit.prevent="agregarMesero">
            <input
              v-model="nuevoMesero"
              type="text"
              class="input-texto"
              placeholder="Nombre del mesero"
              maxlength="40"
              autocomplete="off"
              aria-label="Nombre del mesero"
            />
            <button type="submit" class="mesero-add-btn" aria-label="Agregar mesero">+</button>
          </form>
          <span v-if="errorMesero" class="mensaje-error mesero-error">{{ errorMesero }}</span>

          <div v-if="meseros.length > 0" class="lista-scroll lista-alta">
            <div v-for="m in meseros" :key="m.id" class="mesero-fila" :style="{ '--c': colorMesero(m.id) }">
              <span class="mesero-avatar mesero-avatar-lg">{{ iniciales(m.nombre) }}</span>
              <div class="mesero-datos">
                <strong>{{ m.nombre }}</strong>
                <small v-if="statsMesero[m.nombre]">
                  {{ statsMesero[m.nombre].ventas }} {{ statsMesero[m.nombre].ventas === 1 ? 'venta' : 'ventas' }}
                  · $ {{ formatearMoneda(statsMesero[m.nombre].total) }}
                </small>
                <small v-else>Sin ventas en este turno</small>
              </div>
              <button type="button" class="mesero-quitar" @click="eliminarMesero(m.id)" :aria-label="'Eliminar ' + m.nombre">
                <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 002 2h6a2 2 0 002-2l1-12M9 7V4h6v3" /></svg>
              </button>
            </div>
          </div>
          <p v-else class="sin-ventas">
            <span class="sin-ventas-ico">👤</span>
            Aún no tienes meseros. Escribe un nombre arriba y toca +.
          </p>

          <button type="button" class="btn-sec btn-ancho" @click="cerrarMeseros">Listo</button>
        </div>
      </div>
    </div>
    <div v-if="mostrarVendidos" class="overlay" @click.self="mostrarVendidos = false">
      <div class="modal modal-panel modal-vendidos" role="dialog" aria-modal="true" aria-labelledby="titulo-vendidos" @click.stop>
        <div class="modal-handle" aria-hidden="true"></div>
        <div class="modal-header panel-header">
          <span class="panel-icono panel-icono-venta" aria-hidden="true">🧾</span>
          <div class="modal-header-texto">
            <h2 id="titulo-vendidos" class="modal-titulo">Productos vendidos</h2>
            <p class="modal-sub">Lo que has vendido en este turno</p>
          </div>
          <button type="button" class="btn-x" @click="mostrarVendidos = false" aria-label="Cerrar">✕</button>
        </div>

        <div class="modal-body">
          <div class="vend-hero">
            <span class="vend-hero-label">Total vendido</span>
            <strong class="vend-hero-valor">$ {{ formatearMoneda(ventaTotal) }}</strong>
            <div class="vend-chips">
              <span class="vend-chip"><b>{{ ventasRealizadas.length }}</b> {{ ventasRealizadas.length === 1 ? 'venta' : 'ventas' }}</span>
              <span class="vend-chip"><b>{{ unidadesTotales }}</b> {{ unidadesTotales === 1 ? 'unidad' : 'unidades' }}</span>
              <span class="vend-chip"><b>{{ resumenPorProducto.length }}</b> {{ resumenPorProducto.length === 1 ? 'producto' : 'productos' }}</span>
            </div>
          </div>

          <div v-if="resumenOrdenado.length === 0" class="sin-ventas">
            <span class="sin-ventas-ico">🛒</span>
            Aún no hay ventas. Toca un producto para registrar la primera.
          </div>
          <div v-else class="vend-lista-wrap">
            <span class="subtitulo">Lo más vendido primero</span>
            <div class="lista-scroll lista-alta">
              <div v-for="(item, i) in resumenOrdenado" :key="item.nombre" class="vend-fila" :class="{ top: i === 0 }">
                <div class="vend-img-wrap">
                  <img :src="item.imagen" :alt="item.nombre" class="vend-img" />
                  <span class="vend-rank" aria-hidden="true">{{ i + 1 }}</span>
                </div>
                <div class="vend-info">
                  <span class="vend-nombre">{{ item.nombre }}</span>
                  <span class="vend-meta">
                    <span class="vend-cant">{{ item.cantidadTotal }} und</span>
                    <span class="vend-pct">{{ item.porcentaje }}% del total</span>
                  </span>
                </div>
                <span class="vend-subtotal">$ {{ formatearMoneda(item.subtotal) }}</span>
                <span class="vend-barra" aria-hidden="true"><i :style="{ width: item.porcentaje + '%' }"></i></span>
              </div>
            </div>
          </div>

          <button type="button" class="btn-sec btn-ancho" @click="mostrarVendidos = false">Cerrar</button>
        </div>
      </div>
    </div>

    <div v-if="mostrarGastosRapidos" class="overlay" @click.self="cerrarGastosRapidos">
      <div class="modal modal-panel modal-gastos-rapidos" role="dialog" aria-modal="true" aria-labelledby="titulo-gastos" @click.stop>
        <div class="modal-handle" aria-hidden="true"></div>
        <div class="modal-header panel-header">
          <span class="panel-icono panel-icono-gasto" aria-hidden="true">💸</span>
          <div class="modal-header-texto">
            <h2 id="titulo-gastos" class="modal-titulo">Gastos del turno</h2>
            <p class="modal-sub">Anota lo que se gastó. Puedes agregar todos los que quieras.</p>
          </div>
          <button type="button" class="btn-x" @click="cerrarGastosRapidos" aria-label="Cerrar">✕</button>
        </div>

        <div class="modal-body">
          <form class="gasto-form gasto-form-card" @submit.prevent="agregarGasto">
            <div class="gasto-campos">
              <div class="campo">
                <label for="gr-concepto">Gasto</label>
                <input id="gr-concepto" v-model="gastoConcepto" type="text" class="input-texto" placeholder="Ej: Hielo, gas, propina" maxlength="40" autocomplete="off" />
              </div>
              <div class="campo">
                <label for="gr-precio">Precio</label>
                <input id="gr-precio" :value="gastoPrecio" type="text" inputmode="numeric" autocomplete="off" class="input-texto" placeholder="0" @input="formatearPrecioGasto" />
              </div>
            </div>
            <span v-if="errorGasto" class="mensaje-error">{{ errorGasto }}</span>
            <button type="submit" class="btn-agregar">+ Agregar gasto</button>
          </form>

          <div v-if="gastos.length > 0" ref="listaGastos" class="lista-scroll lista-gastos">
            <div v-for="g in gastos" :key="g.id" class="gasto-fila">
              <span class="gasto-punto" aria-hidden="true"></span>
              <span class="gasto-nombre">{{ nombreGasto(g) }}</span>
              <span class="gasto-precio">$ {{ formatearMoneda(g.precio) }}</span>
              <button
                v-if="!esMenaje(g) && !esTurnos(g) && !esShows(g) && !esCoronita(g) && !esTrago(g)"
                type="button"
                class="gasto-quitar"
                @click="quitarGasto(g)"
                aria-label="Quitar gasto"
              >✕</button>
            </div>
          </div>
          <p v-else class="sin-ventas">
            <span class="sin-ventas-ico">🧾</span>
            Aún no hay gastos en este turno.
          </p>

          <div class="total-recibir total-gastos">
            <div class="total-recibir-txt">
              <span>Total gastos</span>
              <small>{{ gastos.length }} {{ gastos.length === 1 ? 'gasto' : 'gastos' }}</small>
            </div>
            <strong>$ {{ formatearMoneda(totalGastos) }}</strong>
          </div>

          <button type="button" class="btn-sec btn-ancho" @click="cerrarGastosRapidos">Listo</button>
        </div>
      </div>
    </div>
    <div v-if="mostrarResumenFinal" class="overlay" @click.self="cerrarModalResumen">
      <div class="modal" role="dialog" aria-modal="true" aria-labelledby="titulo-resumen" @click.stop>
        <div class="modal-handle" aria-hidden="true"></div>
        <div class="pasos" aria-hidden="true">
          <span class="paso activo"></span>
          <span class="paso"></span>
          <span class="paso"></span>
        </div>

        <div class="modal-header">
          <div class="modal-header-texto">
            <h2 id="titulo-resumen" class="modal-titulo">Resumen del turno</h2>
            <p class="modal-sub">Revisa lo vendido antes de continuar con los gastos.</p>
          </div>
          <button type="button" class="btn-x" @click="cerrarModalResumen" aria-label="Cerrar">✕</button>
        </div>

        <div class="modal-body">
          <dl class="datos-turno">
            <div class="dato"><dt>Inicio</dt><dd>{{ formatearFechaHora(primeraVenta) }}</dd></div>
            <div class="dato"><dt>Fin</dt><dd>{{ formatearFechaHora(horaFin) }}</dd></div>
            <div class="dato"><dt>Ventas</dt><dd>{{ ventasRealizadas.length }}</dd></div>
            <div class="dato"><dt>Unidades</dt><dd>{{ unidadesTotales }}</dd></div>
          </dl>

          <div class="total-hero">
            <span class="total-hero-label">Venta total</span>
            <strong class="total-hero-valor">$ {{ formatearMoneda(ventaTotal) }}</strong>
            <span class="total-hero-sub">Todo en efectivo</span>
          </div>

          <div v-if="resumenOrdenado.length === 0" class="sin-ventas">
            <span class="sin-ventas-ico">🛒</span>
            No registraste ventas en este turno.
          </div>
          <div v-else>
            <span class="subtitulo">Productos vendidos</span>
            <div class="lista-scroll">
              <div v-for="item in resumenOrdenado" :key="item.nombre" class="fila-resumen">
                <img :src="item.imagen" :alt="item.nombre" class="fila-img" />
                <span class="fila-nombre">{{ item.nombre }}</span>
                <span class="fila-cant">{{ item.cantidadTotal }} und</span>
                <span class="fila-subtotal">$ {{ formatearMoneda(item.subtotal) }}</span>
              </div>
            </div>
          </div>

          <div class="acciones">
            <button type="button" class="btn-sec" @click="cerrarModalResumen">Volver</button>
            <button type="button" class="btn-prim" @click="continuarAGastos">Continuar</button>
          </div>
        </div>
      </div>
    </div>

    <div v-if="mostrarGastos" class="overlay" @click.self="volverAlResumen">
      <div class="modal modal-panel modal-gastos-rapidos" role="dialog" aria-modal="true" aria-labelledby="titulo-gastos-cierre" @click.stop>
        <div class="modal-handle" aria-hidden="true"></div>
        <div class="pasos" aria-hidden="true">
          <span class="paso hecho"></span>
          <span class="paso activo"></span>
          <span class="paso"></span>
        </div>

        <div class="modal-header panel-header">
          <span class="panel-icono panel-icono-gasto" aria-hidden="true">💸</span>
          <div class="modal-header-texto">
            <h2 id="titulo-gastos-cierre" class="modal-titulo">Gastos del turno</h2>
            <p class="modal-sub">Agrega los gastos que falten y cierra el turno.</p>
          </div>
          <button type="button" class="btn-x" @click="volverAlResumen" aria-label="Volver al resumen">✕</button>
        </div>

        <div class="modal-body">
          <form class="gasto-form gasto-form-card" @submit.prevent="agregarGasto">
            <div class="gasto-campos">
              <div class="campo">
                <label for="g2-concepto">Gasto</label>
                <input id="g2-concepto" v-model="gastoConcepto" type="text" class="input-texto" placeholder="Ej: Hielo, gas, propina" maxlength="40" autocomplete="off" />
              </div>
              <div class="campo">
                <label for="g2-precio">Precio</label>
                <input id="g2-precio" :value="gastoPrecio" type="text" inputmode="numeric" autocomplete="off" class="input-texto" placeholder="0" @input="formatearPrecioGasto" />
              </div>
            </div>
            <span v-if="errorGasto" class="mensaje-error">{{ errorGasto }}</span>
            <button type="submit" class="btn-agregar">+ Agregar gasto</button>
          </form>

          <div v-if="intentoFinalizarGastos && gastoPendiente" class="alerta-roja" role="alert">
            <span aria-hidden="true">⚠️</span>
            <span>Tienes un gasto sin agregar. Toca “Agregar gasto” o bórralo para poder cerrar el turno.</span>
          </div>

          <div v-if="gastos.length > 0" ref="listaGastos2" class="lista-scroll lista-gastos">
            <div v-for="g in gastos" :key="g.id" class="gasto-fila">
              <span class="gasto-punto" aria-hidden="true"></span>
              <span class="gasto-nombre">{{ nombreGasto(g) }}</span>
              <span class="gasto-precio">$ {{ formatearMoneda(g.precio) }}</span>
              <button
                v-if="!esMenaje(g) && !esTurnos(g) && !esShows(g) && !esCoronita(g) && !esTrago(g)"
                type="button"
                class="gasto-quitar"
                @click="quitarGasto(g)"
                aria-label="Quitar gasto"
              >✕</button>
            </div>
          </div>
          <p v-else class="sin-ventas">
            <span class="sin-ventas-ico">🧾</span>
            Aún no hay gastos en este turno.
          </p>

          <div class="total-recibir total-gastos">
            <div class="total-recibir-txt">
              <span>Total gastos</span>
              <small>{{ gastos.length }} {{ gastos.length === 1 ? 'gasto' : 'gastos' }}</small>
            </div>
            <strong>$ {{ formatearMoneda(totalGastos) }}</strong>
          </div>

          <div class="total-recibir">
            <div class="total-recibir-txt">
              <span>Total final</span>
              <small>Ventas − gastos</small>
            </div>
            <strong>$ {{ formatearMoneda(gananciaNeta) }}</strong>
          </div>

          <div class="acciones">
            <button type="button" class="btn-sec" @click="volverAlResumen">Atrás</button>
            <button type="button" class="btn-prim" :disabled="cerrandoTurno" @click="finalizarVentaTotal">
              {{ cerrandoTurno ? 'Cerrando...' : 'Cerrar turno' }}
            </button>
          </div>
        </div>
      </div>
    </div>
    <div v-if="mostrarFactura" class="overlay">
      <div class="modal modal-factura" role="dialog" aria-modal="true" aria-labelledby="titulo-factura" @click.stop>
        <div class="factura">
          <div class="factura-cabecera">
            <span class="factura-sello" aria-hidden="true">
              <svg viewBox="0 0 24 24" class="sello-check"><path d="M5 12.5l4.5 4.5L19 7.5" /></svg>
            </span>
            <div>
              <h2 id="titulo-factura" class="factura-titulo">Turno cerrado</h2>
              <span class="factura-num">{{ formatearFechaHora(primeraVenta) }} → {{ formatearFechaHora(horaFin) }}</span>
            </div>
          </div>

          <div class="factura-cuerpo">
            <section class="fac-bloque bloque-resultado">
              <h3 class="fac-h">Resultado final</h3>
              <div class="fac-cuenta">
                <div class="fac-cuenta-fila"><span>Venta total</span><span>$ {{ formatearMoneda(ventaTotal) }}</span></div>
                <div class="fac-cuenta-fila resta"><span>Gastos</span><span>− $ {{ formatearMoneda(totalGastos) }}</span></div>
                <div class="fac-cuenta-fila neto"><span>Total final</span><span>$ {{ formatearMoneda(gananciaNeta) }}</span></div>
              </div>
            </section>

            <section v-if="resumenMujeres" class="fac-bloque bloque-sobras">
              <h3 class="fac-h">Fichas que sobraron</h3>
              <p v-if="!huboSobras" class="sin-ventas">No sobró ninguna ficha.</p>
              <div v-else class="fac-cuenta">
                <div v-if="resumenMujeres.shows?.sobraron" class="fac-cuenta-fila">
                  <span>{{ resumenMujeres.shows.sobraron }} {{ resumenMujeres.shows.sobraron === 1 ? 'show' : 'shows' }}</span>
                  <span>$ {{ formatearMoneda(resumenMujeres.shows.dinero_sobro) }}</span>
                </div>
                <div v-if="resumenMujeres.coronitas?.sobraron" class="fac-cuenta-fila">
                  <span>{{ resumenMujeres.coronitas.sobraron }} {{ resumenMujeres.coronitas.sobraron === 1 ? 'coronita' : 'coronitas' }}</span>
                  <span>$ {{ formatearMoneda(resumenMujeres.coronitas.dinero_sobro) }}</span>
                </div>
                <div v-if="resumenMujeres.trago?.sobro" class="fac-cuenta-fila">
                  <span>Fichas de trago</span>
                  <span>$ {{ formatearMoneda(resumenMujeres.trago.sobro) }}</span>
                </div>
                <div class="fac-cuenta-fila neto">
                  <span>Total que sobró</span>
                  <span>$ {{ formatearMoneda(resumenMujeres.total_sobro) }}</span>
                </div>
              </div>
            </section>

            <section class="fac-bloque bloque-ventas">
              <h3 class="fac-h">
                Ventas
                <span class="fac-h-sub">{{ ventasRealizadas.length }} {{ ventasRealizadas.length === 1 ? 'venta' : 'ventas' }} · {{ unidadesTotales }} {{ unidadesTotales === 1 ? 'unidad' : 'unidades' }}</span>
              </h3>
              <div v-if="resumenOrdenado.length === 0" class="sin-ventas">Sin ventas en este turno.</div>
              <div v-else class="lista-scroll fac-lista">
                <div v-for="item in resumenOrdenado" :key="item.nombre" class="fila-resumen">
                  <img :src="item.imagen" :alt="item.nombre" class="fila-img" />
                  <span class="fila-nombre">{{ item.nombre }}</span>
                  <span class="fila-cant">{{ item.cantidadTotal }} und</span>
                  <span class="fila-subtotal">$ {{ formatearMoneda(item.subtotal) }}</span>
                </div>
              </div>
            </section>

            <section v-if="resumenMujeres" class="fac-bloque bloque-mujeres">
              <h3 class="fac-h">
                Mujeres
                <span class="fac-h-sub">{{ resumenMujeres.mujeres }} {{ resumenMujeres.mujeres === 1 ? 'mujer' : 'mujeres' }} · {{ resumenMujeres.pagadas }} pagadas</span>
              </h3>
              <p v-if="!resumenMujeres.personas?.length" class="sin-ventas">Nadie trabajó esta noche.</p>
              <div v-else class="fac-mujeres">
                <article v-for="p in resumenMujeres.personas" :key="p.id" class="fac-mujer">
                  <div class="fac-mujer-top">
                    <strong>{{ p.nombre }}</strong>
                    <span class="fac-pill" :class="p.pagada ? 'fac-pill-ok' : 'fac-pill-trabaja'">{{ textoEstadoMujer(p) }}</span>
                  </div>
                  <div class="fac-mini"><span>Turno</span><strong>$ {{ formatearMoneda(p.valor_turno) }}</strong></div>
                  <div v-if="p.shows" class="fac-mini"><span>{{ p.shows }} {{ p.shows === 1 ? 'show' : 'shows' }}</span><strong>$ {{ formatearMoneda(p.shows_dinero) }}</strong></div>
                  <div v-if="p.coronitas" class="fac-mini"><span>{{ p.coronitas }} {{ p.coronitas === 1 ? 'coronita' : 'coronitas' }}</span><strong>$ {{ formatearMoneda(p.coronitas_dinero) }}</strong></div>
                  <div v-if="p.trago" class="fac-mini"><span>Trago</span><strong>$ {{ formatearMoneda(p.trago) }}</strong></div>
                  <div v-if="p.ratos_total" class="fac-mini"><span>Ratos</span><strong>$ {{ formatearMoneda(p.ratos_total) }}</strong></div>
                  <div v-for="(r, i) in p.ratos" :key="p.id + '-r-' + i" class="fac-rato">
                    {{ r.minutos }} min · cobró $ {{ formatearMoneda(r.valor) }} · {{ r.piezas }} {{ r.piezas === 1 ? 'pieza' : 'piezas' }} · queda $ {{ formatearMoneda(r.queda) }}
                  </div>
                  <div class="fac-mini fac-mini-total"><span>Total de la noche</span><strong>$ {{ formatearMoneda(p.total) }}</strong></div>
                </article>
              </div>
            </section>

            <section class="fac-bloque bloque-gastos">
              <h3 class="fac-h">Gastos</h3>
              <div v-if="gastos.length === 0" class="sin-ventas">Sin gastos en este turno.</div>
              <template v-else>
                <div class="lista-scroll fac-lista-gastos">
                  <div v-for="g in gastos" :key="g.id" class="fac-gasto">
                    <span class="gasto-nombre">{{ nombreGasto(g) }}</span>
                    <span class="gasto-precio">$ {{ formatearMoneda(g.precio) }}</span>
                  </div>
                </div>
                <div class="fac-suma"><span>Total gastos</span><strong>$ {{ formatearMoneda(totalGastos) }}</strong></div>
              </template>
            </section>
          </div>
        </div>

        <button type="button" class="btn-prim btn-ancho btn-salir" @click="salir">Salir</button>
      </div>
    </div>

    <Transition name="toast" mode="out-in">
      <div v-if="toast" :key="toast.id" class="toast" role="status" aria-live="polite">
        <div class="toast-icono">
          <svg viewBox="0 0 24 24" class="toast-check" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" /></svg>
        </div>
        <div class="toast-texto">
          <strong>¡Venta exitosa!</strong>
          <span>{{ toast.cantidad }}× {{ toast.producto }}</span>
          <span class="toast-detalle">$ {{ formatearMoneda(toast.total) }}</span>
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
const cerrandoTurno = ref(false)
const productos = ref([])
const cargandoProductos = ref(true)
const turnoId = ref(null)
const busqueda = ref('')
const productoSeleccionado = ref(null)
const cantidad = ref(1)
const intentoEnvio = ref(false)
const mostrarResumenFinal = ref(false)
const primeraVenta = ref(null)
const horaFin = ref(null)
const toast = ref(null)
const mostrarGastos = ref(false)
const mostrarFactura = ref(false)
const resumenMujeres = ref(null)
const mostrarVendidos = ref(false)
const mostrarGastosRapidos = ref(false)
const gastos = ref([])
const gastoConcepto = ref('')
const gastoPrecio = ref('')
const listaGastos = ref(null)
const listaGastos2 = ref(null)
const errorGasto = ref('')
const intentoFinalizarGastos = ref(false)
let toastTimer = null

const ventasRealizadas = ref([])
const totalVenta = ref(0)

const swalOscuro = {
  background: '#1c1c1c',
  color: '#ffffff',
  confirmButtonColor: '#ff2a85',
  cancelButtonColor: '#2e2e2e'
}

const esMenaje = (gasto) => {
  const c = String(gasto?.concepto || '').trim().toLowerCase()
  return c === 'agua' || c === 'menaje'
}
const esTurnos = (gasto) => {
  const c = String(gasto?.concepto || '').trim().toLowerCase()
  return c === 'turnos' || c === 'turnos mujeres' || c === 'turno mujeres' || c === 'turnos de mujeres'
}
const esShows = (gasto) => String(gasto?.concepto || '').trim().toLowerCase() === 'shows'
const nombreGasto = (gasto) => {
  const c = String(gasto?.concepto || '').trim().toLowerCase()
  if (c === 'agua' || c === 'menaje') return 'Menaje'
  return gasto.concepto
}
const esCoronita = (gasto) => String(gasto?.concepto || '').trim().toLowerCase().startsWith('fichas de coronita')
const esTrago = (gasto) => String(gasto?.concepto || '').trim().toLowerCase().startsWith('fichas de trago')
const meseros = ref([])
const mostrarMeseros = ref(false)
const nuevoMesero = ref('')
const meseroSeleccionado = ref(null)
const errorMesero = ref('')

const paletaMeseros = ['#ff2a85', '#1570ef', '#3ddc97', '#ff7a59', '#a855f7', '#f5b301', '#06b6d4']

const colorMesero = (id) => {
  const s = String(id)
  let h = 0
  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0
  return paletaMeseros[h % paletaMeseros.length]
}

const iniciales = (nombre) =>
  String(nombre || '?').trim().split(/\s+/).slice(0, 2).map(p => p[0]).join('').toUpperCase()

const statsMesero = computed(() => {
  const mapa = {}
  for (const v of ventasRealizadas.value) {
    if (!v.mesero_nombre) continue
    if (!mapa[v.mesero_nombre]) mapa[v.mesero_nombre] = { ventas: 0, total: 0 }
    mapa[v.mesero_nombre].ventas++
    mapa[v.mesero_nombre].total += v.total
  }
  return mapa
})

const cargarMeseros = async () => {
  try {
    const res = await axios.get(`${API_BASE_URL}/venta_1x1/meseros/${adminStore.id}`)
    meseros.value = res.data || []
  } catch (e) {
    console.error('Error cargando meseros', e)
  }
}

const agregarMesero = async () => {
  const nombre = nuevoMesero.value.trim()
  if (!nombre) {
    errorMesero.value = 'Escribe el nombre del mesero'
    return
  }
  if (meseros.value.some(m => m.nombre.toLowerCase() === nombre.toLowerCase())) {
    errorMesero.value = 'Ese mesero ya existe'
    return
  }
  try {
    const res = await axios.post(`${API_BASE_URL}/venta_1x1/meseros`, {
      administrador_id: adminStore.id,
      nombre
    })
    meseros.value.push(res.data)
    nuevoMesero.value = ''
    errorMesero.value = ''
  } catch (e) {
    errorMesero.value = e.response?.data?.detail || 'No se pudo agregar'
  }
}

const eliminarMesero = async (id) => {
  const { isConfirmed } = await Swal.fire({
    icon: 'warning',
    title: '¿Eliminar mesero?',
    text: 'Este mesero ya no aparecerá al vender.',
    showCancelButton: true,
    confirmButtonText: 'Sí, eliminar',
    cancelButtonText: 'Cancelar',
    reverseButtons: true,
    focusCancel: true,
    ...swalOscuro
  })
  if (!isConfirmed) return

  try {
    await axios.delete(`${API_BASE_URL}/venta_1x1/meseros/${id}`)
    meseros.value = meseros.value.filter(m => m.id !== id)
    if (meseroSeleccionado.value === id) meseroSeleccionado.value = null
  } catch (e) {
    Swal.fire({
      icon: 'error',
      title: 'Error',
      text: 'No se pudo eliminar el mesero',
      ...swalOscuro
    })
  }
}

const cerrarMeseros = () => {
  mostrarMeseros.value = false
  errorMesero.value = ''
  nuevoMesero.value = ''
}

const ventaTotal = computed(() => totalVenta.value)
const gastoPendiente = computed(() => gastoConcepto.value.trim() !== '' || String(gastoPrecio.value) !== '')
const totalGastos = computed(() => gastos.value.reduce((suma, g) => suma + g.precio, 0))
const gananciaNeta = computed(() => ventaTotal.value - totalGastos.value)
const unidadesTotales = computed(() => ventasRealizadas.value.reduce((suma, v) => suma + v.cantidad, 0))

const cantidadesRapidas = computed(() => {
  const max = productoSeleccionado.value ? productoSeleccionado.value.stock : 0
  return [1, 2, 3, 5, 10].filter(n => n <= max)
})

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

const resumenOrdenado = computed(() => {
  const total = ventaTotal.value
  return [...resumenPorProducto.value]
    .sort((a, b) => b.cantidadTotal - a.cantidadTotal || b.subtotal - a.subtotal)
    .map(item => ({
      ...item,
      porcentaje: total > 0 ? Math.max(1, Math.round((item.subtotal / total) * 100)) : 0
    }))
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

const formatearMoneda = (valor) => new Intl.NumberFormat('es-CO').format(valor)
const formatearHora = (d) => d ? new Intl.DateTimeFormat('es-CO', { hour: 'numeric', minute: '2-digit', hour12: true }).format(d) : '—'
const formatearFecha = (d) => d ? new Intl.DateTimeFormat('es-CO', { weekday: 'short', day: 'numeric', month: 'short' }).format(d) : ''
const formatearFechaHora = (d) => d
  ? new Intl.DateTimeFormat('es-CO', { day: 'numeric', month: 'short', year: 'numeric', hour: 'numeric', minute: '2-digit', hour12: true }).format(d)
  : '—'

const escaparHtml = (texto) =>
  String(texto).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]))

const huboSobras = computed(() => {
  const r = resumenMujeres.value
  if (!r) return false
  return (r.shows?.sobraron || 0) > 0 || (r.coronitas?.sobraron || 0) > 0 || (r.trago?.sobro || 0) > 0
})

const textoEstadoMujer = (p) => {
  if (p?.pagada || p?.estado === 'pagado') return 'Pagada'
  if (p?.estado === 'activo') return 'En turno'
  return 'Cerrada'
}

const mensajeError = (e, fallback) => {
  const d = e?.response?.data?.detail
  if (typeof d === 'string' && d.trim()) return d
  if (Array.isArray(d)) return d.map((x) => x?.msg || '').filter(Boolean).join(' ') || fallback
  return fallback
}

const obtenerImagenProducto = (productoId) => {
  const prod = productos.value.find(p => p.id === productoId)
  return prod?.imagen || 'https://via.placeholder.com/150'
}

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
    const res = await axios.get(`${API_BASE_URL}/venta_1x1/turno_abierto/${adminStore.bar_id}/${adminStore.id}`)
    if (res.data.existe) {
      turnoId.value = res.data.turno_id
      totalVenta.value = (res.data.total_efectivo || 0) + (res.data.total_transferencia || 0)
      primeraVenta.value = res.data.fecha_inicio ? new Date(res.data.fecha_inicio) : null
      ventasRealizadas.value = (res.data.ventas || []).map(v => ({
        id: v.id,
        producto: v.nombre_producto,
        imagen: obtenerImagenProducto(v.producto_id),
        cantidad: v.cantidad,
        total: v.subtotal,
        producto_id: v.producto_id,
        mesero_nombre: v.mesero_nombre || null
      }))
      gastos.value = (res.data.gastos || []).map(g => ({
        id: g.id,
        concepto: g.concepto,
        precio: g.precio
      }))
      if (res.data.aviso) {
        await Swal.fire({
          icon: 'info',
          title: 'Cálculo de agua',
          text: res.data.aviso,
          ...swalOscuro
        })
      }
    } else if (res.data.aviso) {
      await Swal.fire({
        icon: 'info',
        title: 'Cálculo de agua',
        text: res.data.aviso,
        ...swalOscuro
      })
    }
  } catch (e) {
    console.error('Error cargando turno abierto:', e)
    Swal.fire({
      icon: 'error',
      title: 'No cargó el turno',
      text: e.response?.data?.detail || 'Revisa la terminal del backend',
      ...swalOscuro
    })
  }
}

watch(
  [productoSeleccionado, mostrarResumenFinal, mostrarGastos, mostrarFactura, mostrarVendidos, mostrarGastosRapidos, mostrarMeseros],
  (abiertos) => {
    document.body.style.overflow = abiertos.some(Boolean) ? 'hidden' : ''
  }
)

onBeforeUnmount(() => {
  document.body.style.overflow = ''
  clearTimeout(toastTimer)
})

onMounted(async () => {
  try {
    const ping = await axios.get(`${API_BASE_URL}/venta_1x1/ping`)
    console.log('PING BACKEND', ping.data)
  } catch (e) {
    Swal.fire({
      icon: 'error',
      title: 'El backend no tiene el código nuevo',
      text: 'No respondió /venta_1x1/ping. Cierra uvicorn con Ctrl+C y ábrelo otra vez dentro de la carpeta bar_backend.',
      ...swalOscuro
    })
  }
  await cargarProductos()
  await cargarTurnoAbierto()
  await cargarMeseros()
})

const mostrarToast = (datos) => {
  clearTimeout(toastTimer)
  toast.value = { id: Date.now(), ...datos }
  toastTimer = setTimeout(() => { toast.value = null }, 2800)
}

const abrirModalVenta = (producto) => {
  productoSeleccionado.value = producto
  cantidad.value = 1
  intentoEnvio.value = false
  meseroSeleccionado.value = null
}

const cerrarModal = () => {
  productoSeleccionado.value = null
  cantidad.value = 1
  intentoEnvio.value = false
  meseroSeleccionado.value = null
}

const cerrarGastosRapidos = () => {
  mostrarGastosRapidos.value = false
  errorGasto.value = ''
}

const cambiarCantidad = (delta) => {
  const nueva = (Number(cantidad.value) || 0) + delta
  const max = productoSeleccionado.value ? productoSeleccionado.value.stock : Infinity
  if (nueva >= 1 && nueva <= max) cantidad.value = nueva
}

const finalizarVenta = async () => {
  intentoEnvio.value = true
  const cantidadValida = cantidad.value && Number(cantidad.value) >= 1 && !excedeStock.value
  if (!cantidadValida) return

  const mesero = meseros.value.find(m => m.id === meseroSeleccionado.value)
  if (!mesero) return

  const montoVenta = totalAPagar.value

  if (!turnoId.value) {
    try {
      const resTurno = await axios.post(`${API_BASE_URL}/venta_1x1/iniciar_turno`, {
        bar_id: adminStore.bar_id,
        administrador_id: adminStore.id
      })
      turnoId.value = resTurno.data.turno_id
      if (!primeraVenta.value) primeraVenta.value = new Date()
    } catch (e) {
      Swal.fire({ icon: 'error', title: 'Error', text: 'No se pudo iniciar el turno', ...swalOscuro })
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
      metodo_pago: 'efectivo',
      mesero_id: mesero.id,
      mesero_nombre: mesero.nombre
    })

    const prod = productos.value.find(p => p.id === productoSeleccionado.value.id)
    if (prod) prod.stock = res.data.stock_restante ?? Math.max(0, prod.stock - Number(cantidad.value))

    totalVenta.value += montoVenta

    ventasRealizadas.value.push({
      id: Date.now(),
      hora: new Date(),
      producto: productoSeleccionado.value.nombre,
      imagen: productoSeleccionado.value.imagen,
      cantidad: Number(cantidad.value),
      total: montoVenta,
      producto_id: productoSeleccionado.value.id,
      mesero_nombre: mesero.nombre
    })

    if (res.data.agua) {
      const a = res.data.agua
      const prodAgua = productos.value.find(p => p.id === a.producto_id)
      if (prodAgua) prodAgua.stock = a.stock_restante

      totalVenta.value += Number(a.subtotal || 0)
      ventasRealizadas.value.push({
        id: a.venta_id || Date.now(),
        hora: new Date(),
        producto: a.nombre || 'agua',
        imagen: a.imagen || prodAgua?.imagen,
        cantidad: Number(a.cantidad),
        total: Number(a.subtotal || 0),
        producto_id: a.producto_id,
        mesero_nombre: a.mesero_nombre
      })

      if (a.gasto) {
        const i = gastos.value.findIndex(g => String(g.concepto || '').trim().toLowerCase() === 'agua')
        const fila = { id: a.gasto.id, concepto: 'Agua', precio: Number(a.gasto.precio || 0) }
        if (i >= 0) gastos.value[i] = fila
        else gastos.value.push(fila)
      }
    }

    mostrarToast({
      producto: res.data.agua
        ? `${productoSeleccionado.value.nombre} + ${res.data.agua.nombre}`
        : productoSeleccionado.value.nombre,
      cantidad: Number(cantidad.value),
      total: montoVenta + Number(res.data.agua?.subtotal || 0)
    })

    cerrarModal()
  } catch (error) {
    Swal.fire({
      icon: 'error',
      title: 'Error',
      text: error.response?.data?.detail || 'No se pudo registrar la venta',
      ...swalOscuro
    })
  }
}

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
  if (esMenaje({ concepto })) {
    errorGasto.value = 'El agua se calcula sola. No se puede agregar a mano.'
    return
  }
  if (esTurnos({ concepto })) {
    errorGasto.value = 'Los turnos se agregan con el botón +. No se pueden escribir a mano.'
    return
  }
  if (!turnoId.value) {
    errorGasto.value = 'Registra una venta primero para abrir el turno y poder anotar gastos.'
    return
  }
  if (esCoronita({ concepto })) {
    errorGasto.value = 'Las fichas de coronita se suman al pagarle a la mujer.'
    return
  }
  if (esTrago({ concepto })) {
    errorGasto.value = 'Las fichas de trago se suman al pagarle a la mujer.'
    return
  }

  try {
    const res = await axios.post(`${API_BASE_URL}/venta_1x1/agregar_gasto`, {
      turno_id: turnoId.value,
      concepto,
      precio
    })
    const idReal = res?.data?.id ?? res?.data?.gasto_id ?? Date.now()
    gastos.value.push({ id: idReal, concepto, precio })
    gastoConcepto.value = ''
    gastoPrecio.value = ''
    errorGasto.value = ''
    intentoFinalizarGastos.value = false
    nextTick(() => {
      const el = listaGastos.value || listaGastos2.value
      if (el) el.scrollTop = el.scrollHeight
    })
  } catch (e) {
    errorGasto.value = e.response?.data?.detail || 'No se pudo guardar el gasto'
  }
}

const quitarGasto = async (gasto) => {
  if (esMenaje(gasto) || esTurnos(gasto) || esShows(gasto) || esCoronita(gasto) || esTrago(gasto)) return
  const { isConfirmed } = await Swal.fire({
    icon: 'warning',
    title: '¿Estás seguro?',
    html: `Se quitará el gasto <strong>${escaparHtml(gasto.concepto)}</strong> de <strong>$ ${formatearMoneda(gasto.precio)}</strong>.`,
    showCancelButton: true,
    confirmButtonText: 'Sí, quitar',
    cancelButtonText: 'Cancelar',
    reverseButtons: true,
    focusCancel: true,
    ...swalOscuro
  })
  if (!isConfirmed) return

  try {
    await axios.delete(`${API_BASE_URL}/venta_1x1/quitar_gasto/${gasto.id}`)
    gastos.value = gastos.value.filter(g => g.id !== gasto.id)
  } catch (e) {
    Swal.fire({
      icon: 'error',
      title: 'Error',
      text: e.response?.data?.detail || 'No se pudo eliminar el gasto',
      ...swalOscuro
    })
  }
}

const finalizarVentaTotal = async () => {
  if (cerrandoTurno.value) return
  if (gastoPendiente.value) {
    intentoFinalizarGastos.value = true
    return
  }

  if (turnoId.value) {
    try {
      const prev = await axios.get(`${API_BASE_URL}/venta_1x1/resumen_mujeres/${turnoId.value}`)
      const faltan = (prev.data?.personas || []).filter((p) => p.estado === 'activo')
      if (faltan.length) {
        const nombres = faltan.map((p) => escaparHtml(p.nombre)).join(', ')
        await Swal.fire({
          icon: 'warning',
          title: 'Falta pagar',
          html: `No puedes finalizar. Todavía está en turno: <strong>${nombres}</strong>.`,
          ...swalOscuro
        })
        return
      }
    } catch (e) {
      /* Si el resumen no responde, el cierre igual lo valida. */
    }
  }

  const { isConfirmed } = await Swal.fire({
    icon: 'question',
    title: '¿Estás seguro?',
    html: `Se cerrará el turno con un total final de <strong>$ ${formatearMoneda(gananciaNeta.value)}</strong>.<br>Esta acción no se puede deshacer.`,
    showCancelButton: true,
    confirmButtonText: 'Sí, finalizar',
    cancelButtonText: 'Cancelar',
    reverseButtons: true,
    focusCancel: true,
    ...swalOscuro
  })
  if (!isConfirmed) return

  if (!turnoId.value) {
    horaFin.value = new Date()
    mostrarGastos.value = false
    mostrarFactura.value = true
    return
  }

  cerrandoTurno.value = true
  try {
    const res = await axios.post(`${API_BASE_URL}/venta_1x1/cerrar_turno`, {
      turno_id: turnoId.value,
      total_ingresos: ventaTotal.value,
      total_efectivo: ventaTotal.value,
      total_transferencia: 0,
      total_gastos: totalGastos.value,
      total_neto: gananciaNeta.value,
      gastos: gastos.value.map(g => ({ concepto: g.concepto, precio: g.precio }))
    })
    resumenMujeres.value = res.data?.resumen || null
    horaFin.value = new Date()
    mostrarGastos.value = false
    mostrarFactura.value = true
    turnoId.value = null
  } catch (e) {
    Swal.fire({
      icon: 'error',
      title: 'No se cerró',
      text: mensajeError(e, 'No se pudo cerrar el turno'),
      ...swalOscuro
    })
  } finally {
    cerrandoTurno.value = false
  }
}

const salir = () => {
  mostrarFactura.value = false
  resumenMujeres.value = null
  ventasRealizadas.value = []
  totalVenta.value = 0
  gastos.value = []
  gastoConcepto.value = ''
  gastoPrecio.value = ''
  primeraVenta.value = null
  horaFin.value = null
  busqueda.value = ''
  turnoId.value = null
  meseroSeleccionado.value = null
  router.push({ name: 'administrador_parte' })
}

const volver = () => {
  router.push({ name: 'administrador_parte' })
}
</script>
<style scoped>
/* ───────── Tokens ───────── */
.ventas {
  --bg: #09090b;
  --surface: #141416;
  --surface-2: #1e1e22;
  --surface-3: #27272c;
  --line: #2c2c32;
  --text: #ffffff;
  --muted: #a0a0aa;
  --accent: #ff2a85;
  --accent-2: #ff5fa2;
  --accent-soft: rgba(255, 42, 133, 0.12);
  --cash: #3ddc97;
  --transfer: #ff7ab5;
  --danger: #ff5f6d;
  --blue: #1570ef;
  --grad: linear-gradient(135deg, #ff2a85 0%, #ff5fa2 100%);
  --r-lg: 20px;
  --r-md: 14px;

  min-height: 100vh;
  min-height: 100dvh;
  width: 100%;
  overflow-x: hidden;
  background:
    radial-gradient(700px 360px at 90% -8%, rgba(255, 42, 133, 0.16), transparent 60%),
    radial-gradient(500px 300px at -10% 30%, rgba(21, 112, 239, 0.07), transparent 60%),
    var(--bg);
  color: var(--text);
  font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
  padding-bottom: calc(32px + env(safe-area-inset-bottom));
  -webkit-tap-highlight-color: transparent;
  -webkit-text-size-adjust: 100%;
}

.ventas *,
.ventas *::before,
.ventas *::after { box-sizing: border-box; }

.ventas button { font-family: inherit; touch-action: manipulation; }
.ventas :focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }

/* ───────── Header ───────── */
.header {
  position: sticky;
  top: 0;
  z-index: 10;
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: calc(10px + env(safe-area-inset-top)) 12px 12px;
  background: rgba(9, 9, 11, 0.92);
  -webkit-backdrop-filter: blur(14px);
  backdrop-filter: blur(14px);
  border-bottom: 1px solid var(--line);
}

.barra-top {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  gap: 10px;
}

.btn-volver {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 44px;
  padding: 0 14px 0 5px;
  background: linear-gradient(135deg, #222226 0%, #151517 100%);
  color: var(--text);
  border: 1px solid #3a3a42;
  border-radius: 999px;
  font-weight: 700;
  font-size: 0.92rem;
  cursor: pointer;
}

.volver-icono {
  width: 34px;
  height: 34px;
  display: grid;
  place-items: center;
  background: var(--grad);
  border-radius: 50%;
  box-shadow: 0 3px 10px rgba(255, 42, 133, 0.35);
}

.volver-icono svg {
  width: 20px; height: 20px;
  fill: none; stroke: #fff; stroke-width: 3;
  stroke-linecap: round; stroke-linejoin: round;
}

.btn-volver:hover { border-color: var(--accent); }

.turno-info {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-width: 0;
  line-height: 1.25;
  text-align: center;
}

.turno-estado {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 0.72rem;
  color: var(--muted);
  font-weight: 600;
}

.punto-vivo {
  width: 7px; height: 7px;
  background: var(--cash);
  border-radius: 50%;
  box-shadow: 0 0 0 3px rgba(61, 220, 151, 0.2);
  animation: pulso 2s ease-in-out infinite;
}

.turno-hora {
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 0.82rem;
  text-transform: capitalize;
}

.btn-cerrar-turno {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 44px;
  padding: 0 16px;
  background: var(--grad);
  color: #fff;
  border: none;
  border-radius: 999px;
  font-weight: 800;
  font-size: 0.92rem;
  cursor: pointer;
  box-shadow: 0 6px 16px rgba(255, 42, 133, 0.3);
}

.btn-cerrar-turno svg {
  width: 18px; height: 18px;
  fill: none; stroke: #fff; stroke-width: 3;
  stroke-linecap: round; stroke-linejoin: round;
}

.btn-cerrar-turno:active, .btn-volver:active { transform: scale(0.97); }

.resumen {
  display: grid;
  gap: 12px;
  padding: 14px;
  background: linear-gradient(135deg, #1e1e22 0%, #121214 100%);
  border: 1px solid #3a2330;
  border-radius: var(--r-lg);
  box-shadow: inset 4px 0 0 var(--accent);
}

.resumen-total {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px 12px;
}

.resumen-total-txt { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.resumen-label { color: var(--muted); font-size: 0.8rem; font-weight: 600; }

.resumen-valor {
  font-size: clamp(1.5rem, 7vw, 2rem);
  line-height: 1.1;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
  word-break: break-word;
}

.resumen-metodos {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  padding-top: 12px;
  border-top: 1px dashed var(--line);
}

.metodo {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
  padding: 8px 10px;
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 12px;
}

.metodo > div { display: flex; flex-direction: column; min-width: 0; }
.metodo-ico { font-size: 1.2rem; }
.metodo small { font-size: 0.7rem; color: var(--muted); }

.metodo strong {
  font-size: 0.92rem;
  font-variant-numeric: tabular-nums;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* ───────── Botones de acciones del header ───────── */
.acciones-header {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.btn-accion {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  min-height: 60px;
  padding: 8px 12px 8px 8px;
  color: var(--text);
  text-align: left;
  border: 1px solid var(--tono-borde);
  border-radius: 16px;
  background: linear-gradient(135deg, var(--tono-fondo) 0%, #141416 100%);
  cursor: pointer;
  overflow: hidden;
  transition: transform 0.15s, border-color 0.2s, box-shadow 0.2s;
}

.btn-accion::before {
  content: '';
  position: absolute;
  left: 0; top: 10px; bottom: 10px;
  width: 3px;
  background: var(--tono);
  border-radius: 0 3px 3px 0;
}

.btn-accion:active { transform: scale(0.97); }
.btn-accion:hover { border-color: var(--tono); box-shadow: 0 6px 18px var(--tono-sombra); }

.btn-ver-vendidos {
  --tono: #ff5fa2;
  --tono-borde: rgba(255, 42, 133, 0.4);
  --tono-fondo: rgba(255, 42, 133, 0.14);
  --tono-sombra: rgba(255, 42, 133, 0.22);
}

.btn-gastos {
  --tono: #ff7a59;
  --tono-borde: rgba(255, 122, 89, 0.4);
  --tono-fondo: rgba(255, 122, 89, 0.14);
  --tono-sombra: rgba(255, 122, 89, 0.22);
}

.btn-meseros {
  --tono: #a78bfa;
  --tono-borde: rgba(167, 139, 250, 0.4);
  --tono-fondo: rgba(167, 139, 250, 0.14);
  --tono-sombra: rgba(167, 139, 250, 0.22);
  grid-column: 1 / -1;
}

.accion-ico {
  flex-shrink: 0;
  width: 42px; height: 42px;
  display: grid; place-items: center;
  font-size: 1.3rem;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 12px;
}

.accion-txt { display: flex; flex-direction: column; flex: 1; min-width: 0; line-height: 1.2; }
.accion-txt strong { font-size: 0.95rem; font-weight: 800; }

.accion-txt small {
  margin-top: 2px;
  font-size: 0.74rem;
  font-weight: 600;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.accion-badge {
  flex-shrink: 0;
  min-width: 26px; height: 26px;
  padding: 0 7px;
  display: grid; place-items: center;
  background: var(--tono);
  color: #fff;
  border-radius: 999px;
  font-size: 0.78rem;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
}

/* ───────── Filtros ───────── */
.filtros { max-width: 1100px; margin: 0 auto; padding: 14px 12px 2px; }

.buscador { position: relative; }

.buscador-ico {
  position: absolute;
  left: 16px; top: 50%;
  width: 20px; height: 20px;
  transform: translateY(-50%);
  fill: none; stroke: var(--muted); stroke-width: 2; stroke-linecap: round;
  pointer-events: none;
}

.input-buscador {
  width: 100%;
  height: 52px;
  padding: 0 46px 0 46px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 16px;
  color: var(--text);
  font-size: 16px;
  outline: none;
  transition: border-color 0.2s, box-shadow 0.2s;
  -webkit-appearance: none;
  appearance: none;
}

.input-buscador::-webkit-search-cancel-button { -webkit-appearance: none; }
.input-buscador::placeholder { color: var(--muted); }
.input-buscador:focus { border-color: var(--accent); box-shadow: 0 0 0 4px var(--accent-soft); }

.buscador-limpiar {
  position: absolute;
  right: 8px; top: 50%;
  width: 36px; height: 36px;
  transform: translateY(-50%);
  display: grid; place-items: center;
  background: var(--surface-3);
  color: var(--muted);
  border: none;
  border-radius: 50%;
  font-size: 0.8rem;
  cursor: pointer;
}

.filtros-info { margin: 10px 4px 0; font-size: 0.8rem; color: var(--muted); }

/* ───────── Grid de productos ───────── */
.grid-productos {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  max-width: 1100px;
  margin: 0 auto;
  padding: 12px;
}

.card-producto {
  display: flex;
  flex-direction: column;
  min-width: 0;
  padding: 0;
  text-align: left;
  color: inherit;
  background: linear-gradient(180deg, #1c1c20 0%, #121214 100%);
  border: 1px solid var(--line);
  border-radius: var(--r-lg);
  overflow: hidden;
  cursor: pointer;
  transition: border-color 0.2s, transform 0.15s, box-shadow 0.2s;
}

.card-producto:active { transform: scale(0.97); }

.card-img {
  position: relative;
  width: 100%;
  aspect-ratio: 4 / 3;
  flex-shrink: 0;
  overflow: hidden;
  background: #0d0d0f;
}

.card-img img {
  position: absolute;
  inset: 0;
  width: 100%; height: 100%;
  object-fit: cover;
  display: block;
}

.card-img::after {
  content: '';
  position: absolute;
  inset: auto 0 0 0;
  height: 45%;
  background: linear-gradient(to top, rgba(18, 18, 20, 0.95), transparent);
  pointer-events: none;
}

.card-info {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 8px;
  flex: 1;
  padding: 10px 12px 12px;
}

.producto-nombre {
  margin: 0;
  font-size: 0.92rem;
  line-height: 1.25;
  font-weight: 600;
  min-height: 2.5em;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  word-break: break-word;
}

.card-pie { display: flex; align-items: center; justify-content: space-between; gap: 8px; }

.producto-precio {
  margin: 0;
  min-width: 0;
  font-size: 1.1rem;
  font-weight: 800;
  color: var(--accent-2);
  font-variant-numeric: tabular-nums;
}

.card-add {
  width: 36px; height: 36px;
  flex-shrink: 0;
  display: grid; place-items: center;
  background: var(--grad);
  color: #fff;
  border-radius: 50%;
  font-size: 1.4rem;
  font-weight: 700;
  line-height: 1;
  box-shadow: 0 4px 12px rgba(255, 42, 133, 0.4);
}

.stock-badge {
  position: absolute;
  top: 8px; left: 8px;
  z-index: 1;
  padding: 4px 10px;
  background: var(--blue);
  color: #fff;
  border-radius: 999px;
  font-size: 0.7rem;
  font-weight: 700;
  box-shadow: 0 2px 8px rgba(21, 112, 239, 0.45);
}

.stock-badge.bajo { background: #e8590c; box-shadow: 0 2px 8px rgba(232, 89, 12, 0.5); }
.stock-badge.agotado { background: #2e2e34; color: var(--muted); box-shadow: none; }

.card-producto.sin-stock { cursor: not-allowed; opacity: 0.55; }
.card-producto.sin-stock img { filter: grayscale(1); }
.card-producto.sin-stock:active { transform: none; }

.sin-resultados {
  grid-column: 1 / -1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 48px 16px;
  text-align: center;
  color: var(--muted);
}

.sin-resultados strong { color: var(--text); font-size: 1.05rem; }
.sin-resultados-ico { font-size: 2.2rem; }

/* Skeleton */
.skeleton { pointer-events: none; }
.skeleton .card-img { background: linear-gradient(90deg, #17171a 25%, #222226 50%, #17171a 75%); background-size: 200% 100%; animation: brillo 1.4s infinite; }
.skeleton .card-img::after { display: none; }
.sk-linea { display: block; height: 12px; border-radius: 6px; background: var(--surface-3); }
.sk-linea.corta { width: 50%; }

/* ───────── Modales ───────── */
.overlay {
  position: fixed;
  inset: 0;
  z-index: 50;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  background: rgba(0, 0, 0, 0.78);
  -webkit-backdrop-filter: blur(3px);
  backdrop-filter: blur(3px);
  animation: fade 0.18s ease-out;
}

/* El modal de meseros se abre encima del de venta */
.overlay-alto { z-index: 55; }

.modal {
  width: 100%;
  max-width: 520px;
  max-height: 92vh;
  max-height: 92dvh;
  overflow-y: auto;
  overscroll-behavior: contain;
  -webkit-overflow-scrolling: touch;
  background: linear-gradient(180deg, #1e1e22 0%, #141416 100%);
  border: 1px solid var(--line);
  border-top: 2px solid var(--accent);
  border-bottom: none;
  border-radius: 26px 26px 0 0;
  padding: 8px 16px calc(18px + env(safe-area-inset-bottom));
  animation: subir 0.25s cubic-bezier(0.2, 0.8, 0.2, 1);
}

.modal-handle { width: 42px; height: 4px; margin: 4px auto 12px; background: var(--surface-3); border-radius: 999px; }

.pasos { display: flex; gap: 6px; margin: 0 0 14px; }
.paso { flex: 1; height: 4px; background: var(--surface-3); border-radius: 999px; }
.paso.hecho { background: var(--accent-2); opacity: 0.55; }
.paso.activo { background: var(--accent); box-shadow: 0 0 10px rgba(255, 42, 133, 0.6); }

.modal-header {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--line);
}

.modal-img { width: 64px; height: 64px; flex-shrink: 0; object-fit: cover; border-radius: 14px; border: 1px solid var(--line); }
.modal-header-texto { flex: 1; min-width: 0; }
.modal-titulo { margin: 0; font-size: 1.15rem; line-height: 1.25; word-break: break-word; }
.modal-precio { margin: 4px 0 0; font-size: 1.1rem; font-weight: 800; color: var(--accent-2); }
.modal-precio small { font-size: 0.75rem; font-weight: 600; color: var(--muted); }
.modal-sub { margin: 4px 0 0; color: var(--muted); font-size: 0.86rem; line-height: 1.4; }
.modal-sub strong { color: var(--text); }

.btn-x {
  flex-shrink: 0;
  width: 40px; height: 40px;
  display: grid; place-items: center;
  background: var(--surface-3);
  color: var(--muted);
  border: none;
  border-radius: 50%;
  font-size: 1rem;
  cursor: pointer;
  transition: background 0.15s, color 0.15s;
}

.btn-x:hover { color: var(--text); background: #34343b; }

.modal-body { display: flex; flex-direction: column; gap: 16px; margin-top: 16px; }

/* ───────── Paneles (Vendidos, Gastos, Meseros) ───────── */
.modal-panel {
  --tono: #ff5fa2;
  --tono-fondo: rgba(255, 42, 133, 0.16);
  --tono-borde: rgba(255, 42, 133, 0.4);
  border-top-color: var(--tono);
  background:
    radial-gradient(380px 180px at 100% 0%, var(--tono-fondo), transparent 70%),
    linear-gradient(180deg, #1e1e22 0%, #141416 100%);
}

.modal-gastos-rapidos {
  --tono: #ff7a59;
  --tono-fondo: rgba(255, 122, 89, 0.16);
  --tono-borde: rgba(255, 122, 89, 0.4);
}

.modal-meseros {
  --tono: #a78bfa;
  --tono-fondo: rgba(167, 139, 250, 0.16);
  --tono-borde: rgba(167, 139, 250, 0.4);
}

.panel-header { align-items: center; }

.panel-icono {
  flex-shrink: 0;
  width: 52px; height: 52px;
  display: grid; place-items: center;
  font-size: 1.6rem;
  background: var(--tono-fondo);
  border: 1px solid var(--tono-borde);
  border-radius: 16px;
}

/* ───────── Vendidos ───────── */
.vend-hero {
  position: relative;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
  padding: 18px 18px 16px;
  background: linear-gradient(135deg, #ff2a85 0%, #b80f5f 100%);
  border-radius: var(--r-lg);
  box-shadow: 0 10px 26px rgba(255, 42, 133, 0.28);
}

.vend-hero::after {
  content: '';
  position: absolute;
  top: -60px; right: -40px;
  width: 170px; height: 170px;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.24), transparent 70%);
  pointer-events: none;
}

.vend-hero-label { font-size: 0.82rem; font-weight: 600; color: rgba(255, 255, 255, 0.85); }

.vend-hero-valor {
  font-size: clamp(1.9rem, 9vw, 2.5rem);
  line-height: 1.1;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
  word-break: break-word;
}

.vend-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; position: relative; z-index: 1; }

.vend-chip {
  padding: 5px 11px;
  background: rgba(0, 0, 0, 0.25);
  border-radius: 999px;
  font-size: 0.76rem;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.9);
}

.vend-chip b { font-weight: 800; color: #fff; font-variant-numeric: tabular-nums; }

.vend-lista-wrap { display: flex; flex-direction: column; }
.vend-lista-wrap .lista-scroll { gap: 10px; }

.vend-fila {
  position: relative;
  display: grid;
  grid-template-columns: 54px minmax(0, 1fr) auto;
  grid-template-areas:
    'img info subtotal'
    'barra barra barra';
  column-gap: 12px;
  row-gap: 10px;
  align-items: center;
  flex-shrink: 0;
  padding: 12px;
  background: linear-gradient(135deg, #1a1a1d 0%, #101012 100%);
  border: 1px solid var(--line);
  border-radius: 16px;
}

.vend-fila.top {
  border-color: var(--tono-borde);
  background: linear-gradient(135deg, rgba(255, 42, 133, 0.14) 0%, #101012 70%);
}

.vend-img-wrap { grid-area: img; position: relative; width: 54px; height: 54px; }

.vend-img {
  width: 100%; height: 100%;
  object-fit: cover;
  display: block;
  border-radius: 14px;
  border: 1px solid var(--line);
}

.vend-rank {
  position: absolute;
  top: -6px; left: -6px;
  min-width: 22px; height: 22px;
  display: grid; place-items: center;
  background: var(--surface-3);
  color: var(--muted);
  border: 2px solid #141416;
  border-radius: 999px;
  font-size: 0.7rem;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
}

.vend-fila.top .vend-rank { background: var(--grad); color: #fff; box-shadow: 0 2px 8px rgba(255, 42, 133, 0.5); }

.vend-info { grid-area: info; display: flex; flex-direction: column; gap: 4px; min-width: 0; }

.vend-nombre {
  font-size: 0.95rem;
  font-weight: 700;
  line-height: 1.2;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.vend-meta { display: flex; align-items: center; flex-wrap: wrap; gap: 4px 8px; font-size: 0.74rem; }

.vend-cant {
  padding: 2px 9px;
  background: var(--accent-soft);
  color: var(--accent-2);
  border-radius: 999px;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
}

.vend-pct { color: var(--muted); font-weight: 600; }

.vend-subtotal {
  grid-area: subtotal;
  font-size: 1.02rem;
  font-weight: 800;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

.vend-barra {
  grid-area: barra;
  display: block;
  height: 5px;
  overflow: hidden;
  background: var(--surface-3);
  border-radius: 999px;
}

.vend-barra i {
  display: block;
  height: 100%;
  background: var(--grad);
  border-radius: 999px;
  transition: width 0.4s ease;
}

.gasto-form-card {
  padding: 14px;
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 16px;
}

.btn-ancho { width: 100%; }

.campo label, .subtitulo { display: block; margin-bottom: 8px; font-size: 0.86rem; font-weight: 600; color: var(--muted); }

.control-cantidad { display: grid; grid-template-columns: 56px minmax(0, 1fr) 56px; gap: 10px; }

.btn-cant {
  height: 56px;
  background: var(--surface-3);
  color: var(--text);
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  font-size: 1.7rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-cant:active { background: var(--accent); border-color: var(--accent); }
.btn-cant:disabled { opacity: 0.35; cursor: not-allowed; }

.input-cantidad {
  width: 100%;
  height: 56px;
  text-align: center;
  background: var(--bg);
  color: var(--text);
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  font-size: 1.6rem;
  font-weight: 800;
  outline: none;
  -moz-appearance: textfield;
  appearance: textfield;
}

.input-cantidad::-webkit-outer-spin-button,
.input-cantidad::-webkit-inner-spin-button { -webkit-appearance: none; margin: 0; }
.input-cantidad:focus { border-color: var(--accent); box-shadow: 0 0 0 4px var(--accent-soft); }
.input-error { border-color: var(--danger) !important; }

.rapidas { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }

.rapida {
  min-width: 48px;
  min-height: 40px;
  padding: 0 14px;
  background: var(--surface-2);
  color: var(--text);
  border: 1px solid var(--line);
  border-radius: 999px;
  font-weight: 700;
  font-size: 0.92rem;
  cursor: pointer;
}

.rapida.activa { background: var(--accent-soft); border-color: var(--accent); color: var(--accent-2); }

.mensaje-error { display: block; margin-top: 6px; font-size: 0.82rem; color: var(--danger); }

.alerta-roja {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-top: 10px;
  padding: 10px 12px;
  background: rgba(255, 95, 109, 0.1);
  border: 1px solid rgba(255, 95, 109, 0.45);
  border-radius: 12px;
  font-size: 0.85rem;
  line-height: 1.4;
  color: #ffb3ba;
}

.total-recibir {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  padding: 14px 16px;
  background: var(--accent-soft);
  border: 1px solid rgba(255, 42, 133, 0.38);
  border-radius: 16px;
  color: var(--muted);
}

.total-recibir-txt { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.total-recibir-txt small { font-size: 0.75rem; opacity: 0.8; }

.total-recibir strong {
  color: var(--text);
  font-size: clamp(1.35rem, 6vw, 1.7rem);
  font-weight: 800;
  font-variant-numeric: tabular-nums;
  text-align: right;
}

.total-gastos { background: rgba(255, 122, 89, 0.1); border-color: rgba(255, 122, 89, 0.4); }

.acciones { display: grid; grid-template-columns: 1fr 1.4fr; gap: 10px; }

.btn-sec, .btn-prim {
  min-height: 54px;
  padding: 0 12px;
  border-radius: var(--r-md);
  font-size: 1rem;
  font-weight: 800;
  cursor: pointer;
}

.btn-sec { background: var(--surface-3); color: var(--text); border: 1px solid var(--line); }

.btn-prim {
  background: var(--grad);
  color: #fff;
  border: none;
  box-shadow: 0 6px 16px rgba(255, 42, 133, 0.3);
}

.btn-prim:disabled { opacity: 0.45; box-shadow: none; cursor: not-allowed; }
.btn-sec:active, .btn-prim:active { transform: scale(0.97); }

/* Listas */
.lista-scroll {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 220px;
  overflow-y: auto;
  padding-right: 2px;
  -webkit-overflow-scrolling: touch;
}

.lista-alta { max-height: 40vh; max-height: 40dvh; }
.lista-scroll::-webkit-scrollbar { width: 5px; }
.lista-scroll::-webkit-scrollbar-thumb { background: var(--line); border-radius: 8px; }

.fila-resumen {
  display: grid;
  grid-template-columns: 42px minmax(0, 1fr) auto;
  grid-template-areas: 'img nombre subtotal' 'img cant subtotal';
  column-gap: 10px;
  align-items: center;
  padding: 8px 10px;
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 12px;
  flex-shrink: 0;
}

.fila-nombre { grid-area: nombre; font-size: 0.9rem; font-weight: 600; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.fila-cant { grid-area: cant; font-size: 0.78rem; color: var(--accent-2); font-weight: 700; }
.fila-img { grid-area: img; width: 42px; height: 42px; object-fit: cover; border-radius: 10px; }
.fila-subtotal { grid-area: subtotal; font-weight: 800; font-size: 0.95rem; white-space: nowrap; font-variant-numeric: tabular-nums; }

.sin-ventas {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  margin: 0;
  padding: 20px 12px;
  text-align: center;
  color: var(--muted);
  font-size: 0.88rem;
  line-height: 1.4;
  border: 1px dashed var(--line);
  border-radius: 12px;
}

.sin-ventas-ico { font-size: 1.6rem; }

/* Resumen de cierre */
.datos-turno { display: flex; flex-direction: column; gap: 6px; margin: 0; padding: 0 2px; font-size: 0.86rem; }
.dato { display: flex; align-items: baseline; gap: 4px; }
.dato dt { flex: 1; display: flex; align-items: baseline; color: var(--muted); }
.dato dt::after { content: ''; flex: 1; margin: 0 8px; border-bottom: 1px dotted var(--line); }
.dato dd { margin: 0; font-weight: 700; text-align: right; font-variant-numeric: tabular-nums; }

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
  border-radius: var(--r-lg);
  box-shadow: 0 10px 26px rgba(255, 42, 133, 0.28);
}

.total-hero::after {
  content: '';
  position: absolute;
  top: -50px; right: -40px;
  width: 150px; height: 150px;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.22), transparent 70%);
  pointer-events: none;
}

.total-hero-label { font-size: 0.85rem; font-weight: 600; color: rgba(255, 255, 255, 0.85); }
.total-hero-valor { font-size: clamp(1.8rem, 9vw, 2.4rem); line-height: 1.1; font-weight: 800; font-variant-numeric: tabular-nums; word-break: break-word; }
.total-hero-sub { margin-top: 6px; padding: 4px 12px; background: rgba(0, 0, 0, 0.25); border-radius: 999px; font-size: 0.76rem; font-weight: 600; }

/* Toast */
.toast {
  position: fixed;
  top: calc(12px + env(safe-area-inset-top));
  right: 12px; left: 12px;
  z-index: 70;
  max-width: 380px;
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px 14px 12px;
  overflow: hidden;
  background: #151517;
  border: 1px solid rgba(255, 42, 133, 0.45);
  border-radius: 18px;
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.6);
  pointer-events: none;
}

.toast-icono {
  width: 44px; height: 44px;
  flex-shrink: 0;
  display: grid; place-items: center;
  background: var(--grad);
  border-radius: 50%;
  box-shadow: 0 0 0 5px rgba(255, 42, 133, 0.18);
}

.toast-check {
  width: 24px; height: 24px;
  fill: none; stroke: #fff; stroke-width: 3;
  stroke-linecap: round; stroke-linejoin: round;
  stroke-dasharray: 24; stroke-dashoffset: 24;
  animation: dibujar 0.4s 0.12s ease-out forwards;
}

.toast-texto { display: flex; flex-direction: column; gap: 2px; min-width: 0; font-size: 0.85rem; color: var(--muted); }
.toast-texto strong { font-size: 1rem; color: var(--text); }
.toast-texto span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.toast-detalle { color: var(--accent-2); font-weight: 700; }

.toast-barra { position: absolute; left: 0; bottom: 0; width: 100%; height: 3px; background: var(--accent); transform-origin: left; animation: barra 2.8s linear forwards; }

.toast-enter-active, .toast-leave-active { transition: transform 0.28s cubic-bezier(0.2, 0.8, 0.2, 1), opacity 0.25s; }
.toast-enter-from, .toast-leave-to { opacity: 0; transform: translateY(-16px) scale(0.96); }

/* Gastos */
.gasto-form { display: flex; flex-direction: column; gap: 10px; }
.gasto-campos { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 120px); gap: 10px; }

.input-texto {
  width: 100%;
  height: 52px;
  padding: 0 14px;
  background: var(--bg);
  color: var(--text);
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  font-size: 16px;
  outline: none;
  -webkit-appearance: none;
  appearance: none;
}

.input-texto:focus { border-color: var(--accent); box-shadow: 0 0 0 4px var(--accent-soft); }

.gasto-form-card .input-texto { background: var(--surface-2); }

.btn-agregar {
  min-height: 50px;
  background: var(--accent-soft);
  color: var(--accent-2);
  border: 1.5px solid var(--accent);
  border-radius: var(--r-md);
  font-size: 0.98rem;
  font-weight: 800;
  cursor: pointer;
}

.btn-agregar:active { transform: scale(0.98); }

.modal-gastos-rapidos .btn-agregar {
  background: var(--tono);
  color: #fff;
  border-color: var(--tono);
  box-shadow: 0 6px 16px rgba(255, 122, 89, 0.3);
}

.gasto-fila {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto auto;
  align-items: center;
  gap: 10px;
  padding: 8px 8px 8px 12px;
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 12px;
  flex-shrink: 0;
}

.modal-gastos-rapidos .gasto-fila { grid-template-columns: auto minmax(0, 1fr) auto auto; }

.gasto-punto { width: 8px; height: 8px; background: var(--tono, var(--accent)); border-radius: 50%; }

.gasto-nombre { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-weight: 600; }
.gasto-precio { font-weight: 800; white-space: nowrap; font-variant-numeric: tabular-nums; }

.gasto-quitar {
  width: 36px; height: 36px;
  display: grid; place-items: center;
  background: var(--surface-3);
  color: var(--muted);
  border: none;
  border-radius: 50%;
  font-size: 0.8rem;
  cursor: pointer;
}

.gasto-quitar:active { background: var(--danger); color: #fff; }

/* Factura */
.modal-factura { max-width: 460px; padding: 10px 12px calc(14px + env(safe-area-inset-bottom)); }

.factura { overflow: hidden; background: #101012; border: 1px solid var(--line); border-radius: var(--r-lg); }

.factura-cabecera { display: flex; align-items: center; gap: 12px; padding: 16px; background: linear-gradient(135deg, #ff2a85 0%, #b80f5f 100%); }

.factura-sello {
  width: 48px; height: 48px;
  flex-shrink: 0;
  display: grid; place-items: center;
  background: rgba(255, 255, 255, 0.2);
  border: 2px solid #fff;
  border-radius: 50%;
}

.sello-check {
  width: 26px; height: 26px;
  fill: none; stroke: #fff; stroke-width: 3;
  stroke-linecap: round; stroke-linejoin: round;
  stroke-dasharray: 24; stroke-dashoffset: 24;
  animation: dibujar 0.5s 0.2s ease-out forwards;
}

.factura-titulo { margin: 0; font-size: 1.2rem; }
.factura-num { font-size: 0.82rem; opacity: 0.88; }

.factura-cuerpo { display: flex; flex-direction: column; gap: 16px; padding: 14px; }

.fac-h { margin: 0 0 10px; font-size: 1rem; font-weight: 800; }
.fac-h-sub { display: block; margin-top: 2px; font-size: 0.78rem; font-weight: 500; color: var(--muted); }

.fac-cuenta {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 10px;
  padding: 12px 14px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  font-variant-numeric: tabular-nums;
}

.fac-cuenta-fila { display: flex; justify-content: space-between; gap: 10px; font-weight: 700; }
.fac-cuenta-fila.resta { color: var(--danger); }
.fac-cuenta-fila.neto { padding-top: 8px; border-top: 1px dashed var(--line); color: var(--accent-2); font-size: 1.05rem; }

.fac-bloque {
  padding: 14px;
  border: 1px solid var(--bloque-borde);
  border-left: 5px solid var(--bloque);
  border-radius: 16px;
  background: var(--bloque-fondo);
}

.fac-bloque .fac-h { color: var(--bloque); }

.bloque-resultado { --bloque: #ff5fa2; --bloque-borde: rgba(255, 42, 133, 0.4); --bloque-fondo: rgba(255, 42, 133, 0.06); }
.bloque-ventas { --bloque: #5aa2ff; --bloque-borde: rgba(21, 112, 239, 0.45); --bloque-fondo: rgba(21, 112, 239, 0.07); }
.bloque-gastos { --bloque: #ff6b6b; --bloque-borde: rgba(255, 59, 59, 0.45); --bloque-fondo: rgba(255, 59, 59, 0.07); }
.bloque-sobras { --bloque: #ffb547; --bloque-borde: rgba(255, 181, 71, 0.5); --bloque-fondo: rgba(255, 181, 71, 0.08); }
.bloque-mujeres { --bloque: #c084fc; --bloque-borde: rgba(192, 132, 252, 0.5); --bloque-fondo: rgba(192, 132, 252, 0.08); }

.fac-mujeres { display: flex; flex-direction: column; gap: 8px; }

.fac-mujer {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 12px;
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 14px;
}

.fac-mujer-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.fac-mujer-top strong { font-size: 0.98rem; }

.fac-pill {
  flex-shrink: 0;
  padding: 3px 8px;
  border-radius: 999px;
  font-size: 0.72rem;
  font-weight: 800;
}
.fac-pill-ok { background: rgba(61, 220, 151, 0.16); color: #3ddc97; }
.fac-pill-trabaja { background: rgba(255, 181, 71, 0.16); color: #ffb547; }

.fac-mini {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  color: var(--muted);
  font-size: 0.86rem;
  font-variant-numeric: tabular-nums;
}
.fac-mini strong { color: var(--text); }
.fac-mini-total {
  margin-top: 2px;
  padding-top: 6px;
  border-top: 1px dashed var(--line);
  color: var(--text);
  font-weight: 800;
}
.fac-rato { padding-left: 8px; color: var(--muted); font-size: 0.76rem; }

.fac-lista { max-height: 230px; }
.fac-lista-gastos { max-height: 150px; }

.fac-gasto {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 12px;
  flex-shrink: 0;
}

.fac-suma { display: flex; justify-content: space-between; align-items: baseline; margin-top: 10px; padding: 0 4px; font-weight: 700; color: var(--muted); }
.fac-suma strong { color: var(--text); font-size: 1.1rem; font-variant-numeric: tabular-nums; }

.btn-salir { margin-top: 12px; }

/* Animaciones */
@keyframes fade { from { opacity: 0; } to { opacity: 1; } }
@keyframes subir { from { transform: translateY(40px); opacity: 0; } to { transform: translateY(0); opacity: 1; } }
@keyframes dibujar { to { stroke-dashoffset: 0; } }
@keyframes barra { from { transform: scaleX(1); } to { transform: scaleX(0); } }
@keyframes pulso { 50% { box-shadow: 0 0 0 6px rgba(61, 220, 151, 0); } }
@keyframes brillo { to { background-position: -200% 0; } }

@media (prefers-reduced-motion: reduce) {
  .overlay, .modal, .toast-barra, .punto-vivo, .skeleton .card-img { animation: none; }
  .toast-check, .sello-check { animation: none; stroke-dashoffset: 0; }
  .ventas * { transition: none !important; }
}

/* ───────── Meseros ───────── */

/* Avatares con iniciales */
.mesero-avatar {
  flex-shrink: 0;
  width: 34px; height: 34px;
  display: grid; place-items: center;
  background: color-mix(in srgb, var(--c) 22%, transparent);
  color: var(--c);
  border: 1.5px solid var(--c);
  border-radius: 50%;
  font-size: 0.78rem;
  font-weight: 800;
  transition: background 0.15s, color 0.15s;
}

.mesero-avatar-lg { width: 44px; height: 44px; font-size: 0.95rem; }

/* Selector en el modal de venta */
.meseros-picker { display: flex; flex-wrap: wrap; gap: 8px; }

.mesero-chip {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 48px;
  max-width: 100%;
  padding: 6px 16px 6px 6px;
  background: var(--surface-2);
  color: var(--text);
  border: 1.5px solid var(--line);
  border-radius: 999px;
  font-size: 0.92rem;
  font-weight: 700;
  cursor: pointer;
  transition: border-color 0.15s, background 0.15s, transform 0.12s;
}

.mesero-chip:active { transform: scale(0.96); }
.mesero-chip-nombre { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

.mesero-chip.activo {
  background: color-mix(in srgb, var(--c) 16%, var(--surface-2));
  border-color: var(--c);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--c) 20%, transparent);
}

.mesero-chip.activo .mesero-avatar { background: var(--c); color: #fff; }

.sin-meseros-venta {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 14px;
  text-align: center;
  color: var(--muted);
  font-size: 0.88rem;
  border: 1px dashed var(--line);
  border-radius: 14px;
}

/* Modal de administración de meseros */
.mesero-add { display: flex; gap: 8px; }
.mesero-add .input-texto { flex: 1; min-width: 0; }

.mesero-add-btn {
  flex-shrink: 0;
  width: 52px; height: 52px;
  background: var(--grad);
  color: #fff;
  border: none;
  border-radius: var(--r-md);
  font-size: 1.8rem;
  font-weight: 700;
  line-height: 1;
  cursor: pointer;
  box-shadow: 0 6px 16px rgba(255, 42, 133, 0.3);
}

.mesero-add-btn:active { transform: scale(0.94); }
.mesero-error { margin-top: -8px; }

.mesero-fila {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
  padding: 10px 10px 10px 12px;
  background: linear-gradient(135deg, color-mix(in srgb, var(--c) 10%, #1a1a1d) 0%, #101012 80%);
  border: 1px solid var(--line);
  border-left: 3px solid var(--c);
  border-radius: 16px;
}

.mesero-datos { display: flex; flex-direction: column; flex: 1; min-width: 0; gap: 2px; }

.mesero-datos strong {
  font-size: 0.98rem;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.mesero-datos small { font-size: 0.74rem; color: var(--muted); font-variant-numeric: tabular-nums; }

.mesero-quitar {
  flex-shrink: 0;
  width: 40px; height: 40px;
  display: grid; place-items: center;
  background: rgba(255, 95, 109, 0.1);
  border: 1px solid rgba(255, 95, 109, 0.3);
  border-radius: 12px;
  cursor: pointer;
}

.mesero-quitar svg {
  width: 19px; height: 19px;
  fill: none; stroke: var(--danger); stroke-width: 2;
  stroke-linecap: round; stroke-linejoin: round;
}

.mesero-quitar:active { background: var(--danger); }
.mesero-quitar:active svg { stroke: #fff; }

/* ───────── Responsive ───────── */

/* Teléfonos muy pequeños */
@media (max-width: 359px) {
  .header { padding-left: 8px; padding-right: 8px; }
  .grid-productos { gap: 8px; padding: 8px; }
  .card-info { padding: 8px; }
  .producto-nombre { font-size: 0.84rem; }
  .producto-precio { font-size: 0.98rem; }
  .card-add { width: 32px; height: 32px; }
  .txt-volver { display: none; }
  .btn-volver { padding: 0 5px; }
  .btn-cerrar-turno { padding: 0 12px; }
  .btn-cerrar-turno svg { display: none; }
  .turno-hora { font-size: 0.74rem; }
  .resumen-metodos { grid-template-columns: 1fr; }
  .gasto-campos { grid-template-columns: 1fr; }
  .acciones { grid-template-columns: 1fr; }
  .modal { padding-left: 12px; padding-right: 12px; }
  .accion-ico { display: none; }
  .btn-accion { padding-left: 14px; }
  .vend-fila { grid-template-columns: 46px minmax(0, 1fr) auto; column-gap: 10px; padding: 10px; }
  .vend-img-wrap { width: 46px; height: 46px; }
}

/* Teléfono horizontal: modales con poca altura */
@media (max-height: 480px) and (orientation: landscape) {
  .header { position: static; }
  .modal { max-height: 100vh; max-height: 100dvh; border-radius: 18px 18px 0 0; }
  .grid-productos { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}

/* Tablet */
@media (min-width: 600px) {
  .header { padding-left: 20px; padding-right: 20px; }
  .grid-productos { grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; padding: 14px 20px; }
  .filtros { padding: 16px 20px 2px; }
  .overlay { align-items: center; padding: 20px; }
  .modal { border-bottom: 1px solid var(--line); border-radius: 24px; padding: 22px; max-height: 90vh; }
  .modal-handle { display: none; }
}

.neto-valor {
  color: #ffffff;
  font-weight: 800;
  -webkit-text-stroke: 3px #6ee9ff;
  paint-order: stroke fill;
  text-shadow:
    0 2px 4px rgba(0, 0, 0, 0.8),
    0 0 10px rgba(255, 255, 255, 0.45);
}

/* Escritorio */
@media (min-width: 900px) {
  .header {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr) auto;
    align-items: center;
    gap: 16px;
  }
  .barra-top { display: contents; }
  .btn-volver { grid-column: 1; grid-row: 1; }
  .turno-info { display: none; }
  .btn-cerrar-turno { grid-column: 3; grid-row: 1; }
  .resumen {
    grid-column: 2; grid-row: 1;
    grid-template-columns: auto 1fr;
    align-items: center;
    gap: 24px;
    padding: 10px 20px;
  }
  .resumen-metodos { padding: 0 0 0 24px; border-top: none; border-left: 1px dashed var(--line); gap: 12px; }
  .acciones-header {
    grid-column: 1 / -1;
    grid-row: 2;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    max-width: 820px;
  }
  .btn-meseros { grid-column: auto; }
  .grid-productos { grid-template-columns: repeat(4, minmax(0, 1fr)); }
  .card-producto:hover { border-color: var(--accent); transform: translateY(-3px); box-shadow: 0 10px 24px rgba(255, 42, 133, 0.15); }
}
</style>

<!-- SweetAlert vive fuera del componente, por eso estos estilos NO son scoped -->
<style>
.swal2-popup {
  border: 1px solid #2e2e2e !important;
  border-top: 2px solid #ff2a85 !important;
  border-radius: 20px !important;
  width: min(92vw, 32em) !important;
}
.swal2-confirm, .swal2-cancel { border-radius: 12px !important; font-weight: 800 !important; }
</style>