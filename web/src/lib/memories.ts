import { api } from './api'

export type MemoryKind = 'preference' | 'constraint' | 'context' | 'goal'
export type MemoryLifecycle = 'active' | 'trashed' | 'purged'

export interface Memory {
  id: string
  kind: MemoryKind
  title: string | null
  content: string | null
  source_type: 'review_proposal' | 'manual' | 'ai_tool'
  tags: string[]
  last_used_at: string | null
  source_conversation_id: string | null
  source_proposal_id: string | null
  lifecycle: MemoryLifecycle
  deleted_at: string | null
  purge_after: string | null
  purged_at: string | null
  version: number
  created_at: string
  updated_at: string
}

export interface MemorySettings {
  enabled: boolean
  version: number
  created_at: string
  updated_at: string
}

export interface MemoryDraft {
  kind: MemoryKind
  title: string
  content: string
  tags: string[]
}

export async function getMemorySettings() {
  return (await api<{ settings: MemorySettings }>('/memory-settings')).settings
}

export async function saveMemorySettings(
  settings: MemorySettings,
  enabled: boolean,
  operationId: string,
) {
  return (await api<{
    operation_id: string
    settings: MemorySettings
  }>('/memory-settings', {
    operation_id: operationId,
    expected_version: settings.version,
    enabled,
  }, 'PUT')).settings
}

export type MemoryCursor = { before_time: string; before_id: string }
export type MemorySuggestion = MemoryDraft & { evidence: string }

export const kindLabels: Record<MemoryKind, string> = {
  preference: '个人偏好', constraint: '固定限制', goal: '长期目标', context: '个人背景',
}

export function listMemories(
  lifecycle: 'active' | 'trashed' = 'active',
  query = '',
  kind: MemoryKind | '' = '',
  cursor: MemoryCursor | null = null,
) {
  const params = new URLSearchParams({ lifecycle, limit: '20' })
  if (query) params.set('query', query)
  if (kind) params.set('kind', kind)
  if (cursor) {
    params.set('before_time', cursor.before_time)
    params.set('before_id', cursor.before_id)
  }
  return api<{ items: Memory[]; next_cursor: MemoryCursor | null }>(`/memories?${params}`)
}

export function getMemorySuggestions() {
  return api<{ items: MemorySuggestion[]; reason: string }>('/memory-suggestions')
}

export async function createMemory(draft: MemoryDraft, operationId: string) {
  return (await api<{ operation_id: string; memory: Memory }>(
    '/memories',
    { operation_id: operationId, ...draft },
  )).memory
}

export async function updateMemory(
  memory: Memory,
  draft: MemoryDraft,
  operationId: string,
) {
  return (await api<{ operation_id: string; memory: Memory }>(
    `/memories/${memory.id}`,
    {
      operation_id: operationId,
      expected_version: memory.version,
      ...draft,
    },
    'PUT',
  )).memory
}

export async function deleteMemory(memory: Memory, operationId: string) {
  return (await api<{ operation_id: string; memory: Memory }>(
    `/memories/${memory.id}`,
    {
      operation_id: operationId,
      expected_version: memory.version,
    },
    'DELETE',
  )).memory
}

export async function restoreMemory(memory: Memory, operationId: string) {
  return (await api<{ operation_id: string; memory: Memory }>(
    `/memories/${memory.id}/restore`,
    {
      operation_id: operationId,
      expected_version: memory.version,
    },
  )).memory
}
