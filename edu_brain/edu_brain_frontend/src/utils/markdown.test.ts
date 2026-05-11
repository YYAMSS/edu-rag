import { describe, it, expect } from 'vitest'
import { renderMarkdown } from './markdown'

describe('renderMarkdown', () => {
  it('should render heading', () => {
    const html = renderMarkdown('# Title')
    expect(html).toContain('<h1')
    expect(html).toContain('Title')
  })

  it('should render unordered list', () => {
    const html = renderMarkdown('- item1\n- item2')
    expect(html).toContain('<ul>')
    expect(html).toContain('<li>item1</li>')
  })

  it('should render table', () => {
    const html = renderMarkdown('| a | b |\n|---|---|\n| 1 | 2 |')
    expect(html).toContain('<table>')
  })

  it('should render code block with highlight.js', () => {
    const html = renderMarkdown('```python\nprint("hello")\n```')
    expect(html).toContain('<pre><code class="hljs')
    expect(html).toContain('language-python')
  })

  it('should filter <script> tags', () => {
    const html = renderMarkdown('<script>alert("xss")</script>')
    expect(html).not.toContain('<script>')
    expect(html).not.toContain('alert(')
  })

  it('should filter onerror attributes', () => {
    const html = renderMarkdown('<img src=x onerror="alert(1)">')
    expect(html).not.toContain('onerror=')
  })

  it('should filter javascript: protocol', () => {
    const html = renderMarkdown('[click](javascript:alert(1))')
    expect(html).not.toContain('javascript:')
  })

  it('should render line breaks', () => {
    const html = renderMarkdown('line1\nline2')
    expect(html).toContain('<br>')
  })
})
