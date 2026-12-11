// Filtros da previsão: usa o catálogo já carregado, sem alterar a API.
export function filterForecastRows(rows, catalog, { category = '', search = '', onlyBuy = false } = {}) {
  const byId = new Map(catalog.map(product => [String(product.id), product]))
  const term = search.trim().toLocaleLowerCase('pt-BR')
  return rows.filter(row => {
    const product = byId.get(String(row.id))
    if (category && (!product || (category === 'uncategorized'
      ? product.category != null && product.category !== ''
      : String(product.category) !== String(category)))) return false
    if (onlyBuy && row.purchase <= 0) return false
    return !term || [row.name, product?.category_name].some(value => String(value ?? '').toLocaleLowerCase('pt-BR').includes(term))
  })
}

export function forecastTotals(rows) {
  return {
    recommendedCount: rows.filter(row => row.purchase > 0).length,
    purchaseCost: rows.reduce((total, row) => total + Number(row.purchase_cost || 0), 0),
  }
}

export function keepForecastSelection(rows, id) {
  return rows.find(row => row.id === id)?.id ?? rows[0]?.id ?? null
}

const MONTHS_PT = ['JAN','FEV','MAR','ABR','MAI','JUN','JUL','AGO','SET','OUT','NOV','DEZ']
export function formatForecastMonth(value) {
  const match = /^(\d{4})-(0[1-9]|1[0-2])$/.exec(value || '')
  return match ? `${MONTHS_PT[Number(match[2])-1]}/${match[1].slice(2)}` : '—'
}

export function purchaseScenario(current, next, sold, stock, reserve, variation, cost) {
  const adjusted = Math.max(0, next * (1 + variation / 100))
  const quantity = current <= sold && adjusted <= 0 ? 0 : Math.max(0, Math.max(0, Math.ceil(current) - sold) + Math.ceil(adjusted) + reserve - stock)
  return { adjusted, quantity, cost: quantity * cost }
}
