const lookupCache = {};

async function loadLookup(endpoint) {
  if (lookupCache[endpoint]) return lookupCache[endpoint];
  const data = await apiList(endpoint, 1);
  const items = data.results || [];
  let page = 2;
  let next = data.next;
  while (next && page < 20) {
    const more = await apiList(endpoint, page);
    items.push(...(more.results || []));
    next = more.next;
    page += 1;
  }
  lookupCache[endpoint] = items;
  return items;
}

function clearLookupCache() {
  Object.keys(lookupCache).forEach((k) => delete lookupCache[k]);
}

async function optionsForField(field) {
  if (field.choices) {
    return field.choices.map((c) => (
      typeof c === 'string' ? { value: c, label: c } : { value: c.value, label: c.label }
    ));
  }
  if (field.source) {
    const items = await loadLookup(field.source);
    return items.map((item) => ({
      value: item[field.valueKey || 'id'],
      label: item[field.labelKey || 'name'] || item.title || item.id,
    }));
  }
  return [];
}
