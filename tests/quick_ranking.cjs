const assert = require('node:assert/strict')
const profile = require('../evidence/bosta70/company-catalog.json')
const source = require('node:fs').readFileSync('integration/flow/quick-sketch.js', 'utf8')
const suggest = Function('profile', source + '\nreturn quickSuggestions')(profile)
const lengths = [...new Set(profile.companyBayLengthsMm)].sort((a,b) => b-a)
const limit = 20000 + Math.min(...lengths)

// Enumerate every unordered combination, without pruning or using production scores.
const groups = new Map()
function enumerate(start, total, bays) {
  if (total) {
    if (!groups.has(total)) groups.set(total, [])
    groups.get(total).push(bays)
  }
  for (let i=start; i<lengths.length; i++) {
    const next = total + lengths[i]
    if (next <= limit) enumerate(i, next, [...bays, lengths[i]])
  }
}
enumerate(0, 0, [])
const threes = bays => bays.filter(mm => mm === 3000).length
for (const rows of groups.values()) {
  rows.sort((a,b) => {
    const rank = threes(b)-threes(a) || new Set(a).size-new Set(b).size || a.length-b.length
    if (rank) return rank
    for (let i=0; i<a.length; i++) if (a[i] !== b[i]) return b[i]-a[i]
    return 0
  })
}
const totals = [...groups.keys()].sort((a,b) => a-b)
function actual(target) {
  return suggest(target).map(row => row.counts.flatMap((n,i) => Array(n).fill(lengths[i])))
}
assert.deepEqual(actual(13000)[0], [3000,3000,3000,3000,1000])
assert.deepEqual(actual(700)[0], [700])
for (let target=10; target<=20000; target+=10) {
  const expected = groups.get(target)?.slice(0,4) ??
    [totals.filter(n => n<target).at(-1), totals.find(n => n>target)]
      .filter(Boolean)
      .sort((a,b) => Math.abs(a-target)-Math.abs(b-target) || a-b)
      .map(n => groups.get(n)[0])
  assert.deepEqual(actual(target), expected, 'Target in mm: ' + target)
}
console.log('PASS quick sketch ranking and alternatives for 2000 lengths')
