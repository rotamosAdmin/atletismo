// Tests de la lógica de la web: node --test tests/
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const L = require('../web/app.js');

test('aNumero convierte tiempos y marcas', () => {
  assert.strictEqual(L.aNumero('1:48.76'), 108.76);
  assert.strictEqual(L.aNumero('35.19'), 35.19);
  assert.strictEqual(L.aNumero('3.58'), 3.58);
  assert.strictEqual(L.aNumero('DNS'), null);
  assert.strictEqual(L.aNumero(''), null);
});

test('esCarrera', () => {
  assert.ok(L.esCarrera('500m Sub 10 Femenino'));
  assert.ok(L.esCarrera('60m Vallas Sub 14'));
  assert.ok(L.esCarrera('Marcha 2km Sub 12'));
  assert.ok(!L.esCarrera('Longitud Sub 10 Masculino'));
  assert.ok(!L.esCarrera('Peso (2kg) Sub 12 Femenino'));
});

test('Mejora MI en concurso (Vunuro Lovuvidita, Longitud 3.41 -> 3.58)', () => {
  assert.ok(L.mejoraMI('Longitud Sub 10 Masculino', '3.41', '3.58'));
  assert.ok(!L.mejoraMI('Longitud Sub 10 Masculino', '3.41', '3.30'));
});

test('Mejora MI en carrera (Renus Murivodir, 500m 2:00.56 -> 1:48.76)', () => {
  assert.ok(L.mejoraMI('500m Sub 10 Femenino', '2:00.56', '1:48.76'));
  assert.ok(!L.mejoraMI('500m Sub 10 Femenino', '1:40.00', '1:48.76'));
});

test('Sin indicador sin MI o con resultado sin marca', () => {
  assert.ok(!L.mejoraMI('Longitud Sub 10 Masculino', '', '3.58'));
  for (const r of ['DNS', 'DNF', 'DQ', 'NM', 'dns']) assert.ok(!L.mejoraMI('500m Sub 10', '2:00.00', r));
  assert.ok(!L.mejoraMI('Longitud', '3.41', '3.41'));
});

const jornada = id => JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'web', 'jornadas', id + '.json'), 'utf8'));
const hay = id => fs.existsSync(path.join(__dirname, '..', 'web', 'jornadas', id + '.json'));

test('Filtro por club y búsquedas (jornada 14036)', { skip: !hay('14036') }, () => {
  const filas = L.filasDe(jornada('14036'));
  const sprint = L.seleccionar(filas, { club: 'A.D. Sprint', q: '' });
  assert.ok(sprint.length > 0 && sprint.every(f => f.a.club === 'A.D. Sprint'));
  const grupos = L.porHora(sprint);
  const claves = grupos.map(g => g.clave);
  assert.deepStrictEqual(claves, [...claves].sort());

  const porNombre = L.seleccionar(filas, { club: '', q: 'tono pogaze' });
  assert.ok(porNombre.some(f => f.a.nombre === 'Tonó Pogaze Geveno'));
  const porDorsal = L.seleccionar(filas, { club: '', q: '144' });
  assert.ok(porDorsal.length >= 1 && porDorsal.every(f => f.a.dorsal === '144'));
  assert.strictEqual(L.seleccionar(filas, { club: '', q: 'zzzz nadie' }).length, 0);

  const clubes = L.clubesDe(filas);
  assert.deepStrictEqual(clubes, [...clubes].sort((a, b) => a.localeCompare(b, 'es')));
});

test('Sin club ni búsqueda no se selecciona nada', { skip: !hay('14036') }, () => {
  const filas = L.filasDe(jornada('14036'));
  assert.ok(filas.length > 0);
  assert.strictEqual(L.seleccionar(filas, { club: '', q: '' }).length, 0);
  assert.strictEqual(L.seleccionar(filas, { club: undefined, q: '' }).length, 0);
});

test('Vista por atleta: las pruebas de cada atleta salen ordenadas por hora (jornada 14035)', { skip: !hay('14035') }, () => {
  const filas = L.filasDe(jornada('14035'));
  const sel = L.seleccionar(filas, { club: 'Atletismo Moralzarzal', q: '' });
  const atletas = L.porAtleta(sel);
  const varias = atletas.find(A => A.filas.length >= 2);
  assert.ok(varias, 'algún atleta del club compite en más de una prueba');
  const claves = varias.filas.map(f => f.clave);
  assert.deepStrictEqual(claves, [...claves].sort((a, b) => a.localeCompare(b)));
  // cada atleta aparece una sola vez, con todas sus filas
  assert.strictEqual(new Set(atletas.map(A => A.a.nombre)).size, atletas.length);
  assert.strictEqual(atletas.reduce((n, A) => n + A.filas.length, 0), sel.length);
});

test('Club inicial: solo se aplica el elegido por el usuario, salvo con un único club', () => {
  const varios = ['A.D. Sprint', 'Atletismo Moralzarzal'];
  const uno = ['Atletismo Moralzarzal'];
  // varios clubes: nada elegido -> sin club; no se preselecciona por cuenta propia
  assert.strictEqual(L.clubInicial(varios, [undefined, null]), '');
  assert.strictEqual(L.clubInicial(varios, [undefined, 'Otro club que no participa']), '');
  // varios clubes: gana el del enlace sobre el recordado
  assert.strictEqual(L.clubInicial(varios, ['A.D. Sprint', 'Atletismo Moralzarzal']), 'A.D. Sprint');
  assert.strictEqual(L.clubInicial(varios, [undefined, 'Atletismo Moralzarzal']), 'Atletismo Moralzarzal');
  assert.strictEqual(L.clubInicial(varios, ['No participa', 'A.D. Sprint']), 'A.D. Sprint');
  // un solo club: se muestra directamente si no hay elegido válido
  assert.strictEqual(L.clubInicial(uno, [undefined, null]), 'Atletismo Moralzarzal');
  assert.strictEqual(L.clubInicial(uno, ['Otro club', undefined]), 'Atletismo Moralzarzal');
  assert.strictEqual(L.clubInicial(uno, ['Atletismo Moralzarzal', undefined]), 'Atletismo Moralzarzal');
  // sin clubes: nada que mostrar
  assert.strictEqual(L.clubInicial([], [undefined, null]), '');
});

test('Modo del botón: compartir solo si se puede compartir ficheros y el dispositivo es táctil', () => {
  assert.strictEqual(L.modoBoton(true, true), 'compartir');
  assert.strictEqual(L.modoBoton(true, false), 'descargar'); // ordenador con la API de compartir
  assert.strictEqual(L.modoBoton(false, true), 'descargar'); // móvil sin la API
  assert.strictEqual(L.modoBoton(false, false), 'descargar');
});

test('Horas de un grupo: calentamiento, cámara, pista e inicio, con el inicio destacado', () => {
  const g = { nombre: 'Serie 2', hora: '16:04', horario: { calentamiento: '15:24', camara: '15:54', pista: '15:59' } };
  const horas = L.horasDe(g, { hora: '16:00' });
  assert.deepStrictEqual(horas.map(h => [h.etiqueta, h.hora]),
    [['Calentamiento', '15:24'], ['Cámara', '15:54'], ['Pista', '15:59'], ['Inicio', '16:04']]);
  assert.deepStrictEqual(horas.map(h => !!h.destacado), [false, false, false, true]);
});

test('El inicio es el del grupo, y el de la prueba solo si el grupo no tiene hora', () => {
  const horario = { calentamiento: '15:24', camara: '15:54', pista: '15:59' };
  assert.strictEqual(L.horasDe({ hora: '16:04', horario }, { hora: '16:00' })[3].hora, '16:04');
  assert.strictEqual(L.horasDe({ hora: '', horario }, { hora: '16:00' })[3].hora, '16:00');
  assert.strictEqual(L.horasDe({ horario }, undefined), null);
});

test('Sin horario no hay horas', () => {
  assert.strictEqual(L.horasDe({ hora: '16:04' }, {}), null);
  assert.strictEqual(L.horasDe({ horario: {} }, {}), null);          // sin ninguna hora de inicio
  assert.strictEqual(L.horasDe(null, null), null);
});

const tira = horario => L.horasDe({ nombre: 'Grupo A', hora: '10:00', horario }, { hora: '10:00' })
  .map(h => [h.etiqueta, h.hora, !!h.destacado]);

test('Se muestran las horas que haya, en orden y con el inicio destacado al final', () => {
  assert.deepStrictEqual(tira({ camara: '09:30' }), [['Cámara', '09:30', false], ['Inicio', '10:00', true]]);
  assert.deepStrictEqual(tira({ pista: '09:50', calentamiento: '09:00' }),
    [['Calentamiento', '09:00', false], ['Pista', '09:50', false], ['Inicio', '10:00', true]]);
  assert.deepStrictEqual(tira({}), [['Inicio', '10:00', true]]);
  assert.strictEqual(L.horarioDe({ horarios: 'ok' }, { hora: '10:00', horario: {} }, {}).tipo, 'horas');
});

test('Un JSON publicado antes con «acceso» se muestra como cámara', () => {
  assert.deepStrictEqual(tira({ acceso: '09:30' }), [['Cámara', '09:30', false], ['Inicio', '10:00', true]]);
});

test('Qué se muestra de los horarios según el estado de la jornada', () => {
  const con = { hora: '16:04', horario: { calentamiento: '15:24', camara: '15:54', pista: '15:59' } };
  const sin = { hora: '10:30' };
  // PDF leído: horas en el grupo identificado y marca en el que no
  assert.strictEqual(L.horarioDe({ horarios: 'ok' }, con, {}).tipo, 'horas');
  assert.strictEqual(L.horarioDe({ horarios: 'ok' }, sin, {}).tipo, 'no_disponible');
  // PDF no legible: ni horas ni marca por grupo (solo el aviso general, que pinta la interfaz)
  assert.strictEqual(L.horarioDe({ horarios: 'error' }, sin, {}), null);
  // sin PDF publicado: nada, ni marca ni aviso
  assert.strictEqual(L.horarioDe({}, sin, {}), null);
  assert.strictEqual(L.horarioDe({}, con, {}).tipo, 'horas');
});

const HORAS_DATOS = [
  ...Array.from({ length: 12 }, (_, i) => `2026-${String(i + 1).padStart(2, '0')}-15T10:05:00+00:00`),
  '2026-11-26T15:45:00+00:00',
  '2026-12-31T23:30:00+00:00', // en Madrid ya es el año siguiente
];

test('La hora de los datos coincide con la del correo en los doce meses', () => {
  const codigo = 'import sys; from fam.avisos import texto_hora_datos; '
    + 'print(*map(texto_hora_datos, sys.argv[1:]), sep=chr(10))';
  const python = execFileSync(process.env.PYTHON || 'python', ['-c', codigo, ...HORAS_DATOS],
    { cwd: path.join(__dirname, '..'), encoding: 'utf8' }).trim().split(/\r?\n/);
  assert.deepStrictEqual(HORAS_DATOS.map(L.textoHoraDatos), python);
  assert.strictEqual(L.textoHoraDatos('2026-11-26T15:45:00+00:00'), 'Datos del 26 nov, 16:45');
  assert.strictEqual(L.textoHoraDatos('2026-09-15T10:05:00+00:00'), 'Datos del 15 sept, 12:05');
});

test('La hora de los datos es la de Madrid en un dispositivo con otra zona horaria', () => {
  const anterior = process.env.TZ;
  try {
    process.env.TZ = 'America/New_York';
    assert.strictEqual(new Date('2026-11-26T15:45:00Z').getHours(), 10); // la zona ha cambiado de verdad
    assert.strictEqual(L.textoHoraDatos('2026-11-26T15:45:00+00:00'), 'Datos del 26 nov, 16:45');
  } finally {
    if (anterior === undefined) delete process.env.TZ; else process.env.TZ = anterior;
  }
});

test('Los avisos de error de horarios son los mismos que los del correo', () => {
  const python = execFileSync(process.env.PYTHON || 'python',
    ['-c', 'import sys, json; from fam.avisos import AVISOS_ERROR_HORARIOS as a; '
      + 'sys.stdout.buffer.write(json.dumps(a, ensure_ascii=False).encode())'],
    { cwd: path.join(__dirname, '..'), encoding: 'utf8' });
  assert.deepStrictEqual(L.AVISOS_HORARIOS, JSON.parse(python));
  assert.strictEqual(Object.keys(L.AVISOS_HORARIOS).length, 3);
});

test('El aviso de error de horarios depende del caso publicado', () => {
  const texto = m => `Error verificando horarios de cámara de llamada (${m}), recomendada verificación manual posterior`;
  assert.strictEqual(L.avisoHorarios({ horarios: 'error', horarios_error: 'pdf_no_accesible' }), texto('PDF no accesible'));
  assert.strictEqual(L.avisoHorarios({ horarios: 'error', horarios_error: 'documento_no_reconocido' }),
    texto('formato de documento no reconocido'));
  assert.strictEqual(L.avisoHorarios({ horarios: 'error', horarios_error: 'pdf_no_reconocido' }),
    texto('formato del PDF no reconocido'));
  // datos publicados antes del cambio (o un caso desconocido): el de PDF no accesible
  for (const j of [{ horarios: 'error' }, { horarios: 'error', horarios_error: 'otro' },
    { horarios: 'error', horarios_error: 'toString' }]) {
    assert.strictEqual(L.avisoHorarios(j), texto('PDF no accesible'));
  }
});

test('Sin una hora válida no hay texto', () => {
  for (const v of ['', undefined, null, 'ayer']) assert.strictEqual(L.textoHoraDatos(v), '');
});

test('Evento con formato especial: texto en el selector y enlace solo a la web de la FAM', () => {
  assert.strictEqual(L.opcionJornada({ fecha: '28/11/2026', nombre: 'I Cross Ciudad de Alcorcón', especial: true }),
    '28/11/2026 · I Cross Ciudad de Alcorcón (formato especial)');
  assert.strictEqual(L.opcionJornada({ fecha: '29/11/2026', nombre: 'Reunión FAM 6' }), '29/11/2026 · Reunión FAM 6');
  const fam = 'https://www.atletismomadrid.com/images/stories/ficheros/eventos/resultadosDirecto/14069/index.php';
  assert.strictEqual(L.enlaceFam(fam), fam);
  for (const otro of ['javascript:alert(1)', 'https://atletismomadrid.com.otra.web/x', 'http://www.atletismomadrid.com/', '', undefined]) {
    assert.strictEqual(L.enlaceFam(otro), 'https://www.atletismomadrid.com/');
  }
  assert.match(L.AVISO_ESPECIAL, /formato distinto al habitual/);
});
