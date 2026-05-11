import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import ElementPlus from 'element-plus'

// Suppress Element Plus warnings in tests
vi.mock('element-plus', async () => {
  const actual = await vi.importActual('element-plus')
  return { ...actual }
})

function mountWithPlugins(comp: unknown, options?: Record<string, unknown>) {
  return mount(comp as never, {
    global: {
      plugins: [createPinia(), ElementPlus],
      stubs: {
        'router-link': { template: '<a><slot /></a>' },
        'router-view': { template: '<div><slot /></div>' },
      },
    },
    ...options,
  })
}

// ===================== EmptyState =====================
describe('EmptyState', () => {
  it('should render default description', async () => {
    const { default: EmptyState } = await import('./common/EmptyState.vue')
    const wrapper = mountWithPlugins(EmptyState)
    expect(wrapper.text()).toContain('暂无数据')
  })

  it('should render custom description', async () => {
    const { default: EmptyState } = await import('./common/EmptyState.vue')
    const wrapper = mountWithPlugins(EmptyState, { props: { description: '请选择会话' } })
    expect(wrapper.text()).toContain('请选择会话')
  })
})

// ===================== ModeSwitch =====================
describe('ModeSwitch', () => {
  it('should render 4 tabs', async () => {
    const { default: ModeSwitch } = await import('./common/ModeSwitch.vue')
    const wrapper = mountWithPlugins(ModeSwitch, { props: { modelValue: 'knowledge_qa' } })
    const tabs = wrapper.findAll('.el-tabs__item')
    expect(tabs.length).toBeGreaterThanOrEqual(4)
  })
})

// ===================== ChatMessage =====================
describe('ChatMessage', () => {
  it('should render user message with right alignment', async () => {
    const { default: ChatMessage } = await import('./chat/ChatMessage.vue')
    const wrapper = mountWithPlugins(ChatMessage, {
      props: { message: { id: '1', role: 'user', content: 'hello', timestamp: '2026-01-01' } },
    })
    expect(wrapper.find('.msg-user').exists()).toBe(true)
  })

  it('should render assistant message', async () => {
    const { default: ChatMessage } = await import('./chat/ChatMessage.vue')
    const wrapper = mountWithPlugins(ChatMessage, {
      props: { message: { id: '1', role: 'assistant', content: 'hi', timestamp: '2026-01-01' } },
    })
    expect(wrapper.find('.msg-assistant').exists()).toBe(true)
  })

  it('should render system message', async () => {
    const { default: ChatMessage } = await import('./chat/ChatMessage.vue')
    const wrapper = mountWithPlugins(ChatMessage, {
      props: { message: { id: '1', role: 'system', content: 'sys', timestamp: '2026-01-01' } },
    })
    expect(wrapper.find('.msg-system').exists()).toBe(true)
  })

  it('should show streaming cursor when isStreaming', async () => {
    const { default: ChatMessage } = await import('./chat/ChatMessage.vue')
    const wrapper = mountWithPlugins(ChatMessage, {
      props: { message: { id: '1', role: 'assistant', content: 'thinking', timestamp: '', isStreaming: true } },
    })
    expect(wrapper.find('.msg-streaming').exists()).toBe(true)
  })
})

// ===================== ChatInput =====================
describe('ChatInput', () => {
  it('should emit send on button click', async () => {
    const { default: ChatInput } = await import('./chat/ChatInput.vue')
    const wrapper = mountWithPlugins(ChatInput, { props: { isStreaming: false } })
    const textarea = wrapper.find('textarea')
    await textarea.setValue('test query')
    await wrapper.find('.el-button--primary').trigger('click')
    expect(wrapper.emitted('send')?.[0]).toEqual(['test query'])
  })

  it('should show stop button when streaming', async () => {
    const { default: ChatInput } = await import('./chat/ChatInput.vue')
    const wrapper = mountWithPlugins(ChatInput, { props: { isStreaming: true } })
    expect(wrapper.find('.el-button--danger').exists()).toBe(true)
  })

  it('should disable send when input is empty', async () => {
    const { default: ChatInput } = await import('./chat/ChatInput.vue')
    const wrapper = mountWithPlugins(ChatInput, { props: { isStreaming: false } })
    const btn = wrapper.find('.el-button--primary')
    expect(btn.attributes('disabled')).toBeDefined()
  })
})

// ===================== CitationCard =====================
describe('CitationCard', () => {
  it('should render citations', async () => {
    const { default: CitationCard } = await import('./chat/CitationCard.vue')
    const wrapper = mountWithPlugins(CitationCard, {
      props: { citations: [{ file_name: 'doc.md', course_name: 'Python' }] },
    })
    expect(wrapper.text()).toContain('doc.md')
  })

  it('should not render when citations empty', async () => {
    const { default: CitationCard } = await import('./chat/CitationCard.vue')
    const wrapper = mountWithPlugins(CitationCard, { props: { citations: [] } })
    expect(wrapper.html()).toBe('<!--v-if-->')
  })
})

// ===================== FileStatusIcon =====================
describe('FileStatusIcon', () => {
  it('should render icon for success stage', async () => {
    const { default: FileStatusIcon } = await import('./ingest/FileStatusIcon.vue')
    const wrapper = mountWithPlugins(FileStatusIcon, { props: { stage: 'success' } })
    expect(wrapper.find('.el-icon').exists()).toBe(true)
  })

  it('should apply spinning animation for retrying', async () => {
    const { default: FileStatusIcon } = await import('./ingest/FileStatusIcon.vue')
    const wrapper = mountWithPlugins(FileStatusIcon, { props: { stage: 'retrying' } })
    expect(wrapper.find('.is-spinning').exists()).toBe(true)
  })

  it('should apply blinking animation for failed', async () => {
    const { default: FileStatusIcon } = await import('./ingest/FileStatusIcon.vue')
    const wrapper = mountWithPlugins(FileStatusIcon, { props: { stage: 'failed' } })
    expect(wrapper.find('.is-blinking').exists()).toBe(true)
  })
})

// ===================== CourseCard =====================
describe('CourseCard', () => {
  it('should render course info', async () => {
    const { default: CourseCard } = await import('./search/CourseCard.vue')
    const wrapper = mountWithPlugins(CourseCard, {
      props: { course: { name: 'Python 入门', description: '基础课程', target_audience: '学生', chapter_count: 5 } },
    })
    expect(wrapper.text()).toContain('Python 入门')
    expect(wrapper.text()).toContain('5 章节')
  })
})
