import { expect, test } from '@playwright/test'
import { randomUUID } from 'node:crypto'

test('长期记忆按标签查询、修改、暂停和恢复，规律只在确认后保存', async ({ page }) => {
  const result = await page.request.post('/api/v1/auth/register', {
    data: {
      email: 'mem-' + randomUUID() + '@example.com',
      password: 'Valid-memory-password-123', time_zone: 'UTC',
    },
  })
  expect(result.status()).toBe(202)
  const headers = { 'X-CSRF-Token': (await result.json()).session.csrf_token }
  for (let day = 1; day <= 5; day++) {
    const date = new Date(Date.now() - day * 86400000).toISOString().slice(0, 10)
    const focus = await page.request.post('/api/v1/focus-sessions/manual', {
      headers,
      data: {
        operation_id: randomUUID(), title: '高数复习', time_zone: 'UTC',
        local_started_at: date + 'T09:00:00', local_ended_at: date + 'T09:40:00',
        effective_duration_seconds: 2400,
      },
    })
    expect(focus.status()).toBe(201)
  }
  await page.goto('/settings')
  const panel = page.getByRole('region', { name: '长期记忆' })
  const button = (name: string) => panel.getByRole('button', { name, exact: true })
  await button('管理记忆').click()
  await button('从任务与专注记录发现规律').click()
  await expect(panel.getByText(/5 天共 5 次学习记录/)).toBeVisible()
  await expect(panel.getByText(/还没有记忆/)).toBeVisible()
  await button('查看并编辑').click()
  await expect(panel.getByLabel('内容', { exact: true })).toHaveValue(/40 分钟/)
  await button('保存记忆').click()
  await expect(panel.getByText('学习节奏', { exact: true })).toBeVisible()
  await button('添加记忆').click()
  await button('日常作息').click()
  await panel.getByLabel('内容', { exact: true }).fill('每晚十一点后不安排任务')
  await panel.getByLabel('标签（用逗号分隔）').fill('作息，睡眠')
  await button('保存记忆').click()
  await expect(panel.getByText('每晚十一点后不安排任务')).toBeVisible()
  await panel.getByLabel('搜索记忆').fill('睡眠')
  await button('搜索').click()
  await expect(panel.getByRole('article')).toHaveCount(1)
  await button('编辑').click()
  await panel.getByLabel('内容', { exact: true }).fill('每晚十点半后不安排任务')
  await button('保存记忆').click()
  await expect(panel.getByText('每晚十点半后不安排任务')).toBeVisible()
  await panel.getByLabel('筛选记忆类型').selectOption('constraint')
  await expect(panel.getByRole('article')).toHaveCount(1)
  await button('删除').click()
  await button('确认移入').click()
  await expect(panel.getByText('没有匹配的记忆。')).toBeVisible()
  await button('回收站').click()
  await button('恢复').click()
  await expect(panel.getByText('回收站为空。')).toBeVisible()
  await button('已保存').click()
  await expect(panel.getByRole('article')).toHaveCount(2)
  await panel.getByRole('switch').click()
  await expect(panel.getByText(/已暂停。AI/)).toBeVisible()
  await page.reload()
  await expect(panel.getByText(/已暂停。AI/)).toBeVisible()
  await panel.getByRole('switch').click()
  await button('管理记忆').click()
  await expect(panel.getByText('每晚十点半后不安排任务')).toBeVisible()
  await expect(button('从任务与专注记录发现规律')).toBeVisible()
  if (test.info().project.name === 'mobile') {
    await page.setViewportSize({ width: 320, height: 680 })
  }
  expect(await panel.evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true)
  const box = await panel.getByLabel('搜索记忆').boundingBox()
  expect(box?.height).toBeLessThan(64)
  await panel.screenshot({ path: test.info().outputPath('memories.png') })
})


test('对话中的生活习惯须经确认，确认后恢复对话并写入记忆', async ({ page }) => {
  const result = await page.request.post('/api/v1/auth/register', {
    data: {
      email: 'memory-chat-' + randomUUID() + '@example.com',
      password: 'Valid-memory-password-123', time_zone: 'Asia/Shanghai',
    },
  })
  expect(result.status()).toBe(202)
  await page.goto('/ai')
  await page.getByLabel('消息', { exact: true }).fill('我习惯晚饭后散步半小时')
  await page.getByRole('button', { name: '发送消息' }).click()
  const preview = page.getByRole('region', { name: '长期记忆提案' })
  await expect(preview.getByText('饭后散步', { exact: true })).toBeVisible({ timeout: 15000 })
  const list = async () => (await (await page.request.get('/api/v1/memories')).json()).items
  expect(await list()).toHaveLength(0)
  await preview.getByRole('button', { name: '确认保存记忆' }).click()
  await expect(page.getByText('记忆提案已处理。', { exact: true })).toBeVisible({ timeout: 15000 })
  expect(await list()).toMatchObject([{
    title: '饭后散步', kind: 'preference', tags: ['生活', '运动'], source_type: 'ai_tool',
  }])
})
