const fs = require('node:fs')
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

const script = bundle.replace('GOUACHE_PLATE', asset('gouache.png')).replace(/<\/script/gi, '<\\/script')
const html = read('src/viewer.html.in')
  .replace('FONT', font('manrope'))
  .replace('MAPSOURCE', asset('map.webp'))
  .replace('ORIGINALBANNER', asset('banner.webp'))
  .replace('ORIGINALLOGO', asset('logo.svg'))
  .replace('HANDFACE', font('caveat'))
  .replace('TEAMREFERENCES', () => JSON.stringify(
    require('./src/illustrations/sources.json').map(file => file &&
      'data:image/webp;base64,' + asset('illustrations/' + path.basename(file)))
  ))
  .replace('CODE', () => script)

const licenses = ['three', '@fontsource-variable/caveat', '@fontsource-variable/manrope']
  .map(name => read('node_modules/' + name + '/LICENSE')).join('')
fs.writeFileSync(path.join(__dirname, 'index.html'), html + '\n<!--\n' + licenses + '\n-->')
