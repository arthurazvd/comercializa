import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { TAB_PATHS, tabFromPath } from '../src/navigation.js'
const app = readFileSync(new URL('../src/App.vue', import.meta.url), 'utf8')
const importer = readFileSync(new URL('../src/components/HistoryImport.vue', import.meta.url), 'utf8')
test('importação XML não é exibida na interface operacional; mantém compatibilidade de rotas e origem', () => {
  assert.equal(TAB_PATHS.imports, undefined)
  assert.equal(tabFromPath('/importar'), 'movements')
  assert.doesNotMatch(app, /tab === 'imports'|tab = 'imports'|<HistoryImport|<summary>Importar XML/)
  assert.match(importer, /preview.origin==='simulated'\?'Dados sintéticos/)
  assert.match(importer, /Confirmar importação/)
})
