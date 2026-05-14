import { marked } from 'marked'
import hljs from 'highlight.js'

// ===================== highlight.js 辅助 =====================
function escapeHtml(str: string): string {
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

function highlightCode(code: string, lang: string): string {
  if (lang && hljs.getLanguage(lang)) {
    try {
      return hljs.highlight(code, { language: lang }).value
    } catch {
      return escapeHtml(code)
    }
  }
  return escapeHtml(code)
}

// ===================== marked 扩展 =====================
marked.use({
  gfm: true,
  breaks: true,
  renderer: {
    code(code: string, infostring: string | undefined): string {
      const lang = (infostring || '').match(/^\S*/)?.[0] || ''
      const sourceCode = code.replace(/\n$/, '') || ''
      const highlighted = highlightCode(sourceCode, lang)
      const langClass = lang ? `language-${lang}` : ''
      return `<pre><code class="hljs ${langClass}">${highlighted}</code></pre>`
    },
  },
})

// ===================== XSS 防护：sanitize =====================
function sanitize(html: string): string {
  return html
    .replace(/<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>/gi, '')
    .replace(/\bon\w+\s*=\s*"[^"]*"/gi, '')
    .replace(/\bon\w+\s*=\s*'[^']*'/gi, '')
    .replace(/javascript:\s*/gi, '')
}

/**
 * 将原始 Markdown 文本渲染为安全的 HTML 字符串
 */
export function renderMarkdown(raw: string): string {
  const html = marked.parse(raw, { async: false }) as string
  return sanitize(html)
}
