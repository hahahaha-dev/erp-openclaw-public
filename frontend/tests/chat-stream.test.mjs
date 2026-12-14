import assert from 'node:assert/strict'
import { test } from 'node:test'
import { streamChat, resumeChat } from '../src/api/chat.js'

const encoder = new TextEncoder()
const event = data => `data: ${JSON.stringify(data)}\n\n`

function responseFrom(chunks) {
  return new Response(new ReadableStream({
    start(controller) {
      for (const chunk of chunks) controller.enqueue(encoder.encode(chunk))
      controller.close()
    }
  }), { headers: { 'Content-Type': 'text/event-stream' } })
}

const paths = [
  ['send', callbacks => streamChat('查库存', 'thread-1', callbacks)],
  ['resume', callbacks => resumeChat('thread-1', { decisions: [{ type: 'approve' }] }, callbacks)]
]

for (const [name, invoke] of paths) {
  test(`${name}: server error reaches UI callback and rejects`, async t => {
    t.mock.method(console, 'error', () => {})
    t.mock.method(console, 'warn', () => {})
    t.mock.method(globalThis, 'fetch', async () => responseFrom([
      event({ type: 'token', content: '正在查询' }),
      event({ type: 'error', message: '查询超时，请重试' })
    ]))
    const errors = [], done = []
    await assert.rejects(invoke({ onError: err => errors.push(err), onDone: result => done.push(result) }), /查询超时，请重试/)
    assert.equal(errors.length, 1)
    assert.equal(errors[0].message, '查询超时，请重试')
    assert.equal(done.length, 0)
  })

  test(`${name}: EOF without terminal event is an error`, async t => {
    t.mock.method(console, 'error', () => {})
    t.mock.method(globalThis, 'fetch', async () => responseFrom([
      event({ type: 'token', content: '部分结果' })
    ]))
    const tokens = [], errors = [], done = []
    await assert.rejects(invoke({
      onToken: text => tokens.push(text),
      onError: err => errors.push(err),
      onDone: result => done.push(result)
    }), /未收到完成确认/)
    assert.deepEqual(tokens, ['部分结果'])
    assert.equal(errors.length, 1)
    assert.equal(done.length, 0)
  })

  test(`${name}: a final done line without newline completes successfully`, async t => {
    t.mock.method(globalThis, 'fetch', async () => responseFrom([
      'data: {"type":"token","content":"库',
      '存35"}\n\n',
      'data: {"type":"done","thread_id":"thread-1"}'
    ]))
    const done = []
    const result = await invoke({ onDone: value => done.push(value) })
    assert.equal(result.content, '库存35')
    assert.equal(result.thread_id, 'thread-1')
    assert.equal(done.length, 1)
  })

  test(`${name}: interrupt remains a valid terminal event`, async t => {
    t.mock.method(console, 'log', () => {})
    t.mock.method(globalThis, 'fetch', async () => responseFrom([
      event({ type: 'interrupt', thread_id: 'thread-1', interrupt_type: 'approval' })
    ]))
    const interrupted = [], errors = []
    const result = await invoke({ onInterrupt: value => interrupted.push(value), onError: err => errors.push(err) })
    assert.equal(result.interrupted, true)
    assert.equal(interrupted.length, 1)
    assert.equal(errors.length, 0)
  })
}
