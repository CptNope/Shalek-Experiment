const fs = require('node:fs')
const { createHash } = require('node:crypto')
const path = require('node:path')
const esbuild = require('esbuild')

const read = (file, encoding = 'utf8') => fs.readFileSync(path.join(__dirname, file), encoding)
const asset = name => read('src/' + name, 'base64')
const font = name => read('node_modules/@fontsource-variable/' + name + '/files/' + name + '-latin-wght-normal.woff2', 'base64')

const bundle = esbuild.buildSync({
  absWorkingDir: __dirname,
  entryPoints: ['src/scene.js'],
  bundle: true,
  write: false,
  minify: true,
  legalComments: 'inline'
}).outputFiles[0].text

// Pass --standalone <file> to embed the reference drawings for offline use.
// The published page fetches them only when a visitor opens a comparison.
const standalone = process.argv[process.argv.indexOf('--standalone') + 1 || Infinity]
const picture = name => standalone ? 'data:image/webp;base64,' + asset(name) : 'src/' + name
const paints = [0, 1, 2, 3, 4].map(i => JSON.stringify('data:image/webp;base64,' + asset('paint-' + i + '.webp'))).join()
// Portrait figures are named after the person's number and load on demand.
const revision = file => createHash('sha256').update(read(file, null)).digest('hex').slice(0, 12)
const figures = JSON.stringify(Object.fromEntries(fs.readdirSync(path.join(__dirname, 'src/people')).filter(f => f.endsWith('.bin')).map(f =>
  [parseInt(f), standalone ? 'data:application/octet-stream;base64,' + asset('people/' + f) : 'src/people/' + f + '?v=' + revision('src/people/' + f)])))
// Detailed places are numbered like the map's locations and load on demand.
const areas = JSON.stringify(Object.fromEntries(fs.readdirSync(path.join(__dirname, 'src/areas')).filter(f => f.endsWith('.bin')).map(f =>
  [parseInt(f), standalone ? 'data:application/octet-stream;base64,' + asset('areas/' + f) : 'src/areas/' + f + '?v=' + revision('src/areas/' + f)])))
const crowds = JSON.stringify(Object.fromEntries(fs.readdirSync(path.join(__dirname, 'src/crowds')).filter(f => f.endsWith('.bin')).map(f =>
  [f.replace('.bin', ''), standalone ? 'data:application/octet-stream;base64,' + asset('crowds/' + f) : 'src/crowds/' + f + '?v=' + revision('src/crowds/' + f)])))
const script = bundle.replace('PAINTS', () => paints).replace('FIGURES', () => figures).replace('AREAFILES', () => areas).replace('CROWDFILES', () => crowds).replace('GROUNDSHADE', () => JSON.stringify('data:image/webp;base64,' + asset('shade-ground.webp'))).replace(/<\/script/gi, '<\\/script')
const html = read('src/viewer.html.in')
  .replace('FONT', font('manrope'))
  .replace('MAPSOURCE', picture('map.webp'))
  .replace('PREVIEW', asset('preview.webp'))
  .replace('ORIGINALBANNER', asset('banner.webp'))
  .replace('ORIGINALLOGO', asset('logo.svg'))
  .replace('HANDFACE', font('caveat'))
  .replace('TEAMREFERENCES', () => JSON.stringify(
    require('./src/illustrations/sources.json').map(file => file &&
      picture('illustrations/' + path.basename(file)))
  ))
  .replace('CODE', () => script)

const licenses = ['three', '@fontsource-variable/caveat', '@fontsource-variable/manrope']
  .map(name => read('node_modules/' + name + '/LICENSE')).join('')
fs.writeFileSync(standalone || path.join(__dirname, 'index.html'), html + '\n<!--\n' + licenses + '\n-->')
