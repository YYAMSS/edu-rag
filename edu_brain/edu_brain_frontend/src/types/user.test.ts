import { describe, it, expect } from 'vitest'
import type {
  UserInfo,
  RegisterRequest,
  RegisterResponse,
  LoginRequest,
  LoginResponse,
  RefreshRequest,
  RefreshResponse,
} from './user'

describe('UserInfo', () => {
  it('should accept valid roles: student, assistant, operator, admin', () => {
    const users: UserInfo[] = [
      { id: 1, username: 'u1', email: 'a@b.com', role: 'student', is_active: true },
      { id: 2, username: 'u2', email: 'c@d.com', role: 'assistant', is_active: false },
      { id: 3, username: 'u3', email: 'e@f.com', role: 'operator', is_active: true },
      { id: 4, username: 'u4', email: 'g@h.com', role: 'admin', is_active: true },
    ]
    expect(users).toHaveLength(4)
    expect(users[0].role).toBe('student')
    expect(users[3].role).toBe('admin')
  })
})

describe('RegisterRequest', () => {
  it('should require username, email, password', () => {
    const req: RegisterRequest = { username: 'test', email: 'test@test.com', password: '123456' }
    expect(req.username).toBe('test')
    expect(req.email).toBe('test@test.com')
    expect(req.password).toBe('123456')
  })
})

describe('RegisterResponse', () => {
  it('should return user_id, username, message', () => {
    const res: RegisterResponse = { user_id: 1, username: 'test', message: 'ok' }
    expect(res.user_id).toBe(1)
    expect(res.message).toBe('ok')
  })
})

describe('LoginRequest', () => {
  it('should require username and password', () => {
    const req: LoginRequest = { username: 'admin', password: 'pass' }
    expect(req.username).toBe('admin')
    expect(req.password).toBe('pass')
  })
})

describe('LoginResponse', () => {
  it('should have token_type as literal "bearer"', () => {
    const res: LoginResponse = {
      access_token: 'at',
      refresh_token: 'rt',
      token_type: 'bearer',
      user: { id: 1, username: 'u', email: 'e', role: 'student' },
    }
    expect(res.token_type).toBe('bearer')
    expect(res.user.id).toBe(1)
    expect(res.user.role).toBe('student')
  })
})

describe('RefreshRequest', () => {
  it('should require refresh_token', () => {
    const req: RefreshRequest = { refresh_token: 'rt' }
    expect(req.refresh_token).toBe('rt')
  })
})

describe('RefreshResponse', () => {
  it('should have token_type literal "bearer"', () => {
    const res: RefreshResponse = { access_token: 'new-at', token_type: 'bearer' }
    expect(res.token_type).toBe('bearer')
    expect(res.access_token).toBe('new-at')
  })
})
