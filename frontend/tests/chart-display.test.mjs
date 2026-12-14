import assert from 'node:assert/strict'
import { test } from 'node:test'
import { messagesForDisplay } from '../src/utils/message-display.js'

const chart = {
  id: 'chart-1', role: 'tool', tool_name: 'generate_visualization',
  source: 'procurement-analyst', args: 'internal arguments',
  text: 'internal tool response', images: ['https://example.com/chart.png'],
  tool_status: 'done'
}

test('图表在隐藏工具调用时仍按原位置显示，不暴露参数和结果文本', () => {
  const user = { id: 'user-1', role: 'user', content: '请生成柱状图' }
  const reply = { id: 'reply-1', role: 'assistant', content: '分析完成' }
  const actual = messagesForDisplay([user, chart, reply], false)
  assert.equal(actual.length, 3)
  assert.equal(actual[0], user)
  assert.equal(actual[2], reply)
  assert.equal(actual[1].role, 'assistant')
  assert.equal(actual[1].content, '图表结果')
  assert.deepEqual(actual[1].images, chart.images)
  assert.equal(actual[1].args, undefined)
  assert.equal(actual[1].text, undefined)
  assert.equal(chart.role, 'tool')
})

test('开启工具调用时保留原消息，图表不重复', () => {
  const actual = messagesForDisplay([chart], true)
  assert.deepEqual(actual, [chart])
})

test('没有图片的工具仍隐藏，流式图片不等待整轮完成', () => {
  const streaming = { ...chart, tool_status: 'calling' }
  const hidden = { role: 'tool', text: '库存查询结果' }
  const actual = messagesForDisplay([hidden, streaming], false)
  assert.equal(actual.length, 1)
  assert.deepEqual(actual[0].images, chart.images)
})

test('历史消息的空图片列表不显示空白图表', () => {
  const actual = messagesForDisplay([
    { ...chart, images: [] }, { ...chart, images: null },
    { ...chart, images: ['', null, 'https://example.com/chart.png', 'https://example.com/chart.png'] }
  ], false)
  assert.equal(actual.length, 1)
  assert.deepEqual(actual[0].images, ['https://example.com/chart.png'])
})
