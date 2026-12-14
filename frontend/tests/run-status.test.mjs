import assert from 'node:assert/strict'
import { test } from 'node:test'
import { runStatus } from '../src/utils/run-status.js'

test('发送后即使尚未产生回复也显示处理中', () => {
  assert.ok(runStatus([{ role: 'user', content: '查库存' }], true))
  assert.equal(runStatus([], false), '')
})
test('工具隐藏时仍能区分实际执行与等待下一步', () => {
  const messages = [{ role: 'tool', tool_name: 'inventory_query', tool_status: 'calling' }]
  assert.match(runStatus(messages, true), /查询库存/)
  messages[0].tool_status = 'done'
  assert.match(runStatus(messages, true), /已返回/)
  assert.equal(runStatus(messages, false), '')
})
