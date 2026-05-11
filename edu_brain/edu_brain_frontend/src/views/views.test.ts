import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import ElementPlus from 'element-plus'

function mountView(comp: unknown, options?: Record<string, unknown>) {
  return mount(comp as never, {
    global: {
      plugins: [createPinia(), ElementPlus],
      stubs: {
        'router-link': { template: '<a><slot /></a>' },
        'router-view': { template: '<div><slot /></div>' },
        'ModeSwitch': { template: '<div class="mode-switch-stub"></div>' },
        'EmptyState': { template: '<div class="empty-state-stub"></div>' },
        'ChatMessage': { template: '<div class="chat-msg-stub"></div>' },
        'ChatInput': { template: '<div class="chat-input-stub"></div>' },
        'FileUploader': { template: '<div class="file-uploader-stub"></div>' },
        'MetadataForm': { template: '<div class="metadata-form-stub"></div>' },
        'TaskProgress': { template: '<div class="task-progress-stub"></div>' },
        'CourseCard': { template: '<div class="course-card-stub"></div>' },
        'DocFragmentCard': { template: '<div class="doc-card-stub"></div>' },
        'QuestionCard': { template: '<div class="question-card-stub"></div>' },
      },
    },
    ...options,
  })
}

// ===================== LoginView =====================
describe('LoginView', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
  })

  it('should render login form', async () => {
    const { default: LoginView } = await import('./LoginView.vue')
    const wrapper = mountView(LoginView)
    expect(wrapper.find('input[placeholder="银行卡号"]').exists()).toBe(true)
    expect(wrapper.find('input[type="password"]').exists()).toBe(true)
    expect(wrapper.text()).toContain('登 录')
    expect(wrapper.text()).toContain('去注册')
  })
})

// ===================== RegisterView =====================
describe('RegisterView', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })

  it('should render registration form', async () => {
    const { default: RegisterView } = await import('./RegisterView.vue')
    const wrapper = mountView(RegisterView)
    expect(wrapper.find('input[placeholder*="银行卡号"]').exists()).toBe(true)
    expect(wrapper.find('input[placeholder*="邮箱"]').exists()).toBe(true)
    expect(wrapper.find('input[placeholder*="确认密码"]').exists()).toBe(true)
    expect(wrapper.text()).toContain('注 册')
    expect(wrapper.text()).toContain('去登录')
  })
})

// ===================== QueryView =====================
describe('QueryView', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })

  it('should render mode switch and chat area', async () => {
    const { default: QueryView } = await import('./QueryView.vue')
    const wrapper = mountView(QueryView)
    expect(wrapper.find('.mode-switch-stub').exists()).toBe(true)
  })
})

// ===================== HistoryView =====================
describe('HistoryView', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })

  it('should render session list and detail areas', async () => {
    vi.mock('@/api/history', () => ({
      getSessions: vi.fn().mockResolvedValue({ total: 0, sessions: [] }),
      getSessionDetail: vi.fn(),
      deleteSession: vi.fn(),
    }))
    const { default: HistoryView } = await import('./HistoryView.vue')
    const wrapper = mountView(HistoryView)
    expect(wrapper.text()).toContain('历史会话')
  })
})

// ===================== IngestView =====================
describe('IngestView', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })

  it('should render upload area', async () => {
    const { default: IngestView } = await import('./IngestView.vue')
    const wrapper = mountView(IngestView)
    expect(wrapper.text()).toContain('资料导入')
    expect(wrapper.find('.file-uploader-stub').exists()).toBe(true)
  })
})
