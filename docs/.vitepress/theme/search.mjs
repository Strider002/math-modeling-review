export function tokenize(text) {
  const normalized = text.normalize('NFKC').toLowerCase()
  const tokens = new Set(normalized.match(/[\p{L}\p{N}_-]+/gu) || [])
  if (typeof Intl.Segmenter === 'function') {
    for (const part of new Intl.Segmenter('zh', { granularity: 'word' }).segment(normalized)) {
      if (part.isWordLike) tokens.add(part.segment)
    }
  }
  for (const match of normalized.matchAll(/\p{Script=Han}+/gu)) {
    const characters = [...match[0]]
    for (let i = 1; i < characters.length; i++) tokens.add(characters[i - 1] + characters[i])
  }
  return [...tokens]
}
