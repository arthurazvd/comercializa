import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { TAB_PATHS, tabFromPath } from '../src/navigation.js'
const app = readFileSync(new URL('../src/App.vue', import.meta.url), 'utf8')
const importer = readFileSync(new URL('../src/components/HistoryImport.vue', import.meta.url), 'utf8')
test('importação é ferramenta recolhida no final de movimentações, não aba principal', () => {
  assert.equal(TAB_PATHS.imports, undefined)
  assert.equal(tabFromPath('/importar'), 'movements')
  assert.doesNotMatch(app, /tab === 'imports'|tab = 'imports'/)
  const movements = app.slice(app.indexOf('<section v-if="tab === \'movements\'">'), app.indexOf('<footer class="app-footer"'))
  assert.match(movements, /Histórico de estoque[\s\S]*?<details class="movement-import-tools">\s*<summary>Importar XML<\/summary>\s*<HistoryImport @imported="afterHistoryImport" \/>/)
  assert.match(importer, /preview.origin==='simulated'\?'Dados sintéticos/)
  assert.match(importer, /Confirmar importação/)
})
