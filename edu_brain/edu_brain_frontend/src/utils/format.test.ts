import { describe, it, expect } from 'vitest'
import { formatDate, formatFileSize, elapsedTime } from './format'

describe('formatDate', () => {
  it('should format ISO string to YYYY-MM-DD HH:mm:ss', () => {
    const result = formatDate('2026-05-09T10:30:00Z')
    expect(result).toMatch(/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/)
  })

  it('should return "-" when input is null', () => {
    expect(formatDate(null)).toBe('-')
  })

  it('should return "-" when input is undefined', () => {
    expect(formatDate(undefined)).toBe('-')
  })

  it('should return "-" for invalid date string', () => {
    expect(formatDate('not-a-date')).toBe('-')
  })
})

describe('formatFileSize', () => {
  it('should return "0 B" for 0 bytes', () => {
    expect(formatFileSize(0)).toBe('0 B')
  })

  it('should convert 1024 bytes to "1.0 KB"', () => {
    expect(formatFileSize(1024)).toBe('1.0 KB')
  })

  it('should convert 1048576 bytes to "1.0 MB"', () => {
    expect(formatFileSize(1048576)).toBe('1.0 MB')
  })

  it('should return exact bytes for values < 1024', () => {
    expect(formatFileSize(500)).toBe('500 B')
  })

  it('should handle negative values', () => {
    expect(formatFileSize(-1)).toBe('0 B')
  })
})

describe('elapsedTime', () => {
  it('should return "刚刚" for recent time', () => {
    const recent = new Date(Date.now() - 30_000).toISOString()
    expect(elapsedTime(recent)).toBe('刚刚')
  })

  it('should return "X 分钟前" for minutes ago', () => {
    const past = new Date(Date.now() - 5 * 60_000).toISOString()
    expect(elapsedTime(past)).toBe('5 分钟前')
  })

  it('should return "X 小时前" for hours ago', () => {
    const past = new Date(Date.now() - 3 * 3_600_000).toISOString()
    expect(elapsedTime(past)).toBe('3 小时前')
  })

  it('should return "X 天前" for days ago', () => {
    const past = new Date(Date.now() - 2 * 86_400_000).toISOString()
    expect(elapsedTime(past)).toBe('2 天前')
  })
})
