// Consumir eventos del proceso supervisor. Ignorar las líneas del proyecto.
const { run } = require('node:test');
const file = process.argv[2];
let bytes = 0;
let count = 0, skipped = false, error, assertions = 0, summary;
const stream = run({files: [file], concurrency: 1});
stream.on('data', ({type, data}) => {
  if (type === 'test:stdout' || type === 'test:stderr') {
    bytes += Buffer.byteLength(data.message);
    if (bytes > 65536) {
      process.stdout.write(JSON.stringify(['limite_salida', 0]), () => process.exit(1));
      return;
    }
    if (/Cannot find (module|package)|ERR_MODULE_NOT_FOUND/.test(data.message))
      error = 'importacion';
  }
  if (type === 'test:summary' && data.file) summary = data;
  if (type !== 'test:pass' && type !== 'test:fail') return;
  if (data.name === file || data.details.type !== 'test') {
    if (type === 'test:fail') error ||= 'coleccion';
    return;
  }
  count++;
  if (data.skip || data.todo) skipped = true;
  if (type === 'test:fail') {
    const code = data.details.error?.cause?.code;
    if (code === 'ERR_ASSERTION') assertions++;
    else error = ['ERR_MODULE_NOT_FOUND', 'MODULE_NOT_FOUND'].includes(code)
      ? 'importacion' : 'infraestructura';
  }
});
stream.on('end', () => {
  const kind = error || (skipped ? 'omitido' : !count ? 'sin_pruebas'
    : !summary || summary.counts.tests !== count ? 'coleccion'
    : assertions === 1 && count === 1 && summary.counts.failed === 1 ? 'asercion_fallida'
    : summary.success && summary.counts.passed === count ? 'aprobado' : 'infraestructura');
  console.log(JSON.stringify([kind, count]));
  process.exitCode = kind === 'aprobado' ? 0 : 1;
});
