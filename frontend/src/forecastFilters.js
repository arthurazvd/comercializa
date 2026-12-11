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
    return !term || [row.name, row.sku].some(value => String(value ?? '').toLocaleLowerCase('pt-BR').includes(term))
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
