/** 控制聊天消息的显示，保留原消息顺序。 */
export function messagesForDisplay(messages, showToolCalls) {
  if (showToolCalls) return messages
  return messages.flatMap(message => {
    const isOrderInternalReply = message.role === 'assistant' && message.source === 'procurement-order'
    if (message.role !== 'tool' && !isOrderInternalReply) return [message]
    const images = [...new Set((Array.isArray(message.images) ? message.images : [])
      .filter(image => typeof image === 'string' && image.trim()))]
    if (!images.length) return []
    return [{
      id: `${message.id || 'tool'}-chart`,
      role: 'assistant', source: message.source,
      content: '图表结果', images
    }]
  })
}
