import assert from 'node:assert/strict'
import { test } from 'node:test'
import { messagesForDisplay } from '../src/utils/message-display.js'

test('隐藏工具调用时只保留订单任务的主助手结论，避免重复展示内部说明', () => {
  const user = { id: 'u1', role: 'user', content: '查订单 PO20261127813' }
  const progress = {
    id: 'p1', role: 'assistant', source: 'procurement-order',
    content: '我来查询订单，工具只支持名称搜索……'
  }
  const internalResult = {
    id: 'p2', role: 'assistant', source: 'procurement-order',
    content: '【操作结果】成功【订单信息】订单 184'
  }
  const finalResult = {
    id: 'a1', role: 'assistant', source: 'main',
    content: '订单 PO20261127813：10 个，320 元，12 月 4 日到货，待审核。'
  }
  const input = [user, progress, internalResult, finalResult]
  assert.deepEqual(messagesForDisplay(input, false), [user, finalResult])
  assert.equal(input[1], progress)
  assert.equal(progress.content, '我来查询订单，工具只支持名称搜索……')
})

test('开启工具调用时保留完整订单过程供排查，不改变原始消息', () => {
  const messages = [
    { role: 'assistant', source: 'procurement-order', content: '内部订单结果' },
    { role: 'tool', tool_name: 'order_get', text: '{"id":184}' }
  ]
  assert.equal(messagesForDisplay(messages, true), messages)
})

test('订单子助手的图片仍显示，内部文字被替换为交付物标题', () => {
  const message = {
    id: 'order-image', role: 'assistant', source: 'procurement-order',
    content: '内部执行说明', images: ['', 'https://example.com/order.png', null, 'https://example.com/order.png']
  }
  const result = messagesForDisplay([message], false)
  assert.equal(result.length, 1)
  assert.equal(result[0].content, '图表结果')
  assert.deepEqual(result[0].images, ['https://example.com/order.png'])
  assert.equal(message.content, '内部执行说明')
})

test('不会隐藏用户消息、主助手或其他来源的正常回复', () => {
  const messages = [
    { role: 'user', source: 'procurement-order', content: '确认' },
    { role: 'assistant', content: '已经创建成功' },
    { role: 'assistant', source: 'procurement-analyst', content: '价格比较结果' }
  ]
  assert.deepEqual(messagesForDisplay(messages, false), messages)
})
