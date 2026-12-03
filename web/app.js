/* Planning de jornada FAM. Mismo código para la web y para el fichero único compartible. */
(function () {
  'use strict';

  // ---------- Lógica pura (también se usa desde los tests con Node) ----------
  const norm = s => (s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/\s+/g, ' ').trim();
  const SIN_MARCA = /^(DNS|DNF|DQ|NM)$/i;
  const esSinMarca = r => SIN_MARCA.test((r || '').trim());

  /** Convierte "1:48.76", "35.19" o "3.58" a número (segundos o metros). */
  function aNumero(s) {
    s = (s || '').trim().replace(',', '.');
    if (!/^\d+(:\d+)*(\.\d+)?$/.test(s)) return null;
    return Math.round(s.split(':').reduce((a, p) => a * 60 + parseFloat(p), 0) * 1000) / 1000;
  }

  /** Carrera si empieza por una distancia en metros ("500m ...") o es de vallas o marcha. */
  const esCarrera = desc => /^\s*\d+(\.\d+)?\s*m\b/i.test(desc || '') || /vallas|marcha/i.test(desc || '');

  /** ¿Mejora el resultado a la MI? Menor en carreras, mayor en concursos. */
  function mejoraMI(desc, mi, resultado) {
    if (!mi || !resultado || esSinMarca(resultado)) return false;
    const a = aNumero(mi), b = aNumero(resultado);
    if (a == null || b == null) return false;
    return esCarrera(desc) ? b < a : b > a;
  }

  /** Clave ordenable a partir de "dd/mm/aaaa" y "h:mm". */
  function claveHora(fecha, hora) {
    const [d, m, y] = (fecha || '').split('/');
    const [h, mi] = (hora || '').split(':');
    return `${y || '0000'}-${(m || '00').padStart(2, '0')}-${(d || '00').padStart(2, '0')} ${(h || '99').padStart(2, '0')}:${(mi || '99').padStart(2, '0')}`;
  }

  /** Lista plana {p, g, a} de todos los atletas de la jornada. */
  function filasDe(jornada) {
    const filas = [];
    (jornada.pruebas || []).forEach(p => (p.grupos || []).forEach(g => (g.atletas || []).forEach(a => {
      filas.push({ p, g, a, clave: claveHora(g.fecha || p.fecha, g.hora || p.hora) });
    })));
    return filas;
  }

  const clubesDe = filas => [...new Set(filas.map(f => f.a.club).filter(Boolean))].sort((x, y) => x.localeCompare(y, 'es'));

  /**
   * Club con el que se abre una jornada. Solo se aplica un club que eligió el usuario (el del enlace o
   * el recordado en el dispositivo) y que participa; la única excepción es una jornada con un solo
   * club, donde no hay nada que elegir.
   */
  function clubInicial(clubes, elegidos) {
    const elegido = elegidos.find(c => c && clubes.includes(c));
    if (elegido) return elegido;
    return clubes.length === 1 ? clubes[0] : '';
  }

  /** Búsqueda por dorsal exacto o por palabras del nombre (sin acentos ni mayúsculas). */
  function seleccionar(filas, { club, q }) {
    const nq = norm(q);
    if (nq) {
      if (/^\d+$/.test(nq)) return filas.filter(f => String(f.a.dorsal).trim() === nq);
      const palabras = nq.split(' ');
      return filas.filter(f => { const n = norm(f.a.nombre); return palabras.every(w => n.includes(w)); });
    }
    return club ? filas.filter(f => f.a.club === club) : [];
  }

  const claveAtleta = a => norm(a.nombre) + '|' + (a.nacimiento || '');

  /** Agrupa por prueba+grupo, ordenado por hora del grupo. */
  function porHora(sel) {
    const m = new Map();
    sel.forEach(f => {
      const k = f.p.evento + '|' + f.g.nombre;
      if (!m.has(k)) m.set(k, { p: f.p, g: f.g, clave: f.clave, filas: [] });
      m.get(k).filas.push(f);
    });
    return [...m.values()].sort((x, y) => x.clave.localeCompare(y.clave) || x.p.descripcion.localeCompare(y.p.descripcion, 'es'));
  }

  /** Agrupa por atleta; sus pruebas ordenadas por hora del grupo o serie. */
  function porAtleta(sel) {
    const m = new Map();
    sel.forEach(f => {
      const k = claveAtleta(f.a);
      if (!m.has(k)) m.set(k, { a: f.a, filas: [] });
      m.get(k).filas.push(f);
    });
    const lista = [...m.values()];
    lista.forEach(A => A.filas.sort((x, y) => x.clave.localeCompare(y.clave)));
    return lista.sort((x, y) => x.a.nombre.localeCompare(y.a.nombre, 'es'));
  }

  const HORAS_PREVIAS = [['calentamiento', 'Calentamiento'], ['camara', 'Cámara'], ['pista', 'Pista']];

  /**
   * Horas de un grupo: las que tenga de Calentamiento, Cámara y Pista, y siempre Inicio al final (la hora
   * del grupo, destacada). Devuelve null si no tiene horario; uno vacío es un grupo con solo inicio.
   */
  function horasDe(g, p) {
    const h = g && g.horario;
    const inicio = (g && g.hora) || (p && p.hora);
    if (!h || !inicio) return null;
    // «acceso» es como se publicaba antes la cámara en las convocatorias de acceso e inicio
    const horas = { ...h, camara: h.camara || h.acceso };
    return [
      ...HORAS_PREVIAS.filter(([clave]) => horas[clave])
        .map(([clave, etiqueta]) => ({ clave, etiqueta, hora: horas[clave] })),
      { clave: 'inicio', etiqueta: 'Inicio', hora: inicio, destacado: true },
    ];
  }

  /**
   * Qué mostrar de los horarios de un grupo: sus horas, la marca «no disponibles» (el PDF se leyó pero
   * este grupo no se pudo identificar) o nada. Con el PDF no legible no hay marca por grupo: solo el aviso.
   */
  function horarioDe(jornada, g, p) {
    const horas = horasDe(g, p);
    if (horas) return { tipo: 'horas', horas };
    return jornada && jornada.horarios === 'ok' ? { tipo: 'no_disponible' } : null;
  }

  /** «Datos del 26 nov, 16:45», en hora de Madrid e igual que el correo; vacío sin una hora válida. */
  function textoHoraDatos(extraidoEn) {
    const momento = new Date(extraidoEn || '');
    if (isNaN(momento)) return '';
    return 'Datos del ' + momento.toLocaleString('es-ES',
      { timeZone: 'Europe/Madrid', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
  }

  // Caso publicado (horarios_error) -> texto del aviso. Los mismos textos que AVISOS_ERROR_HORARIOS en
  // fam/avisos.py (lo comprueba tests/web.test.js).
  const AVISOS_HORARIOS = {
    pdf_no_accesible: 'Error verificando horarios de cámara de llamada (PDF no accesible), recomendada verificación manual posterior',
    documento_no_reconocido: 'Error verificando horarios de cámara de llamada (formato de documento no reconocido), recomendada verificación manual posterior',
    pdf_no_reconocido: 'Error verificando horarios de cámara de llamada (formato del PDF no reconocido), recomendada verificación manual posterior',
  };
  /** Texto del aviso de error de horarios de una jornada; sin caso (datos anteriores), el de PDF no accesible. */
  const avisoHorarios = j => (Object.prototype.hasOwnProperty.call(AVISOS_HORARIOS, j && j.horarios_error)
    ? AVISOS_HORARIOS[j.horarios_error] : AVISOS_HORARIOS.pdf_no_accesible);

  /** Aspecto del botón del fichero: «compartir» solo si el navegador puede compartir ficheros y el dispositivo es táctil. */
  const modoBoton = (puedeCompartir, tactil) => (puedeCompartir && tactil ? 'compartir' : 'descargar');

  // Eventos de la FAM con un formato distinto al habitual: solo están en el índice, con su enlace a la FAM.
  const AVISO_ESPECIAL = 'Este evento tiene un formato distinto al habitual y no se puede mostrar aquí.';
  const PORTADA_FAM = 'https://www.atletismomadrid.com/';
  /** El enlace del evento si es de la web de la FAM; si no, la portada de la FAM. */
  const enlaceFam = u => (/^https:\/\/(www\.)?atletismomadrid\.com\//.test(u || '') ? u : PORTADA_FAM);
  /** Texto de una jornada en el selector. */
  const opcionJornada = j => `${j.fecha} · ${j.nombre}${j.especial ? ' (formato especial)' : ''}`;

  const logica = { norm, aNumero, esCarrera, esSinMarca, mejoraMI, claveHora, filasDe, clubesDe, clubInicial, modoBoton, seleccionar, porHora, porAtleta, horasDe, horarioDe, textoHoraDatos, AVISOS_HORARIOS, avisoHorarios, AVISO_ESPECIAL, enlaceFam, opcionJornada };
  if (typeof module !== 'undefined' && module.exports) module.exports = logica;
  if (typeof document === 'undefined') return;

  // ---------- Interfaz ----------
  const $ = id => document.getElementById(id);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const guardar = (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* sin almacenamiento */ } };
  const recuperar = k => { try { return localStorage.getItem(k); } catch (e) { return null; } };
  const INCRUSTADA = window.JORNADA_INCRUSTADA || null;

  const st = { jornada: null, especial: null, indice: [], filas: [], club: '', q: '', vista: 'hora' };

  function leerHash() {
    const h = new URLSearchParams(location.hash.slice(1));
    return { j: h.get('j'), club: h.get('club'), q: h.get('q'), v: h.get('v') };
  }
  function escribirHash() {
    if (INCRUSTADA) return;
    const h = new URLSearchParams();
    const abierta = st.jornada || st.especial;
    if (abierta) h.set('j', abierta.id);
    if (st.club) h.set('club', st.club);
    if (st.q) h.set('q', st.q);
    if (st.vista !== 'hora') h.set('v', st.vista);
    history.replaceState(null, '', '#' + h.toString());
  }

  function fechaLarga(fecha) {
    const [d, m, y] = (fecha || '').split('/');
    if (!y) return fecha || '';
    return new Date(+y, m - 1, +d).toLocaleDateString('es-ES', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
  }

  function marcarTexto(nombre) {
    const q = norm(st.q);
    if (!q || /^\d+$/.test(q)) return esc(nombre);
    // Resalta la primera palabra buscada; solo si las posiciones de norm() coinciden con el original.
    const nn = norm(nombre), w = q.split(' ')[0], i = nn.indexOf(w);
    if (i < 0 || nn.length !== nombre.length) return esc(nombre);
    return esc(nombre.slice(0, i)) + '<mark>' + esc(nombre.slice(i, i + w.length)) + '</mark>' + esc(nombre.slice(i + w.length));
  }

  function htmlResultado(f) {
    const a = f.a, mi = a.mi ? 'MI ' + esc(a.mi) : 'Sin MI';
    if (!a.resultado) return `<div class="res"><div class="mi">${mi}</div></div>`;
    if (esSinMarca(a.resultado)) {
      return `<div class="res"><span class="tag ns" title="Tal como lo publica la federación">${esc(a.resultado)}</span><div class="mi">${mi}</div></div>`;
    }
    const pb = mejoraMI(f.p.descripcion, a.mi, a.resultado) ? '<span class="tag pb">Mejora MI</span>' : '';
    const puesto = a.puesto ? esc(a.puesto) + 'º · ' : '';
    return `<div class="res"><div class="mk">${esc(a.resultado)}</div><div class="pos">${puesto}${mi}</div>${pb}</div>`;
  }

  const etiquetaPosicion = a => (a.calle && a.calle !== '0') ? 'Calle ' + esc(a.calle) : (a.orden ? 'Orden ' + esc(a.orden) : '');
  const ordenNum = a => +(a.calle && a.calle !== '0' ? a.calle : a.orden) || 0;

  const MARCA_HORARIOS = 'Horarios específicos no disponibles';

  /** Tira de horas del grupo, marca de «no disponibles» o nada, según horarioDe(). */
  function htmlHorario(g, p) {
    const h = horarioDe(st.jornada, g, p);
    if (!h) return '';
    if (h.tipo === 'no_disponible') return `<div class="nodisp"><span class="i" aria-hidden="true">!</span>${MARCA_HORARIOS}</div>`;
    return `<div class="sched${h.horas.length === 4 ? ' cuatro' : ''}" role="group" aria-label="Horarios">${h.horas.map(x =>
      `<div${x.destacado ? ' class="go"' : ''}><span class="l">${esc(x.etiqueta)}</span><span class="t">${esc(x.hora)}</span></div>`).join('')}</div>`;
  }

  function render() {
    escribirHash();
    const list = $('list');
    if (!st.jornada) return;
    const sel = seleccionar(st.filas, st);
    const atletas = porAtleta(sel);
    const nP = new Set(sel.map(f => f.p.evento)).size;
    const horas = sel.map(f => f.g.hora || f.p.hora).filter(Boolean).sort((x, y) => claveHora('', x).localeCompare(claveHora('', y)));
    $('summary').innerHTML = sel.length
      ? `${st.q ? 'Buscando en todos los clubes · ' : ''}<b>${atletas.length}</b> atleta${atletas.length !== 1 ? 's' : ''} · <b>${nP}</b> prueba${nP !== 1 ? 's' : ''} · de <b>${esc(horas[0])}</b> a <b>${esc(horas[horas.length - 1])}</b>`
      : '';
    if (!sel.length) {
      list.innerHTML = st.q
        ? `<div class="empty">No hay resultados para «${esc(st.q)}».<br>Prueba con parte del nombre o con el dorsal.</div>`
        : st.club
          ? `<div class="empty">El club elegido no tiene atletas en esta jornada.</div>`
          : `<div class="empty">Elige un club para ver sus pruebas, o busca un atleta por nombre o dorsal.</div>`;
      return;
    }
    const aviso = st.jornada.horarios === 'error'
      ? `<div class="banner" role="alert"><span class="i" aria-hidden="true">!</span><div>${avisoHorarios(st.jornada)}</div></div>` : '';
    if (st.vista === 'hora') {
      list.innerHTML = aviso + porHora(sel).map(G => `
      <section class="card">
        <div class="card-h"><div class="time">${esc(G.g.hora || G.p.hora)}</div>
          <div class="ev"><div class="ev-name">${esc(G.p.descripcion)}</div>
          <div class="ev-meta"><span class="grp">${esc(G.g.nombre)} - ${esc(G.g.hora || G.p.hora)}</span>${G.g.hora && G.g.hora !== G.p.hora ? 'Inicio prueba general: ' + esc(G.p.hora) : ''}</div></div></div>
        ${htmlHorario(G.g, G.p)}
        <ul class="ath">${G.filas.slice().sort((x, y) => ordenNum(x.a) - ordenNum(y.a)).map(f => `
          <li><span class="bib">${esc(f.a.dorsal)}</span>
            <div class="who"><div class="n">${marcarTexto(f.a.nombre)}</div><div class="d">${esc(f.a.categoria)} · ${etiquetaPosicion(f.a)}${st.q ? ' · ' + esc(f.a.club) : ''}</div></div>
            ${htmlResultado(f)}</li>`).join('')}</ul>
      </section>`).join('');
    } else {
      list.innerHTML = aviso + atletas.map(A => `
      <section class="card">
        <div class="ath-h"><span class="bib">${esc(A.a.dorsal)}</span>
          <div><div class="n">${marcarTexto(A.a.nombre)}</div><div class="d">${esc(A.a.categoria)} · ${esc(A.a.club)}</div></div></div>
        <ul class="evs">${A.filas.map(f => `
          <li><div class="time">${esc(f.g.hora || f.p.hora)}</div>
            <div class="ev"><div class="ev-name">${esc(f.p.descripcion)}</div><div class="ev-meta"><span class="grp">${esc(f.g.nombre)}</span>${etiquetaPosicion(f.a)}</div></div>
            ${htmlResultado(f)}${htmlHorario(f.g, f.p)}</li>`).join('')}</ul>
      </section>`).join('');
    }
  }

  /** Activa o desactiva lo que solo tiene sentido con una jornada con datos (club, búsqueda, vistas y fichero). */
  function conDatos(activo) {
    ['club', 'q', 'v-hora', 'v-atleta'].forEach(id => { $(id).disabled = !activo; });
    $('share').hidden = !activo;
  }

  /** Un evento con formato especial: sus datos del índice, el aviso y el enlace a la FAM. */
  function mostrarEspecial(e) {
    st.jornada = null;
    st.especial = e;
    st.filas = [];
    conDatos(false);
    document.title = e.nombre + ' · Planning';
    $('j-name').textContent = e.nombre;
    $('j-meta').textContent = [fechaLarga(e.fecha), e.lugar].filter(Boolean).join(' · ');
    $('j-estado').textContent = 'Formato especial';
    $('fuente').href = enlaceFam(e.fuente);
    $('club').innerHTML = '';
    $('summary').innerHTML = '';
    $('omitidas').hidden = true;
    $('list').innerHTML = `<div class="banner" role="status"><span class="i" aria-hidden="true">!</span><div>${esc(AVISO_ESPECIAL)} `
      + `<a href="${esc(enlaceFam(e.fuente))}" target="_blank" rel="noopener">Consúltalo en la web de la FAM</a>.</div></div>`;
    escribirHash();
  }

  function mostrarJornada(j, pref) {
    st.especial = null;
    conDatos(true);
    st.jornada = j;
    st.filas = filasDe(j);
    document.title = j.nombre + ' · Planning';
    $('j-name').textContent = j.nombre;
    $('j-meta').textContent = [fechaLarga(j.fecha), j.lugar].filter(Boolean).join(' · ');
    $('j-estado').textContent = [j.estado, textoHoraDatos(j.extraido_en)].filter(Boolean).join(' · ');
    if (j.fuente) $('fuente').href = j.fuente;

    const clubes = clubesDe(st.filas);
    st.club = clubInicial(clubes, [pref && pref.club, recuperar('club')]);
    // Con un único club no hay nada que elegir: el selector no lleva la opción «Elige un club…».
    $('club').innerHTML = (clubes.length === 1 ? '' : `<option value=""${st.club ? '' : ' selected'}>Elige un club…</option>`)
      + clubes.map(c => `<option${c === st.club ? ' selected' : ''}>${esc(c)}</option>`).join('');

    const om = j.omitidas || [];
    $('omitidas').hidden = !om.length;
    $('omitidas').textContent = om.length
      ? 'Pruebas sin leer (sin atletas publicados todavía o con un formato desconocido); consúltalas en la web de la FAM: ' + om.map(o => o.descripcion || o.evento).join(', ') + '.'
      : '';
    if (INCRUSTADA) $('share').hidden = true;
    else prepararFichero(j);
    render();
  }

  // ---------- Fichero de la jornada: compartir (móvil) o descargar ----------
  const TEXTOS_BOTON = { compartir: 'Compartir por WhatsApp', descargar: 'Descargar' };
  const TEXTO_AYUDA = 'Un único fichero con toda la jornada que funciona sin conexión.';
  let fichero = null;   // File de la jornada abierta, precargado para poder compartirlo sin esperas
  let pedido = 0;       // descarta precargas de una jornada que ya no es la abierta

  function aplicarModo(modo) {
    $('dl').dataset.modo = modo;
    $('dl-txt').textContent = TEXTOS_BOTON[modo];
    $('dl-ayuda').textContent = TEXTO_AYUDA;
  }
  const esTactil = () => !!(window.matchMedia && window.matchMedia('(pointer: coarse)').matches);
  const puedeCompartir = f => { try { return !!(navigator.canShare && navigator.canShare({ files: [f] })); } catch (e) { return false; } };

  /** Deja el botón como «Descargar» (enlace normal) y, si se puede, lo pasa a «Compartir» al tener el fichero. */
  async function prepararFichero(j) {
    const mio = ++pedido, nombre = 'jornada-' + j.id + '.html', url = 'descargas/' + encodeURIComponent(j.id) + '.html';
    fichero = null;
    $('dl').href = url;
    $('dl').download = nombre;
    aplicarModo('descargar');
    try {
      const r = await fetch(url);
      if (!r.ok) throw new Error(url + ': ' + r.status);
      const f = new File([await r.blob()], nombre, { type: 'text/html' });
      if (mio !== pedido) return;
      fichero = f;
      aplicarModo(modoBoton(puedeCompartir(f), esTactil()));
    } catch (e) { /* sin fichero precargado: queda «Descargar» */ }
  }

  async function compartirFichero(e) {
    if ($('dl').dataset.modo !== 'compartir' || !fichero) return;   // modo descargar: el enlace descarga solo
    e.preventDefault();
    try {
      await navigator.share({ files: [fichero], title: st.jornada.nombre });
    } catch (err) {
      if (err && err.name === 'AbortError') return;                 // la persona cerró la hoja de compartir
      aplicarModo('descargar');
      $('dl').click();
      $('dl-ayuda').textContent = 'No se ha podido compartir: se ha descargado el fichero para que lo envíes a mano.';
    }
  }

  async function cargarJson(url) {
    const r = await fetch(url, { cache: 'no-cache' });
    if (!r.ok) throw new Error(url + ': ' + r.status);
    return r.json();
  }

  async function abrirJornada(id, pref) {
    const especial = st.indice.find(e => String(e.id) === String(id) && e.especial);
    if (especial) { mostrarEspecial(especial); return; }
    try {
      mostrarJornada(await cargarJson('jornadas/' + encodeURIComponent(id) + '.json'), pref);
    } catch (e) {
      $('list').innerHTML = '<div class="empty">No se ha podido cargar la jornada. Si no tienes conexión, ábrela antes con conexión o usa el fichero descargado.</div>';
    }
  }

  async function iniciar() {
    const pref = leerHash();
    st.vista = pref.v === 'atleta' ? 'atleta' : 'hora';
    st.q = pref.q || '';
    $('q').value = st.q;
    pulsar(st.vista);

    if (INCRUSTADA) {
      $('sel-jornada-wrap').hidden = true;
      mostrarJornada(INCRUSTADA, pref);
      return;
    }
    let indice = [];
    try { indice = await cargarJson('jornadas/index.json'); } catch (e) { /* abajo */ }
    if (!indice.length) {
      $('list').innerHTML = '<div class="empty">Todavía no hay jornadas disponibles.</div>';
      return;
    }
    st.indice = indice;
    $('jornada').innerHTML = indice.map(j => `<option value="${esc(j.id)}">${esc(opcionJornada(j))}</option>`).join('');
    const id = indice.some(j => String(j.id) === pref.j) ? pref.j : String(indice[0].id);
    $('jornada').value = id;
    await abrirJornada(id, pref);
  }

  function pulsar(vista) {
    $('v-hora').setAttribute('aria-pressed', String(vista === 'hora'));
    $('v-atleta').setAttribute('aria-pressed', String(vista === 'atleta'));
  }
  function estadoRed() { $('j-offline').hidden = navigator.onLine !== false; }

  $('dl').addEventListener('click', compartirFichero);
  $('jornada').addEventListener('change', e => abrirJornada(e.target.value, { club: st.club }));
  $('club').addEventListener('change', e => { st.club = e.target.value; if (st.club) guardar('club', st.club); st.q = ''; $('q').value = ''; render(); });
  $('q').addEventListener('input', e => { st.q = e.target.value; render(); });
  $('v-hora').addEventListener('click', () => { st.vista = 'hora'; pulsar('hora'); render(); });
  $('v-atleta').addEventListener('click', () => { st.vista = 'atleta'; pulsar('atleta'); render(); });
  window.addEventListener('online', estadoRed);
  window.addEventListener('offline', estadoRed);
  estadoRed();

  if (!INCRUSTADA && 'serviceWorker' in navigator && /^https?:$/.test(location.protocol)) {
    navigator.serviceWorker.register('sw.js').catch(() => { /* sin modo sin conexión */ });
  }
  iniciar();
})();
