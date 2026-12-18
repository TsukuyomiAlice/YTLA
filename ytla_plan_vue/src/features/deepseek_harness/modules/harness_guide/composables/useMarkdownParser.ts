export type MarkdownBlock =
  | { type: 'heading'; level: number; text: string }
  | { type: 'paragraph'; text: string }
  | { type: 'code'; lang: string; code: string }
  | { type: 'list'; ordered: boolean; items: string[] }
  | { type: 'quote'; text: string }
  | { type: 'hr' }

function escapeHtml(value: string): string {
  return value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

export function renderInlineMarkdown(value: string): string {
  let text = escapeHtml(value)
  const codeSpans: string[] = []

  text = text.replace(/`([^`]+)`/g, (_match, content: string) => {
    const index = codeSpans.push(`<code>${content}</code>`) - 1
    return `\u0000${index}\u0000`
  })

  text = text.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
  text = text.replace(/(?<!\*)\*([^*]+)\*(?!\*)/g, '<em>$1</em>')
  text = text.replace(
    /\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g,
    '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>',
  )

  return text.replace(/\u0000(\d+)\u0000/g, (_match, index: string) => codeSpans[Number(index)])
}

export function parseMarkdown(markdown: string): MarkdownBlock[] {
  const lines = markdown.replace(/\r\n?/g, '\n').split('\n')
  const blocks: MarkdownBlock[] = []

  let paragraph: string[] = []
  let listItems: string[] = []
  let listOrdered = false
  let quoteLines: string[] = []
  let codeLines: string[] = []
  let codeLang = ''
  let inCode = false

  const flushParagraph = () => {
    if (paragraph.length) {
      blocks.push({ type: 'paragraph', text: paragraph.join(' ') })
      paragraph = []
    }
  }

  const flushList = () => {
    if (listItems.length) {
      blocks.push({ type: 'list', ordered: listOrdered, items: listItems })
      listItems = []
      listOrdered = false
    }
  }

  const flushQuote = () => {
    if (quoteLines.length) {
      blocks.push({ type: 'quote', text: quoteLines.join(' ') })
      quoteLines = []
    }
  }

  for (const rawLine of lines) {
    const line = rawLine ?? ''
    const trimmed = line.trim()

    if (inCode) {
      if (trimmed.startsWith('```')) {
        blocks.push({ type: 'code', lang: codeLang, code: codeLines.join('\n') })
        codeLines = []
        codeLang = ''
        inCode = false
      } else {
        codeLines.push(rawLine)
      }
      continue
    }

    if (trimmed.startsWith('```')) {
      flushParagraph()
      flushList()
      flushQuote()
      codeLang = trimmed.slice(3).trim()
      inCode = true
      continue
    }

    if (trimmed === '') {
      flushParagraph()
      flushList()
      flushQuote()
      continue
    }

    const heading = trimmed.match(/^(#{1,6})\s+(.*)$/)
    if (heading) {
      flushParagraph()
      flushList()
      flushQuote()
      blocks.push({ type: 'heading', level: heading[1].length, text: heading[2] })
      continue
    }

    if (/^([-*_])(?:\s*\1){2,}$/.test(trimmed)) {
      flushParagraph()
      flushList()
      flushQuote()
      blocks.push({ type: 'hr' })
      continue
    }

    const quote = trimmed.match(/^>\s?(.*)$/)
    if (quote) {
      flushParagraph()
      flushList()
      quoteLines.push(quote[1])
      continue
    }

    const bullet = trimmed.match(/^[-*+]\s+(.*)$/)
    const ordered = trimmed.match(/^\d+\.\s+(.*)$/)
    if (bullet || ordered) {
      flushParagraph()
      flushQuote()
      const nextOrdered = Boolean(ordered)
      if (listItems.length && listOrdered !== nextOrdered) {
        flushList()
      }
      listOrdered = nextOrdered
      listItems.push(bullet?.[1] || ordered?.[1] || '')
      continue
    }

    flushList()
    flushQuote()
    paragraph.push(trimmed)
  }

  if (inCode) {
    blocks.push({ type: 'code', lang: codeLang, code: codeLines.join('\n') })
  }
  flushParagraph()
  flushList()
  flushQuote()

  return blocks
}
